import React, { useState, useEffect, useRef, useCallback } from "react";
import { Link, useParams, useNavigate } from "react-router-dom";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Mic,
  Square,
  Upload,
  FileText,
  Brain,
  ShieldCheck,
  Stethoscope,
  Clock,
  Trash2,
  Plus,
  ChevronRight,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Activity,
  FileAudio,
  X,
  Home,
  Zap,
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Audio Waveform Component
const AudioWaveform = ({ isRecording, audioData }) => {
  const bars = 40;
  return (
    <div className="waveform-container" data-testid="audio-waveform">
      {Array.from({ length: bars }).map((_, i) => {
        const height = isRecording 
          ? Math.random() * 60 + 20 
          : audioData?.[i] || 20;
        return (
          <div
            key={i}
            className="waveform-bar-item"
            style={{
              height: `${height}%`,
              animationDelay: `${i * 0.05}s`,
            }}
          />
        );
      })}
    </div>
  );
};

// Processing Steps Component
const ProcessingSteps = ({ currentStep }) => {
  const steps = [
    { id: 1, label: "Transcribing Audio", icon: Mic },
    { id: 2, label: "Generating SOAP Note", icon: FileText },
    { id: 3, label: "Analyzing Diagnoses", icon: Brain },
    { id: 4, label: "Checking Drug Interactions", icon: ShieldCheck },
    { id: 5, label: "Creating Summary", icon: Activity },
  ];

  return (
    <div className="space-y-3" data-testid="processing-steps">
      {steps.map((step) => {
        const status = currentStep > step.id ? "completed" : currentStep === step.id ? "active" : "pending";
        return (
          <div key={step.id} className={`processing-step ${status}`}>
            <div className={`step-icon ${status}`}>
              {status === "completed" ? (
                <CheckCircle2 className="w-5 h-5" />
              ) : status === "active" ? (
                <Loader2 className="w-5 h-5 animate-spin" />
              ) : (
                <step.icon className="w-5 h-5" />
              )}
            </div>
            <span className={`font-medium ${status === "pending" ? "text-slate-400" : "text-slate-900 dark:text-white"}`}>
              {step.label}
            </span>
          </div>
        );
      })}
    </div>
  );
};

// Session History Item
const SessionItem = ({ session, isActive, onClick, onDelete }) => {
  const statusColors = {
    created: "bg-slate-500",
    audio_uploaded: "bg-blue-500",
    processing: "bg-cyan-500 animate-pulse",
    completed: "bg-teal-500",
    error: "bg-red-500",
  };

  return (
    <div
      className={`session-item ${isActive ? "active" : ""}`}
      onClick={onClick}
      data-testid={`session-item-${session.id}`}
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className={`status-dot ${statusColors[session.status]}`} />
          <span className="text-sm font-medium text-slate-900 dark:text-white truncate max-w-[120px]">
            {session.patient_name || "Unnamed Session"}
          </span>
        </div>
        <Button
          variant="ghost"
          size="sm"
          className="h-6 w-6 p-0 hover:bg-red-100 hover:text-red-600"
          onClick={(e) => {
            e.stopPropagation();
            onDelete(session.id);
          }}
          data-testid={`delete-session-${session.id}`}
        >
          <Trash2 className="w-3 h-3" />
        </Button>
      </div>
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <Clock className="w-3 h-3" />
        {new Date(session.created_at).toLocaleDateString()}
      </div>
    </div>
  );
};

// SOAP Notes Display
const SOAPNotes = ({ soapNote }) => {
  if (!soapNote) return <EmptyState message="No SOAP notes generated yet" icon={FileText} />;

  const sections = [
    { key: "subjective", label: "Subjective", letter: "S", className: "soap-section-s" },
    { key: "objective", label: "Objective", letter: "O", className: "soap-section-o" },
    { key: "assessment", label: "Assessment", letter: "A", className: "soap-section-a" },
    { key: "plan", label: "Plan", letter: "P", className: "soap-section-p" },
  ];

  return (
    <div className="space-y-4" data-testid="soap-notes">
      {sections.map((section) => (
        <div key={section.key} className={`soap-section ${section.className}`}>
          <div className="soap-label">
            <span className="w-6 h-6 rounded-full bg-current/20 flex items-center justify-center text-xs font-bold">
              {section.letter}
            </span>
            {section.label}
          </div>
          <p className="font-mono text-sm text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
            {soapNote[section.key] || "Not available"}
          </p>
        </div>
      ))}
    </div>
  );
};

// Transcript Display
const TranscriptView = ({ transcript }) => {
  if (!transcript || transcript.length === 0) {
    return <EmptyState message="No transcript available" icon={Mic} />;
  }

  return (
    <div className="space-y-2" data-testid="transcript-view">
      {transcript.map((segment, i) => (
        <div key={i} className="transcript-segment">
          <div className="flex-shrink-0">
            <span className={`speaker-badge ${segment.speaker?.toLowerCase() === "doctor" ? "doctor" : "patient"}`}>
              {segment.speaker}
            </span>
          </div>
          <div className="flex-1">
            <p className="text-slate-700 dark:text-slate-300">{segment.text}</p>
            {segment.timestamp && (
              <span className="text-xs text-slate-400 font-mono">{segment.timestamp}</span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
};

// Diagnoses Display
const DiagnosesView = ({ diagnoses }) => {
  if (!diagnoses || diagnoses.length === 0) {
    return <EmptyState message="No diagnoses generated" icon={Brain} />;
  }

  return (
    <div className="space-y-4" data-testid="diagnoses-view">
      {diagnoses.map((diagnosis, i) => (
        <div key={i} className="diagnosis-card">
          <div className="flex items-start justify-between mb-3">
            <h4 className="font-semibold text-slate-900 dark:text-white">{diagnosis.condition}</h4>
            {diagnosis.icd_code && (
              <Badge variant="outline" className="font-mono text-xs">
                {diagnosis.icd_code}
              </Badge>
            )}
          </div>
          <div className="mb-3">
            <div className="flex items-center justify-between text-sm mb-1">
              <span className="text-slate-500">Confidence</span>
              <span className="font-semibold text-cyan-600">{(diagnosis.confidence * 100).toFixed(0)}%</span>
            </div>
            <div className="confidence-bar">
              <div className="confidence-fill" style={{ width: `${diagnosis.confidence * 100}%` }} />
            </div>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400">{diagnosis.reasoning}</p>
        </div>
      ))}
    </div>
  );
};

// Drug Interactions Display
const DrugInteractionsView = ({ interactions }) => {
  if (!interactions || interactions.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-8 text-center" data-testid="no-interactions">
        <CheckCircle2 className="w-16 h-16 text-teal-500 mb-4" />
        <h3 className="font-semibold text-slate-900 dark:text-white mb-2">No Drug Interactions Found</h3>
        <p className="text-sm text-slate-500">The prescribed medications appear safe to use together.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4" data-testid="drug-interactions-view">
      {interactions.map((interaction, i) => (
        <div key={i} className={`interaction-alert ${interaction.severity}`}>
          <div className="flex items-start gap-3">
            <AlertTriangle className={`w-5 h-5 flex-shrink-0 ${
              interaction.severity === "high" ? "text-red-500" :
              interaction.severity === "moderate" ? "text-amber-500" : "text-green-500"
            }`} />
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="font-semibold text-slate-900 dark:text-white">
                  {interaction.drug1} + {interaction.drug2}
                </span>
                <Badge className={`severity-${interaction.severity} text-xs`}>
                  {interaction.severity.toUpperCase()}
                </Badge>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400">{interaction.description}</p>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};

// Clinical Summary Display
const ClinicalSummary = ({ summary }) => {
  if (!summary) return <EmptyState message="No clinical summary available" icon={Activity} />;

  return (
    <div className="p-6 bg-slate-50 dark:bg-slate-900 rounded-xl" data-testid="clinical-summary">
      <h4 className="font-semibold text-slate-900 dark:text-white mb-4 flex items-center gap-2">
        <Activity className="w-5 h-5 text-cyan-500" />
        Clinical Summary
      </h4>
      <p className="text-slate-700 dark:text-slate-300 leading-relaxed whitespace-pre-wrap">{summary}</p>
    </div>
  );
};

// Empty State Component
const EmptyState = ({ message, icon: Icon }) => (
  <div className="empty-state">
    <Icon className="empty-state-icon" />
    <p className="text-slate-500">{message}</p>
  </div>
);

// Main Dashboard Component
export default function Dashboard() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  
  // State
  const [sessions, setSessions] = useState([]);
  const [currentSession, setCurrentSession] = useState(null);
  const [isRecording, setIsRecording] = useState(false);
  const [recordingTime, setRecordingTime] = useState(0);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processingStep, setProcessingStep] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [patientName, setPatientName] = useState("");
  const [language, setLanguage] = useState("en");
  const [activeTab, setActiveTab] = useState("transcript");
  
  // Refs
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const timerRef = useRef(null);
  const fileInputRef = useRef(null);

  // Fetch sessions
  const fetchSessions = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/sessions`);
      setSessions(response.data);
    } catch (error) {
      console.error("Failed to fetch sessions:", error);
    }
  }, []);

  // Fetch single session
  const fetchSession = useCallback(async (id) => {
    try {
      const response = await axios.get(`${API}/sessions/${id}`);
      setCurrentSession(response.data);
    } catch (error) {
      toast.error("Failed to load session");
    }
  }, []);

  useEffect(() => {
    fetchSessions();
  }, [fetchSessions]);

  useEffect(() => {
    if (sessionId) {
      fetchSession(sessionId);
    }
  }, [sessionId, fetchSession]);

  // Recording timer
  useEffect(() => {
    if (isRecording) {
      timerRef.current = setInterval(() => {
        setRecordingTime((prev) => prev + 1);
      }, 1000);
    } else {
      clearInterval(timerRef.current);
      setRecordingTime(0);
    }
    return () => clearInterval(timerRef.current);
  }, [isRecording]);

  // Format time
  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, "0")}:${secs.toString().padStart(2, "0")}`;
  };

  // Start recording
  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        audioChunksRef.current.push(event.data);
      };

      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        const file = new File([audioBlob], "recording.webm", { type: "audio/webm" });
        setUploadedFile(file);
        stream.getTracks().forEach((track) => track.stop());
      };

      mediaRecorder.start();
      setIsRecording(true);
      toast.success("Recording started");
    } catch (error) {
      toast.error("Could not access microphone. Please grant permission.");
    }
  };

  // Stop recording
  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
      setIsRecording(false);
      toast.success("Recording stopped");
    }
  };

  // Handle file drop
  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file && isValidAudioFile(file)) {
      setUploadedFile(file);
      toast.success(`File selected: ${file.name}`);
    } else {
      toast.error("Invalid file type. Please upload an audio file.");
    }
  };

  const isValidAudioFile = (file) => {
    const validTypes = ["audio/wav", "audio/mp3", "audio/mpeg", "audio/mp4", "audio/m4a", "audio/flac", "audio/ogg", "audio/webm"];
    return validTypes.includes(file.type) || file.name.match(/\.(wav|mp3|mp4|m4a|flac|ogg|webm)$/i);
  };

  // Handle file input
  const handleFileInput = (e) => {
    const file = e.target.files[0];
    if (file && isValidAudioFile(file)) {
      setUploadedFile(file);
      toast.success(`File selected: ${file.name}`);
    } else {
      toast.error("Invalid file type. Please upload an audio file.");
    }
  };

  // Create and process session
  const processAudio = async () => {
    if (!uploadedFile) {
      toast.error("Please record or upload an audio file first");
      return;
    }

    setIsProcessing(true);
    setProcessingStep(1);

    try {
      // Create session
      const sessionResponse = await axios.post(`${API}/sessions`, {
        patient_name: patientName || "Patient",
        language: language,
      });
      const newSession = sessionResponse.data;
      
      // Upload audio
      const formData = new FormData();
      formData.append("file", uploadedFile);
      await axios.post(`${API}/sessions/${newSession.id}/upload-audio`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });

      // Process session
      setProcessingStep(2);
      
      // Simulate step progression
      const stepInterval = setInterval(() => {
        setProcessingStep((prev) => Math.min(prev + 1, 5));
      }, 3000);

      const processResponse = await axios.post(`${API}/sessions/${newSession.id}/process`);
      
      clearInterval(stepInterval);
      setProcessingStep(5);

      setCurrentSession(processResponse.data);
      navigate(`/dashboard/${newSession.id}`);
      fetchSessions();
      
      toast.success("Processing complete!");
      setUploadedFile(null);
      setPatientName("");
      setActiveTab("transcript");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Processing failed. Please try again.");
    } finally {
      setIsProcessing(false);
      setProcessingStep(0);
    }
  };

  // Delete session
  const deleteSession = async (id) => {
    try {
      await axios.delete(`${API}/sessions/${id}`);
      toast.success("Session deleted");
      fetchSessions();
      if (currentSession?.id === id) {
        setCurrentSession(null);
        navigate("/dashboard");
      }
    } catch (error) {
      toast.error("Failed to delete session");
    }
  };

  // Clear uploaded file
  const clearUploadedFile = () => {
    setUploadedFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  return (
    <div className="min-h-screen bg-slate-100 dark:bg-slate-950" data-testid="dashboard">
      {/* Header */}
      <header className="sticky top-0 z-50 glass border-b border-slate-200/50 dark:border-slate-800/50">
        <div className="flex items-center justify-between px-4 sm:px-6 h-16">
          <div className="flex items-center gap-4">
            <Link to="/" className="flex items-center gap-3" data-testid="logo-link">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-teal-500 flex items-center justify-center">
                <Stethoscope className="w-5 h-5 text-white" />
              </div>
              <div className="hidden sm:block">
                <span className="text-lg font-bold text-slate-900 dark:text-white">MediScribe</span>
                <span className="text-lg font-bold text-cyan-500"> AI</span>
              </div>
            </Link>
          </div>
          <div className="flex items-center gap-4">
            <Badge className="badge-powered hidden sm:inline-flex">
              <Zap className="w-4 h-4 mr-1" />
              Powered by Gemini
            </Badge>
            <Link to="/">
              <Button variant="ghost" size="sm" data-testid="home-btn">
                <Home className="w-4 h-4 mr-2" />
                Home
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="flex h-[calc(100vh-64px)]">
        {/* Sidebar - Session History */}
        <aside className="w-64 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hidden lg:block">
          <div className="p-4">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-slate-900 dark:text-white">Sessions</h2>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setCurrentSession(null);
                  navigate("/dashboard");
                }}
                data-testid="new-session-btn"
              >
                <Plus className="w-4 h-4" />
              </Button>
            </div>
            <ScrollArea className="h-[calc(100vh-180px)]">
              <div className="space-y-2">
                {sessions.map((session) => (
                  <SessionItem
                    key={session.id}
                    session={session}
                    isActive={currentSession?.id === session.id}
                    onClick={() => {
                      setCurrentSession(session);
                      navigate(`/dashboard/${session.id}`);
                    }}
                    onDelete={deleteSession}
                  />
                ))}
                {sessions.length === 0 && (
                  <p className="text-sm text-slate-500 text-center py-8">No sessions yet</p>
                )}
              </div>
            </ScrollArea>
          </div>
        </aside>

        {/* Main Stage */}
        <main className="flex-1 overflow-auto">
          <div className="max-w-6xl mx-auto p-4 sm:p-6 lg:p-8">
            {/* Input Section */}
            {!currentSession && (
              <div className="space-y-6 page-enter" data-testid="input-section">
                <div className="text-center mb-8">
                  <h1 className="text-2xl sm:text-3xl font-bold text-slate-900 dark:text-white mb-2">
                    New Consultation
                  </h1>
                  <p className="text-slate-600 dark:text-slate-400">
                    Record or upload a medical conversation to get started
                  </p>
                </div>

                {/* Patient Info */}
                <Card className="border-slate-200 dark:border-slate-800">
                  <CardContent className="p-6">
                    <div className="grid sm:grid-cols-2 gap-4">
                      <div>
                        <label className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-2 block">
                          Patient Name (Optional)
                        </label>
                        <Input
                          placeholder="Enter patient name"
                          value={patientName}
                          onChange={(e) => setPatientName(e.target.value)}
                          className="focus:ring-cyan-500"
                          data-testid="patient-name-input"
                        />
                      </div>
                      <div>
                        <label className="text-sm font-medium text-slate-700 dark:text-slate-300 mb-2 block">
                          Language
                        </label>
                        <Select value={language} onValueChange={setLanguage}>
                          <SelectTrigger data-testid="language-select">
                            <SelectValue />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="en">English</SelectItem>
                            <SelectItem value="hi">Hindi</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                    </div>
                  </CardContent>
                </Card>

                {/* Recording Section */}
                <Card className="border-slate-200 dark:border-slate-800">
                  <CardContent className="p-6">
                    <div className="text-center mb-6">
                      <h3 className="font-semibold text-slate-900 dark:text-white mb-2">Record Audio</h3>
                      <p className="text-sm text-slate-500">Click the button to start recording</p>
                    </div>
                    
                    <AudioWaveform isRecording={isRecording} />
                    
                    <div className="flex flex-col items-center mt-6">
                      <button
                        className={`record-button ${isRecording ? "recording" : "idle"}`}
                        onClick={isRecording ? stopRecording : startRecording}
                        disabled={isProcessing}
                        data-testid="record-btn"
                      >
                        {isRecording ? (
                          <Square className="w-8 h-8 text-white" />
                        ) : (
                          <Mic className="w-8 h-8 text-white" />
                        )}
                      </button>
                      {isRecording && (
                        <div className="mt-4 font-mono text-2xl text-red-500 font-bold" data-testid="recording-time">
                          {formatTime(recordingTime)}
                        </div>
                      )}
                    </div>
                  </CardContent>
                </Card>

                {/* Upload Section */}
                <Card className="border-slate-200 dark:border-slate-800">
                  <CardContent className="p-6">
                    <div className="text-center mb-4">
                      <h3 className="font-semibold text-slate-900 dark:text-white mb-2">Or Upload Audio File</h3>
                      <p className="text-sm text-slate-500">Supported: WAV, MP3, MP4, M4A, FLAC, OGG, WEBM</p>
                    </div>
                    
                    <div
                      className={`upload-dropzone ${isDragging ? "dragging" : ""}`}
                      onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                      onDragLeave={() => setIsDragging(false)}
                      onDrop={handleDrop}
                      onClick={() => fileInputRef.current?.click()}
                      data-testid="upload-dropzone"
                    >
                      <input
                        ref={fileInputRef}
                        type="file"
                        accept="audio/*"
                        className="hidden"
                        onChange={handleFileInput}
                        data-testid="file-input"
                      />
                      <div className="flex flex-col items-center">
                        <Upload className="w-12 h-12 text-slate-400 mb-4" />
                        <p className="text-slate-600 dark:text-slate-400">
                          Drag & drop your audio file here or <span className="text-cyan-500 font-medium">browse</span>
                        </p>
                      </div>
                    </div>

                    {uploadedFile && (
                      <div className="mt-4 p-4 bg-cyan-50 dark:bg-cyan-950/30 rounded-xl flex items-center justify-between" data-testid="uploaded-file-info">
                        <div className="flex items-center gap-3">
                          <FileAudio className="w-8 h-8 text-cyan-500" />
                          <div>
                            <p className="font-medium text-slate-900 dark:text-white">{uploadedFile.name}</p>
                            <p className="text-sm text-slate-500">{(uploadedFile.size / 1024 / 1024).toFixed(2)} MB</p>
                          </div>
                        </div>
                        <Button variant="ghost" size="sm" onClick={clearUploadedFile} data-testid="clear-file-btn">
                          <X className="w-4 h-4" />
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Process Button */}
                <Button
                  className="w-full h-14 text-lg font-bold bg-gradient-to-r from-cyan-500 to-teal-500 hover:from-cyan-400 hover:to-teal-400 btn-glow"
                  onClick={processAudio}
                  disabled={!uploadedFile || isProcessing}
                  data-testid="process-btn"
                >
                  {isProcessing ? (
                    <>
                      <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                      Processing...
                    </>
                  ) : (
                    <>
                      <Brain className="w-5 h-5 mr-2" />
                      Process with AI
                    </>
                  )}
                </Button>

                {/* Processing Status */}
                {isProcessing && (
                  <Card className="border-cyan-500/30 bg-cyan-50/30 dark:bg-cyan-950/20" data-testid="processing-status">
                    <CardContent className="p-6">
                      <ProcessingSteps currentStep={processingStep} />
                    </CardContent>
                  </Card>
                )}
              </div>
            )}

            {/* Results Section */}
            {currentSession && currentSession.status === "completed" && (
              <div className="space-y-6 page-enter" data-testid="results-section">
                <div className="flex items-center justify-between">
                  <div>
                    <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
                      {currentSession.patient_name || "Session Results"}
                    </h1>
                    <p className="text-slate-500">
                      {new Date(currentSession.created_at).toLocaleString()}
                    </p>
                  </div>
                  <Button
                    variant="outline"
                    onClick={() => {
                      setCurrentSession(null);
                      navigate("/dashboard");
                    }}
                    data-testid="new-consultation-btn"
                  >
                    <Plus className="w-4 h-4 mr-2" />
                    New Consultation
                  </Button>
                </div>

                {/* Clinical Summary */}
                <ClinicalSummary summary={currentSession.clinical_summary} />

                {/* Tabs */}
                <Tabs value={activeTab} onValueChange={setActiveTab} className="tabs-medical">
                  <TabsList className="grid grid-cols-4 gap-2 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl">
                    <TabsTrigger value="transcript" className="rounded-lg" data-testid="tab-transcript">
                      <Mic className="w-4 h-4 mr-2" />
                      <span className="hidden sm:inline">Transcript</span>
                    </TabsTrigger>
                    <TabsTrigger value="soap" className="rounded-lg" data-testid="tab-soap">
                      <FileText className="w-4 h-4 mr-2" />
                      <span className="hidden sm:inline">SOAP</span>
                    </TabsTrigger>
                    <TabsTrigger value="diagnosis" className="rounded-lg" data-testid="tab-diagnosis">
                      <Brain className="w-4 h-4 mr-2" />
                      <span className="hidden sm:inline">Diagnosis</span>
                    </TabsTrigger>
                    <TabsTrigger value="alerts" className="rounded-lg" data-testid="tab-alerts">
                      <ShieldCheck className="w-4 h-4 mr-2" />
                      <span className="hidden sm:inline">Alerts</span>
                    </TabsTrigger>
                  </TabsList>

                  <Card className="mt-4 border-slate-200 dark:border-slate-800">
                    <CardContent className="p-6">
                      <TabsContent value="transcript" className="mt-0">
                        <TranscriptView transcript={currentSession.transcript} />
                      </TabsContent>
                      <TabsContent value="soap" className="mt-0">
                        <SOAPNotes soapNote={currentSession.soap_note} />
                      </TabsContent>
                      <TabsContent value="diagnosis" className="mt-0">
                        <DiagnosesView diagnoses={currentSession.diagnoses} />
                      </TabsContent>
                      <TabsContent value="alerts" className="mt-0">
                        <DrugInteractionsView interactions={currentSession.drug_interactions} />
                      </TabsContent>
                    </CardContent>
                  </Card>
                </Tabs>
              </div>
            )}

            {/* Processing/Loading State */}
            {currentSession && currentSession.status === "processing" && (
              <Card className="border-cyan-500/30" data-testid="session-processing">
                <CardContent className="p-8">
                  <div className="flex flex-col items-center text-center">
                    <Loader2 className="w-16 h-16 text-cyan-500 animate-spin mb-4" />
                    <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-2">Processing Session</h3>
                    <p className="text-slate-500">This may take a minute...</p>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Error State */}
            {currentSession && currentSession.status === "error" && (
              <Card className="border-red-500/30" data-testid="session-error">
                <CardContent className="p-8">
                  <div className="flex flex-col items-center text-center">
                    <AlertTriangle className="w-16 h-16 text-red-500 mb-4" />
                    <h3 className="text-xl font-bold text-slate-900 dark:text-white mb-2">Processing Failed</h3>
                    <p className="text-slate-500 mb-4">There was an error processing this session.</p>
                    <Button
                      variant="outline"
                      onClick={() => {
                        setCurrentSession(null);
                        navigate("/dashboard");
                      }}
                    >
                      Try Again
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
