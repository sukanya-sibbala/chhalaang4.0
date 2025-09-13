from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

class TranscriptionRequest(BaseModel):
    audio_data: str  # base64 encoded audio
    session_id: Optional[str] = None
    patient_id: Optional[str] = None

class QuestionGenerationRequest(BaseModel):
    text: str
    context: Optional[str] = None

class SessionStartRequest(BaseModel):
    patient_id: str
    doctor_id: str

class TranscriptionResponse(BaseModel):
    transcription: str
    session_id: str
    success: bool

class QuestionResponse(BaseModel):
    questions: List[Dict]
    session_id: str

class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: datetime