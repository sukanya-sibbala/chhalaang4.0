from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class TranscriptionSession(Base):
    __tablename__ = "transcription_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    patient_id = Column(String, index=True)
    doctor_id = Column(String, index=True)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    status = Column(String, default="active")

class TranscriptionChunk(Base):
    __tablename__ = "transcription_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    text = Column(Text)
    confidence = Column(Integer)
    speaker = Column(String, nullable=True)

class GeneratedQuestion(Base):
    __tablename__ = "generated_questions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    original_text = Column(Text)
    questions = Column(JSON)  # Store as JSON array
    context = Column(Text, nullable=True)