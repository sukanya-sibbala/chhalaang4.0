from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import uuid

from app.services.transcription import TranscriptionService
from app.services.question_generation import QuestionService
from app.models import TranscriptionSession, TranscriptionChunk, GeneratedQuestion
from app.db.session import get_db
from sqlalchemy.orm import Session

router = APIRouter()

class TranscriptionRequest(BaseModel):
    audio_data: str  # base64 encoded audio
    session_id: Optional[str] = None
    patient_id: Optional[str] = None

class QuestionGenerationRequest(BaseModel):
    text: str
    context: Optional[str] = None

class SessionResponse(BaseModel):
    session_id: str
    status: str
    start_time: datetime

@router.post("/transcribe", response_model=dict)
async def transcribe_audio(
    request: TranscriptionRequest, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Transcribe audio and generate questions"""
    try:
        # Decode base64 audio
        import base64
        audio_bytes = base64.b64decode(request.audio_data)
        
        # Transcribe audio
        transcription_service = TranscriptionService()
        transcription = await transcription_service.transcribe_audio(audio_bytes)
        
        if not transcription:
            raise HTTPException(status_code=400, detail="Transcription failed")
        
        # Store transcription chunk
        session_id = request.session_id or str(uuid.uuid4())
        chunk = TranscriptionChunk(
            session_id=session_id,
            text=transcription,
            confidence=85  # Example value
        )
        db.add(chunk)
        db.commit()
        
        # Generate questions in background
        background_tasks.add_task(
            generate_and_store_questions,
            transcription,
            session_id,
            db
        )
        
        return {
            "transcription": transcription,
            "session_id": session_id,
            "success": True
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/generate-questions", response_model=List[dict])
async def generate_questions(
    request: QuestionGenerationRequest,
    db: Session = Depends(get_db)
):
    """Generate questions from text"""
    try:
        question_service = QuestionService()
        questions = await question_service.generate_questions(
            request.text, 
            request.context
        )
        
        return questions
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/sessions/{session_id}/transcriptions")
async def get_session_transcriptions(
    session_id: str,
    db: Session = Depends(get_db)
):
    """Get all transcriptions for a session"""
    chunks = db.query(TranscriptionChunk).filter(
        TranscriptionChunk.session_id == session_id
    ).order_by(TranscriptionChunk.timestamp).all()
    
    return {
        "session_id": session_id,
        "transcriptions": [
            {"text": chunk.text, "timestamp": chunk.timestamp} 
            for chunk in chunks
        ]
    }

async def generate_and_store_questions(text: str, session_id: str, db: Session):
    """Background task to generate and store questions"""
    try:
        question_service = QuestionService()
        questions = await question_service.generate_questions(text)
        
        if questions:
            question_record = GeneratedQuestion(
                session_id=session_id,
                original_text=text,
                questions=questions
            )
            db.add(question_record)
            db.commit()
    except Exception as e:
        logging.error(f"Background question generation failed: {str(e)}")