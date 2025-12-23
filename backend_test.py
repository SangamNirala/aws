#!/usr/bin/env python3
"""
MediScribe AI Backend Testing Suite
Tests the Gemini-based transcription system and S3 storage integration
"""

import requests
import json
import time
import os
import tempfile
import wave
import struct
import math
from pathlib import Path

# Backend URL from frontend .env
BACKEND_URL = "https://gemini-transcribe.preview.emergentagent.com/api"

class MediScribeBackendTester:
    def __init__(self):
        self.session_id = None
        self.test_results = {}
        
    def log_test(self, test_name, success, message, details=None):
        """Log test results"""
        self.test_results[test_name] = {
            "success": success,
            "message": message,
            "details": details or {}
        }
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def create_test_audio_file(self, duration=5, sample_rate=44100):
        """Create a simple test audio file (sine wave)"""
        try:
            # Create a temporary WAV file
            temp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
            
            # Generate sine wave audio data
            frames = []
            for i in range(int(duration * sample_rate)):
                # Generate a 440Hz sine wave (A note)
                value = int(32767 * math.sin(2 * math.pi * 440 * i / sample_rate))
                frames.append(struct.pack('<h', value))
            
            # Write WAV file
            with wave.open(temp_file.name, 'wb') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(b''.join(frames))
            
            return temp_file.name
        except Exception as e:
            print(f"Failed to create test audio file: {e}")
            return None
    
    def test_health_check(self):
        """Test the health check endpoint"""
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                gemini_configured = data.get('gemini_configured', False)
                s3_configured = data.get('s3_configured', False)
                
                if gemini_configured and s3_configured:
                    self.log_test("Health Check", True, "Gemini and S3 properly configured", data)
                else:
                    self.log_test("Health Check", False, f"Configuration issues - Gemini: {gemini_configured}, S3: {s3_configured}", data)
            else:
                self.log_test("Health Check", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Health Check", False, f"Request failed: {str(e)}")
    
    def test_create_session(self):
        """Test session creation"""
        try:
            session_data = {
                "patient_name": "Dr. Sarah Johnson",
                "language": "en",
                "notes": "Test session for Gemini transcription"
            }
            
            response = requests.post(f"{BACKEND_URL}/sessions", json=session_data, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.session_id = data.get('id')
                if self.session_id:
                    self.log_test("Session Creation", True, f"Session created with ID: {self.session_id}", data)
                else:
                    self.log_test("Session Creation", False, "No session ID returned", data)
            else:
                self.log_test("Session Creation", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Session Creation", False, f"Request failed: {str(e)}")
    
    def test_audio_upload(self):
        """Test audio file upload"""
        if not self.session_id:
            self.log_test("Audio Upload", False, "No session ID available")
            return
            
        try:
            # Create test audio file
            audio_file_path = self.create_test_audio_file()
            if not audio_file_path:
                self.log_test("Audio Upload", False, "Failed to create test audio file")
                return
            
            # Upload the audio file
            with open(audio_file_path, 'rb') as audio_file:
                files = {'file': ('test_audio.wav', audio_file, 'audio/wav')}
                response = requests.post(
                    f"{BACKEND_URL}/sessions/{self.session_id}/upload-audio",
                    files=files,
                    timeout=30
                )
            
            # Clean up temp file
            os.unlink(audio_file_path)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test("Audio Upload", True, f"Audio uploaded: {data.get('filename')}", data)
            else:
                self.log_test("Audio Upload", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Audio Upload", False, f"Request failed: {str(e)}")
    
    def test_session_processing(self):
        """Test the main processing endpoint that uses Gemini transcription"""
        if not self.session_id:
            self.log_test("Session Processing", False, "No session ID available")
            return
            
        try:
            print("Starting session processing (this may take 30-60 seconds)...")
            response = requests.post(
                f"{BACKEND_URL}/sessions/{self.session_id}/process",
                timeout=120  # Extended timeout for AI processing
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check if all expected fields are present
                required_fields = ['transcript', 'soap_note', 'diagnoses', 'drug_interactions', 'clinical_summary']
                s3_keys = ['s3_transcript_key', 's3_soap_note_key', 's3_diagnoses_key', 's3_drug_interactions_key', 's3_clinical_summary_key']
                
                missing_fields = [field for field in required_fields if not data.get(field)]
                missing_s3_keys = [key for key in s3_keys if not data.get(key)]
                
                if not missing_fields and not missing_s3_keys:
                    # Check transcript format for speaker identification
                    transcript = data.get('transcript', [])
                    has_speakers = any(seg.get('speaker') in ['Doctor', 'Patient'] for seg in transcript)
                    
                    details = {
                        "transcript_segments": len(transcript),
                        "has_speaker_identification": has_speakers,
                        "soap_note_sections": list(data.get('soap_note', {}).keys()),
                        "diagnoses_count": len(data.get('diagnoses', [])),
                        "drug_interactions_count": len(data.get('drug_interactions', [])),
                        "s3_keys_present": len([k for k in s3_keys if data.get(k)])
                    }
                    
                    self.log_test("Session Processing", True, "Gemini transcription and S3 storage completed successfully", details)
                else:
                    error_details = {}
                    if missing_fields:
                        error_details["missing_content_fields"] = missing_fields
                    if missing_s3_keys:
                        error_details["missing_s3_keys"] = missing_s3_keys
                    
                    self.log_test("Session Processing", False, "Missing required fields in response", error_details)
            else:
                self.log_test("Session Processing", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Session Processing", False, f"Request failed: {str(e)}")
    
    def test_get_sessions(self):
        """Test retrieving all sessions"""
        try:
            response = requests.get(f"{BACKEND_URL}/sessions", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                session_count = len(data)
                self.log_test("Get Sessions", True, f"Retrieved {session_count} sessions", {"count": session_count})
            else:
                self.log_test("Get Sessions", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Get Sessions", False, f"Request failed: {str(e)}")
    
    def test_get_specific_session(self):
        """Test retrieving a specific session"""
        if not self.session_id:
            self.log_test("Get Specific Session", False, "No session ID available")
            return
            
        try:
            response = requests.get(f"{BACKEND_URL}/sessions/{self.session_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                self.log_test("Get Specific Session", True, f"Session retrieved with status: {status}", {"session_id": self.session_id})
            else:
                self.log_test("Get Specific Session", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Get Specific Session", False, f"Request failed: {str(e)}")
    
    def test_s3_file_retrieval(self):
        """Test S3 file retrieval endpoints"""
        if not self.session_id:
            self.log_test("S3 File Retrieval", False, "No session ID available")
            return
            
        file_types = ['transcript', 'soap_note', 'diagnoses', 'drug_interactions', 'clinical_summary']
        successful_retrievals = 0
        
        for file_type in file_types:
            try:
                response = requests.get(
                    f"{BACKEND_URL}/sessions/{self.session_id}/s3-file/{file_type}",
                    timeout=10
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if 's3_key' in data and (data.get('data') or data.get('content')):
                        successful_retrievals += 1
                        print(f"   ✅ {file_type}: Retrieved from S3 key {data['s3_key']}")
                    else:
                        print(f"   ❌ {file_type}: Invalid response format")
                else:
                    print(f"   ❌ {file_type}: HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"   ❌ {file_type}: Request failed - {str(e)}")
        
        if successful_retrievals == len(file_types):
            self.log_test("S3 File Retrieval", True, f"All {successful_retrievals} file types retrieved successfully")
        else:
            self.log_test("S3 File Retrieval", False, f"Only {successful_retrievals}/{len(file_types)} file types retrieved")
    
    def test_session_deletion(self):
        """Test session deletion with S3 cleanup"""
        if not self.session_id:
            self.log_test("Session Deletion", False, "No session ID available")
            return
            
        try:
            response = requests.delete(f"{BACKEND_URL}/sessions/{self.session_id}", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                self.log_test("Session Deletion", True, "Session and S3 files deleted successfully", data)
                
                # Verify session is actually deleted
                verify_response = requests.get(f"{BACKEND_URL}/sessions/{self.session_id}", timeout=10)
                if verify_response.status_code == 404:
                    print("   ✅ Verified: Session no longer exists")
                else:
                    print("   ⚠️  Warning: Session still exists after deletion")
            else:
                self.log_test("Session Deletion", False, f"HTTP {response.status_code}", {"response": response.text})
                
        except Exception as e:
            self.log_test("Session Deletion", False, f"Request failed: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend tests in sequence"""
        print("=" * 60)
        print("MediScribe AI Backend Testing Suite")
        print("Testing Gemini Transcription & S3 Storage Integration")
        print("=" * 60)
        
        # Test sequence following the priority order
        self.test_health_check()
        self.test_create_session()
        self.test_audio_upload()
        self.test_session_processing()  # KEY TEST - Gemini transcription
        self.test_get_sessions()
        self.test_get_specific_session()
        self.test_s3_file_retrieval()
        self.test_session_deletion()
        
        # Summary
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result['success'])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        
        if failed_tests > 0:
            print("\nFAILED TESTS:")
            for test_name, result in self.test_results.items():
                if not result['success']:
                    print(f"❌ {test_name}: {result['message']}")
        
        return self.test_results

if __name__ == "__main__":
    tester = MediScribeBackendTester()
    results = tester.run_all_tests()