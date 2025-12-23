from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, Form
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import aiofiles
import tempfile
import json
import time
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage, FileContentWithMimeType
import boto3
from botocore.exceptions import ClientError

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Gemini API Key
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', '')

# AWS Configuration
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID', '')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY', '')
AWS_DEFAULT_REGION = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')
AWS_TRANSCRIBE_REGION = os.environ.get('AWS_TRANSCRIBE_REGION', 'us-east-1')
S3_BUCKET_NAME = os.environ.get('S3_BUCKET_NAME', '')
S3_KMS_KEY_ID = os.environ.get('S3_KMS_KEY_ID', '')
TRANSCRIBE_LANGUAGE_CODE = os.environ.get('TRANSCRIBE_LANGUAGE_CODE', 'en-US')
TRANSCRIBE_MEDICAL_TYPE = os.environ.get('TRANSCRIBE_MEDICAL_TYPE', 'CONVERSATION')
TRANSCRIBE_SPECIALTY = os.environ.get('TRANSCRIBE_SPECIALTY', 'PRIMARYCARE')

# Initialize AWS clients
s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_DEFAULT_REGION
)

transcribe_client = boto3.client(
    'transcribe',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_TRANSCRIBE_REGION
)

# Create the main app
app = FastAPI(title="MediScribe AI API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Uploads directory
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Define Models
class SessionBase(BaseModel):
    patient_name: Optional[str] = None
    language: str = "en"  # en or hi
    notes: Optional[str] = None

class SessionCreate(SessionBase):
    pass

class TranscriptSegment(BaseModel):
    speaker: str  # "Doctor" or "Patient"
    text: str
    timestamp: Optional[str] = None

class SOAPNote(BaseModel):
    subjective: str
    objective: str
    assessment: str
    plan: str

class DrugInteraction(BaseModel):
    drug1: str
    drug2: str
    severity: str  # "high", "moderate", "low"
    description: str

class Diagnosis(BaseModel):
    condition: str
    confidence: float
    reasoning: str
    icd_code: Optional[str] = None

class Session(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_name: Optional[str] = None
    language: str = "en"
    notes: Optional[str] = None
    audio_filename: Optional[str] = None
    transcript: List[TranscriptSegment] = []
    soap_note: Optional[SOAPNote] = None
    diagnoses: List[Diagnosis] = []
    drug_interactions: List[DrugInteraction] = []
    clinical_summary: Optional[str] = None
    # S3 storage keys for all generated content
    s3_transcript_key: Optional[str] = None
    s3_soap_note_key: Optional[str] = None
    s3_diagnoses_key: Optional[str] = None
    s3_drug_interactions_key: Optional[str] = None
    s3_clinical_summary_key: Optional[str] = None
    status: str = "created"  # created, processing, completed, error
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProcessingStatus(BaseModel):
    status: str
    message: str
    session_id: str

# Helper function to convert datetime for MongoDB
def serialize_session(session_dict: dict) -> dict:
    if 'created_at' in session_dict and isinstance(session_dict['created_at'], datetime):
        session_dict['created_at'] = session_dict['created_at'].isoformat()
    if 'updated_at' in session_dict and isinstance(session_dict['updated_at'], datetime):
        session_dict['updated_at'] = session_dict['updated_at'].isoformat()
    return session_dict

def deserialize_session(doc: dict) -> dict:
    if 'created_at' in doc and isinstance(doc['created_at'], str):
        doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    if 'updated_at' in doc and isinstance(doc['updated_at'], str):
        doc['updated_at'] = datetime.fromisoformat(doc['updated_at'])
    return doc

# S3 Storage Helper Functions
async def upload_to_s3(content: str, s3_key: str, content_type: str = "application/json") -> str:
    """Upload content to S3 and return the S3 key"""
    try:
        s3_client.put_object(
            Bucket=S3_BUCKET_NAME,
            Key=s3_key,
            Body=content.encode('utf-8'),
            ContentType=content_type,
            ServerSideEncryption='aws:kms',
            SSEKMSKeyId=S3_KMS_KEY_ID
        )
        logger.info(f"Successfully uploaded to S3: {s3_key}")
        return s3_key
    except ClientError as e:
        logger.error(f"Failed to upload to S3: {e}")
        raise

async def upload_json_to_s3(data: dict, s3_key: str) -> str:
    """Upload JSON data to S3"""
    json_content = json.dumps(data, indent=2)
    return await upload_to_s3(json_content, s3_key, "application/json")

async def upload_text_to_s3(text: str, s3_key: str) -> str:
    """Upload text content to S3"""
    return await upload_to_s3(text, s3_key, "text/plain")

# Gemini API Integration
async def transcribe_audio_with_gemini(file_path: str, language: str = "en") -> List[TranscriptSegment]:
    """Transcribe audio using Gemini's multimodal capabilities"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"transcribe-{uuid.uuid4()}",
            system_message="""You are an expert medical transcription assistant. Your task is to:
1. Transcribe the medical audio conversation accurately
2. Identify speakers (Doctor and Patient)
3. Format the output as a JSON array of objects with 'speaker', 'text', and 'timestamp' fields

Be precise with medical terminology. If the audio is in Hindi, transcribe in Hindi but also provide English medical terms in parentheses.
Return ONLY valid JSON array, no other text."""
        ).with_model("gemini", "gemini-2.5-flash")

        # Get mime type based on file extension
        ext = Path(file_path).suffix.lower()
        mime_types = {
            '.wav': 'audio/wav',
            '.mp3': 'audio/mp3',
            '.mp4': 'audio/mp4',
            '.m4a': 'audio/mp4',
            '.flac': 'audio/flac',
            '.ogg': 'audio/ogg',
            '.webm': 'audio/webm'
        }
        mime_type = mime_types.get(ext, 'audio/wav')

        audio_file = FileContentWithMimeType(
            file_path=file_path,
            mime_type=mime_type
        )

        lang_instruction = "The audio is in English." if language == "en" else "The audio is in Hindi. Please transcribe in Hindi with English medical terms in parentheses."
        
        message = UserMessage(
            text=f"""Please transcribe this medical conversation between a doctor and patient. {lang_instruction}

Return the transcript as a JSON array like this:
[
  {{"speaker": "Doctor", "text": "How are you feeling today?", "timestamp": "00:00"}},
  {{"speaker": "Patient", "text": "I've been having headaches for three days.", "timestamp": "00:05"}}
]

Only return the JSON array, nothing else.""",
            file_contents=[audio_file]
        )

        response = await chat.send_message(message)
        
        # Parse the JSON response
        try:
            # Clean the response - remove markdown code blocks if present
            cleaned_response = response.strip()
            if cleaned_response.startswith("```"):
                cleaned_response = cleaned_response.split("```")[1]
                if cleaned_response.startswith("json"):
                    cleaned_response = cleaned_response[4:]
            cleaned_response = cleaned_response.strip()
            
            transcript_data = json.loads(cleaned_response)
            segments = [TranscriptSegment(**seg) for seg in transcript_data]
            return segments
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse transcript JSON: {e}")
            # Return a single segment with the raw text
            return [TranscriptSegment(speaker="Unknown", text=response, timestamp="00:00")]
            
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

# AWS Transcribe Integration
async def transcribe_audio_with_aws(file_path: str, language: str = "en") -> List[TranscriptSegment]:
    """Transcribe audio using AWS Transcribe Medical"""
    try:
        # Generate unique job name
        job_name = f"mediscribe-{uuid.uuid4()}"
        
        # Upload file to S3
        s3_key = f"audio-uploads/{job_name}{Path(file_path).suffix}"
        logger.info(f"Uploading audio to S3: {s3_key}")
        
        with open(file_path, 'rb') as audio_file:
            s3_client.upload_fileobj(
                audio_file,
                S3_BUCKET_NAME,
                s3_key,
                ExtraArgs={
                    'ServerSideEncryption': 'aws:kms',
                    'SSEKMSKeyId': S3_KMS_KEY_ID
                }
            )
        
        # Construct S3 URI
        audio_uri = f"s3://{S3_BUCKET_NAME}/{s3_key}"
        logger.info(f"Starting AWS Transcribe Medical job: {job_name}")
        
        # Determine media format
        ext = Path(file_path).suffix.lower()
        media_format_map = {
            '.wav': 'wav',
            '.mp3': 'mp3',
            '.mp4': 'mp4',
            '.m4a': 'mp4',
            '.flac': 'flac',
            '.ogg': 'ogg',
            '.webm': 'webm'
        }
        media_format = media_format_map.get(ext, 'wav')
        
        # Start transcription job
        transcribe_client.start_medical_transcription_job(
            MedicalTranscriptionJobName=job_name,
            LanguageCode=TRANSCRIBE_LANGUAGE_CODE,
            MediaFormat=media_format,
            Media={'MediaFileUri': audio_uri},
            OutputBucketName=S3_BUCKET_NAME,
            OutputKey=f"transcriptions/{job_name}.json",
            Specialty=TRANSCRIBE_SPECIALTY,
            Type=TRANSCRIBE_MEDICAL_TYPE
        )
        
        # Poll for completion
        max_tries = 60  # 5 minutes timeout
        poll_interval = 5  # seconds
        
        for i in range(max_tries):
            response = transcribe_client.get_medical_transcription_job(
                MedicalTranscriptionJobName=job_name
            )
            status = response['MedicalTranscriptionJob']['TranscriptionJobStatus']
            
            if status == 'COMPLETED':
                logger.info(f"Transcription job completed: {job_name}")
                break
            elif status == 'FAILED':
                failure_reason = response['MedicalTranscriptionJob'].get('FailureReason', 'Unknown error')
                raise Exception(f"Transcription job failed: {failure_reason}")
            
            logger.info(f"Transcription job status: {status}. Waiting...")
            await asyncio.sleep(poll_interval)
        else:
            raise Exception("Transcription job timed out")
        
        # Download transcription result from S3
        transcript_key = f"transcriptions/{job_name}.json"
        transcript_obj = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=transcript_key)
        transcript_data = json.loads(transcript_obj['Body'].read().decode('utf-8'))
        
        # Parse AWS Transcribe output and convert to our format
        segments = []
        
        # AWS Transcribe Medical returns transcripts in results
        if 'results' in transcript_data and 'transcripts' in transcript_data['results']:
            full_transcript = transcript_data['results']['transcripts'][0]['transcript']
            
            # For medical conversations, we'll use Gemini to parse speakers
            # since AWS Transcribe Medical doesn't provide speaker diarization by default
            logger.info("Using Gemini to parse speakers from AWS transcription")
            
            chat = LlmChat(
                api_key=GEMINI_API_KEY,
                session_id=f"speaker-parse-{uuid.uuid4()}",
                system_message="""You are a medical transcription analyst. Parse the transcript and identify speakers (Doctor and Patient).
Return ONLY valid JSON array."""
            ).with_model("gemini", "gemini-2.5-flash")
            
            message = UserMessage(
                text=f"""Parse this medical conversation transcript and identify speakers (Doctor and Patient):

{full_transcript}

Return as JSON array:
[
  {{"speaker": "Doctor", "text": "...", "timestamp": "00:00"}},
  {{"speaker": "Patient", "text": "...", "timestamp": "00:05"}}
]

Only return the JSON array, no other text."""
            )
            
            response = await chat.send_message(message)
            
            # Clean and parse response
            cleaned_response = response.strip()
            if cleaned_response.startswith("```"):
                cleaned_response = cleaned_response.split("```")[1]
                if cleaned_response.startswith("json"):
                    cleaned_response = cleaned_response[4:]
            cleaned_response = cleaned_response.strip()
            
            parsed_segments = json.loads(cleaned_response)
            segments = [TranscriptSegment(**seg) for seg in parsed_segments]
        
        # Cleanup: Delete files from S3
        try:
            s3_client.delete_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
            s3_client.delete_object(Bucket=S3_BUCKET_NAME, Key=transcript_key)
        except Exception as cleanup_error:
            logger.warning(f"S3 cleanup error: {cleanup_error}")
        
        return segments
        
    except ClientError as e:
        logger.error(f"AWS error during transcription: {e}")
        raise HTTPException(status_code=500, detail=f"AWS Transcribe error: {str(e)}")
    except Exception as e:
        logger.error(f"Transcription error: {e}")
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

async def generate_soap_note(transcript: List[TranscriptSegment], language: str = "en") -> SOAPNote:
    """Generate SOAP note from transcript using Gemini"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"soap-{uuid.uuid4()}",
            system_message="""You are an expert medical documentation assistant. Generate accurate SOAP notes from medical conversations.
Always return valid JSON with the exact structure specified."""
        ).with_model("gemini", "gemini-2.5-flash")

        transcript_text = "\n".join([f"{seg.speaker}: {seg.text}" for seg in transcript])
        
        message = UserMessage(
            text=f"""Based on this medical conversation transcript, generate a comprehensive SOAP note:

{transcript_text}

Return ONLY a JSON object with this exact structure:
{{
  "subjective": "Patient's chief complaint, history of present illness, symptoms described by patient",
  "objective": "Observable findings, vital signs mentioned, physical examination findings",
  "assessment": "Clinical impression, differential diagnoses being considered",
  "plan": "Treatment plan, medications prescribed, follow-up instructions, referrals"
}}

Be thorough and professional. Use proper medical terminology."""
        )

        response = await chat.send_message(message)
        
        # Parse the JSON response
        cleaned_response = response.strip()
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.split("```")[1]
            if cleaned_response.startswith("json"):
                cleaned_response = cleaned_response[4:]
        cleaned_response = cleaned_response.strip()
        
        soap_data = json.loads(cleaned_response)
        return SOAPNote(**soap_data)
        
    except Exception as e:
        logger.error(f"SOAP generation error: {e}")
        raise HTTPException(status_code=500, detail=f"SOAP generation failed: {str(e)}")

async def generate_diagnoses(transcript: List[TranscriptSegment], soap_note: SOAPNote) -> List[Diagnosis]:
    """Generate differential diagnoses using Gemini"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"diagnosis-{uuid.uuid4()}",
            system_message="""You are an expert clinical decision support system. Analyze medical information and provide differential diagnoses with confidence levels.
Always return valid JSON array."""
        ).with_model("gemini", "gemini-2.5-flash")

        transcript_text = "\n".join([f"{seg.speaker}: {seg.text}" for seg in transcript])
        
        message = UserMessage(
            text=f"""Based on this medical conversation and SOAP note, provide differential diagnoses:

TRANSCRIPT:
{transcript_text}

SOAP NOTE:
Subjective: {soap_note.subjective}
Objective: {soap_note.objective}
Assessment: {soap_note.assessment}
Plan: {soap_note.plan}

Return ONLY a JSON array with 3-5 differential diagnoses:
[
  {{
    "condition": "Primary diagnosis name",
    "confidence": 0.85,
    "reasoning": "Clinical reasoning for this diagnosis",
    "icd_code": "ICD-10 code if known"
  }}
]

Order by confidence level (highest first). Be evidence-based in your reasoning."""
        )

        response = await chat.send_message(message)
        
        cleaned_response = response.strip()
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.split("```")[1]
            if cleaned_response.startswith("json"):
                cleaned_response = cleaned_response[4:]
        cleaned_response = cleaned_response.strip()
        
        diagnoses_data = json.loads(cleaned_response)
        return [Diagnosis(**d) for d in diagnoses_data]
        
    except Exception as e:
        logger.error(f"Diagnosis generation error: {e}")
        return []

async def check_drug_interactions(soap_note: SOAPNote) -> List[DrugInteraction]:
    """Check for drug interactions in the prescribed medications"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"drug-{uuid.uuid4()}",
            system_message="""You are an expert pharmacologist. Analyze medications for potential drug interactions.
Return valid JSON array of interactions found."""
        ).with_model("gemini", "gemini-2.5-flash")

        message = UserMessage(
            text=f"""Analyze the treatment plan for any medications mentioned and check for potential drug interactions:

ASSESSMENT: {soap_note.assessment}
PLAN: {soap_note.plan}

If medications are mentioned, check for interactions. Return a JSON array:
[
  {{
    "drug1": "First drug name",
    "drug2": "Second drug name",
    "severity": "high/moderate/low",
    "description": "Description of the interaction and clinical significance"
  }}
]

If no medications are mentioned or no interactions found, return an empty array: []"""
        )

        response = await chat.send_message(message)
        
        cleaned_response = response.strip()
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.split("```")[1]
            if cleaned_response.startswith("json"):
                cleaned_response = cleaned_response[4:]
        cleaned_response = cleaned_response.strip()
        
        interactions_data = json.loads(cleaned_response)
        return [DrugInteraction(**i) for i in interactions_data]
        
    except Exception as e:
        logger.error(f"Drug interaction check error: {e}")
        return []

async def generate_clinical_summary(transcript: List[TranscriptSegment], soap_note: SOAPNote, diagnoses: List[Diagnosis]) -> str:
    """Generate a concise clinical summary"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"summary-{uuid.uuid4()}",
            system_message="""You are an expert medical writer. Generate clear, concise clinical summaries."""
        ).with_model("gemini", "gemini-2.5-flash")

        diagnoses_text = "\n".join([f"- {d.condition} (Confidence: {d.confidence*100:.0f}%)" for d in diagnoses])
        
        message = UserMessage(
            text=f"""Generate a brief clinical summary (2-3 paragraphs) based on:

SOAP NOTE:
Subjective: {soap_note.subjective}
Objective: {soap_note.objective}
Assessment: {soap_note.assessment}
Plan: {soap_note.plan}

DIFFERENTIAL DIAGNOSES:
{diagnoses_text}

Write a professional clinical summary suitable for medical records. Return only the summary text, no JSON."""
        )

        response = await chat.send_message(message)
        return response.strip()
        
    except Exception as e:
        logger.error(f"Summary generation error: {e}")
        return "Clinical summary could not be generated."

# API Routes
@api_router.get("/")
async def root():
    return {"message": "MediScribe AI API", "version": "1.0.0"}

@api_router.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "gemini_configured": bool(GEMINI_API_KEY),
        "aws_transcribe_configured": bool(AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY and S3_BUCKET_NAME)
    }

@api_router.post("/sessions", response_model=Session)
async def create_session(session_data: SessionCreate):
    """Create a new medical documentation session"""
    session = Session(**session_data.model_dump())
    doc = serialize_session(session.model_dump())
    await db.sessions.insert_one(doc)
    return session

@api_router.get("/sessions", response_model=List[Session])
async def get_sessions():
    """Get all sessions"""
    sessions = await db.sessions.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [deserialize_session(s) for s in sessions]

@api_router.get("/sessions/{session_id}", response_model=Session)
async def get_session(session_id: str):
    """Get a specific session"""
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return deserialize_session(session)

@api_router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session and its associated S3 files"""
    # Get session to retrieve S3 keys
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Delete S3 files if they exist
    s3_keys = [
        session.get("s3_transcript_key"),
        session.get("s3_soap_note_key"),
        session.get("s3_diagnoses_key"),
        session.get("s3_drug_interactions_key"),
        session.get("s3_clinical_summary_key")
    ]
    
    for s3_key in s3_keys:
        if s3_key:
            try:
                s3_client.delete_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
                logger.info(f"Deleted S3 file: {s3_key}")
            except Exception as e:
                logger.warning(f"Failed to delete S3 file {s3_key}: {e}")
    
    # Delete audio file if exists
    if session.get("audio_filename"):
        audio_s3_key = f"audio-uploads/{session_id}{Path(session['audio_filename']).suffix}"
        try:
            s3_client.delete_object(Bucket=S3_BUCKET_NAME, Key=audio_s3_key)
            logger.info(f"Deleted audio from S3: {audio_s3_key}")
        except Exception as e:
            logger.warning(f"Failed to delete audio from S3: {e}")
    
    # Delete from MongoDB
    result = await db.sessions.delete_one({"id": session_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"message": "Session and associated S3 files deleted successfully"}

@api_router.get("/sessions/{session_id}/s3-file/{file_type}")
async def get_s3_file(session_id: str, file_type: str):
    """Retrieve a specific file from S3 for a session
    
    file_type can be: transcript, soap_note, diagnoses, drug_interactions, clinical_summary
    """
    # Get session
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Map file type to S3 key
    key_mapping = {
        "transcript": session.get("s3_transcript_key"),
        "soap_note": session.get("s3_soap_note_key"),
        "diagnoses": session.get("s3_diagnoses_key"),
        "drug_interactions": session.get("s3_drug_interactions_key"),
        "clinical_summary": session.get("s3_clinical_summary_key")
    }
    
    s3_key = key_mapping.get(file_type)
    if not s3_key:
        raise HTTPException(status_code=404, detail=f"S3 file not found for type: {file_type}")
    
    try:
        # Get file from S3
        response = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
        content = response['Body'].read().decode('utf-8')
        
        # Return appropriate content type
        if file_type == "clinical_summary":
            return JSONResponse(content={"content": content, "s3_key": s3_key})
        else:
            return JSONResponse(content={"data": json.loads(content), "s3_key": s3_key})
    
    except ClientError as e:
        logger.error(f"Failed to retrieve from S3: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve file from S3: {str(e)}")

@api_router.post("/sessions/{session_id}/upload-audio")
async def upload_audio(session_id: str, file: UploadFile = File(...)):
    """Upload audio file to a session"""
    # Validate session exists
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Validate file type
    allowed_extensions = {'.wav', '.mp3', '.mp4', '.m4a', '.flac', '.ogg', '.webm'}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}")
    
    # Save file
    filename = f"{session_id}{file_ext}"
    file_path = UPLOAD_DIR / filename
    
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # Update session
    await db.sessions.update_one(
        {"id": session_id},
        {"$set": {
            "audio_filename": filename,
            "status": "audio_uploaded",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Audio uploaded successfully", "filename": filename}

@api_router.post("/sessions/{session_id}/process")
async def process_session(session_id: str):
    """Process the audio and generate all medical documentation"""
    # Get session
    session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not session.get("audio_filename"):
        raise HTTPException(status_code=400, detail="No audio file uploaded")
    
    # Update status to processing
    await db.sessions.update_one(
        {"id": session_id},
        {"$set": {"status": "processing", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    try:
        file_path = str(UPLOAD_DIR / session["audio_filename"])
        language = session.get("language", "en")
        
        # Step 1: Transcribe audio using AWS Transcribe
        logger.info(f"Transcribing audio for session {session_id} using AWS Transcribe")
        transcript = await transcribe_audio_with_aws(file_path, language)
        
        # Upload transcript to S3
        transcript_s3_key = f"sessions/{session_id}/transcript.json"
        transcript_data = [seg.model_dump() for seg in transcript]
        await upload_json_to_s3(transcript_data, transcript_s3_key)
        logger.info(f"Transcript uploaded to S3: {transcript_s3_key}")
        
        # Step 2: Generate SOAP note
        logger.info(f"Generating SOAP note for session {session_id}")
        soap_note = await generate_soap_note(transcript, language)
        
        # Upload SOAP note to S3
        soap_s3_key = f"sessions/{session_id}/soap_note.json"
        await upload_json_to_s3(soap_note.model_dump(), soap_s3_key)
        logger.info(f"SOAP note uploaded to S3: {soap_s3_key}")
        
        # Step 3: Generate differential diagnoses
        logger.info(f"Generating diagnoses for session {session_id}")
        diagnoses = await generate_diagnoses(transcript, soap_note)
        
        # Upload diagnoses to S3
        diagnoses_s3_key = f"sessions/{session_id}/diagnoses.json"
        diagnoses_data = [d.model_dump() for d in diagnoses]
        await upload_json_to_s3(diagnoses_data, diagnoses_s3_key)
        logger.info(f"Diagnoses uploaded to S3: {diagnoses_s3_key}")
        
        # Step 4: Check drug interactions
        logger.info(f"Checking drug interactions for session {session_id}")
        drug_interactions = await check_drug_interactions(soap_note)
        
        # Upload drug interactions to S3
        drug_interactions_s3_key = f"sessions/{session_id}/drug_interactions.json"
        drug_interactions_data = [di.model_dump() for di in drug_interactions]
        await upload_json_to_s3(drug_interactions_data, drug_interactions_s3_key)
        logger.info(f"Drug interactions uploaded to S3: {drug_interactions_s3_key}")
        
        # Step 5: Generate clinical summary
        logger.info(f"Generating clinical summary for session {session_id}")
        clinical_summary = await generate_clinical_summary(transcript, soap_note, diagnoses)
        
        # Upload clinical summary to S3
        clinical_summary_s3_key = f"sessions/{session_id}/clinical_summary.txt"
        await upload_text_to_s3(clinical_summary, clinical_summary_s3_key)
        logger.info(f"Clinical summary uploaded to S3: {clinical_summary_s3_key}")
        
        # Update session with results (store both content and S3 keys)
        await db.sessions.update_one(
            {"id": session_id},
            {"$set": {
                "transcript": transcript_data,
                "soap_note": soap_note.model_dump(),
                "diagnoses": diagnoses_data,
                "drug_interactions": drug_interactions_data,
                "clinical_summary": clinical_summary,
                "s3_transcript_key": transcript_s3_key,
                "s3_soap_note_key": soap_s3_key,
                "s3_diagnoses_key": diagnoses_s3_key,
                "s3_drug_interactions_key": drug_interactions_s3_key,
                "s3_clinical_summary_key": clinical_summary_s3_key,
                "status": "completed",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Return updated session
        updated_session = await db.sessions.find_one({"id": session_id}, {"_id": 0})
        return deserialize_session(updated_session)
        
    except Exception as e:
        logger.error(f"Processing error for session {session_id}: {e}")
        await db.sessions.update_one(
            {"id": session_id},
            {"$set": {"status": "error", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/transcribe-text")
async def transcribe_text_input(text: str = Form(...), language: str = Form("en")):
    """Process text input directly (for demo purposes)"""
    try:
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=f"text-{uuid.uuid4()}",
            system_message="""You are an expert medical conversation analyzer. Parse the given text as a medical conversation between a doctor and patient."""
        ).with_model("gemini", "gemini-2.5-flash")

        message = UserMessage(
            text=f"""Parse this medical conversation text and identify speakers (Doctor and Patient):

{text}

Return as JSON array:
[
  {{"speaker": "Doctor", "text": "...", "timestamp": "00:00"}},
  {{"speaker": "Patient", "text": "...", "timestamp": "00:05"}}
]"""
        )

        response = await chat.send_message(message)
        
        cleaned_response = response.strip()
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.split("```")[1]
            if cleaned_response.startswith("json"):
                cleaned_response = cleaned_response[4:]
        cleaned_response = cleaned_response.strip()
        
        transcript_data = json.loads(cleaned_response)
        transcript = [TranscriptSegment(**seg) for seg in transcript_data]
        
        # Generate all documentation
        soap_note = await generate_soap_note(transcript, language)
        diagnoses = await generate_diagnoses(transcript, soap_note)
        drug_interactions = await check_drug_interactions(soap_note)
        clinical_summary = await generate_clinical_summary(transcript, soap_note, diagnoses)
        
        return {
            "transcript": [seg.model_dump() for seg in transcript],
            "soap_note": soap_note.model_dump(),
            "diagnoses": [d.model_dump() for d in diagnoses],
            "drug_interactions": [di.model_dump() for di in drug_interactions],
            "clinical_summary": clinical_summary
        }
        
    except Exception as e:
        logger.error(f"Text processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
