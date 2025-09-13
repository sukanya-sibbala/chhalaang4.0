import os
import azure.cognitiveservices.speech as speechsdk
import logging
from typing import Optional
import asyncio
from functools import lru_cache

class TranscriptionService:
    def __init__(self):
        self.speech_key = os.getenv("AZURE_SPEECH_KEY")
        self.speech_region = os.getenv("AZURE_SPEECH_REGION")
        self.speech_config = self._get_speech_config()
    
    @lru_cache(maxsize=1)
    def _get_speech_config(self):
        """Get Azure Speech SDK configuration"""
        try:
            speech_config = speechsdk.SpeechConfig(
                subscription=self.speech_key, 
                region=self.speech_region
            )
            speech_config.speech_recognition_language = "en-US"
            speech_config.set_property(
                speechsdk.PropertyId.SpeechServiceConnection_InitialSilenceTimeoutMs, 
                "5000"
            )
            return speech_config
        except Exception as e:
            logging.error(f"Speech config error: {str(e)}")
            raise
    
    async def transcribe_audio(self, audio_data: bytes) -> Optional[str]:
        """Transcribe audio bytes to text using Azure Speech Services"""
        try:
            # Create audio stream from bytes
            audio_stream = speechsdk.audio.PushAudioInputStream()
            audio_stream.write(audio_data)
            audio_stream.close()
            
            audio_config = speechsdk.audio.AudioConfig(stream=audio_stream)
            speech_recognizer = speechsdk.SpeechRecognizer(
                speech_config=self.speech_config, 
                audio_config=audio_config
            )
            
            # Perform transcription
            result = await asyncio.get_event_loop().run_in_executor(
                None, 
                speech_recognizer.recognize_once
            )
            
            if result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return result.text
            elif result.reason == speechsdk.ResultReason.NoMatch:
                logging.warning("No speech could be recognized")
            else:
                logging.error(f"Speech recognition failed: {result.reason}")
                
            return None
            
        except Exception as e:
            logging.error(f"Transcription error: {str(e)}")
            return None
    
    def continuous_transcription(self, audio_stream):
        """Set up continuous transcription for real-time audio streams"""
        audio_config = speechsdk.audio.AudioConfig(stream=audio_stream)
        speech_recognizer = speechsdk.SpeechRecognizer(
            speech_config=self.speech_config, 
            audio_config=audio_config
        )
        
        def recognized_cb(evt):
            if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
                return evt.result.text
            return None
        
        speech_recognizer.recognized.connect(recognized_cb)
        speech_recognizer.start_continuous_recognition()
        
        return speech_recognizer