import os
import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from dotenv import load_dotenv

from app.services.transcription import TranscriptionService
from app.services.question_generation import QuestionService
from app.db.session import engine, Base
from app.api.endpoints import api_router

# Load environment variables
load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logging.info("Database tables created")
    yield
    # Shutdown: Clean up resources
    logging.info("Shutting down application")

app = FastAPI(
    title="ACKO TeleMER API",
    description="AI-enabled Real-time Transcription and Question Generation",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api/v1")

# WebSocket endpoint for real-time transcription
@app.websocket("/ws/transcribe")
async def websocket_transcription(websocket: WebSocket):
    await websocket.accept()
    transcription_service = TranscriptionService()
    
    try:
        while True:
            # Receive audio data from client
            data = await websocket.receive_bytes()
            
            # Process audio for transcription
            transcription = await transcription_service.transcribe_audio(data)
            
            # Send transcription back to client
            await websocket.send_json({
                "type": "transcription",
                "data": transcription
            })
            
            # Generate questions from transcription
            questions = await QuestionService.generate_questions(transcription)
            
            if questions:
                await websocket.send_json({
                    "type": "questions",
                    "data": questions
                })
                
    except WebSocketDisconnect:
        logging.info("WebSocket disconnected")
    except Exception as e:
        logging.error(f"WebSocket error: {str(e)}")
        await websocket.close(code=1011)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "ACKO TeleMER API"}

# Serve frontend in production
@app.get("/", include_in_schema=False)
async def serve_frontend():
    return FileResponse("frontend/build/index.html")

app.mount("/", StaticFiles(directory="frontend/build"), name="frontend")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8000)))