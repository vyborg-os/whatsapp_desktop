"""
Voice Manager - Handles speech-to-text and text-to-speech functionality.
"""

import asyncio
import logging
from typing import Optional, Any
import tempfile
import os
from pathlib import Path

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False

try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

logger = logging.getLogger(__name__)

class VoiceManager:
    """Manages voice input and output for the AI Desktop Agent."""
    
    def __init__(self, config):
        self.config = config
        self.whisper_model = None
        self.recognizer = None
        self.microphone = None
        self.tts_engine = None
        
        self._initialize_stt()
        self._initialize_tts()
    
    def _initialize_stt(self):
        """Initialize speech-to-text engine."""
        logger.info("🎤 Initializing speech-to-text...")
        
        try:
            if self.config.voice.stt_model == "whisper" and WHISPER_AVAILABLE:
                self.whisper_model = whisper.load_model(self.config.voice.whisper_model)
                logger.info(f"✅ Whisper model loaded: {self.config.voice.whisper_model}")
            
            elif SPEECH_RECOGNITION_AVAILABLE:
                self.recognizer = sr.Recognizer()
                self.microphone = sr.Microphone()
                
                # Adjust for ambient noise
                with self.microphone as source:
                    self.recognizer.adjust_for_ambient_noise(source)
                
                logger.info("✅ STT initialized with SpeechRecognition")
            else:
                logger.warning("⚠️ SpeechRecognition not available, trying macOS fallback...")
                # Try macOS voice input fallback
                try:
                    from .macos_voice import MacOSVoiceInput
                    self.macos_voice = MacOSVoiceInput()
                    if self.macos_voice.is_available:
                        logger.info("✅ macOS voice input fallback available")
                    else:
                        self.macos_voice = None
                        logger.warning("⚠️ No voice input available")
                except ImportError:
                    self.macos_voice = None
                    logger.warning("⚠️ macOS voice fallback not available")
        except Exception as e:
            logger.error(f"❌ Failed to initialize STT: {e}")
            self.recognizer = None
            self.microphone = None
            # Try macOS fallback
            try:
                from .macos_voice import MacOSVoiceInput
                self.macos_voice = MacOSVoiceInput()
            except ImportError:
                self.macos_voice = None
    
    def _initialize_tts(self):
        """Initialize text-to-speech engine."""
        logger.info("🔊 Initializing text-to-speech...")
        
        try:
            if PYTTSX3_AVAILABLE:
                self.tts_engine = pyttsx3.init()
                
                # Configure TTS settings
                voices = self.tts_engine.getProperty('voices')
                if voices:
                    # Try to use a pleasant voice
                    for voice in voices:
                        if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                            self.tts_engine.setProperty('voice', voice.id)
                            break
                
                # Set speech rate and volume
                self.tts_engine.setProperty('rate', 180)  # Speed
                self.tts_engine.setProperty('volume', 0.8)  # Volume
                
                logger.info("✅ TTS engine initialized")
            else:
                logger.warning("⚠️ No TTS engine available")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize TTS: {e}")
    
    def is_available(self) -> bool:
        """Check if voice functionality is available."""
        return (self.whisper_model is not None or 
                self.recognizer is not None or 
                self.tts_engine is not None)
    
    async def speech_to_text(self, audio_data: bytes = None, duration: int = 5) -> str:
        """Convert speech to text."""
        try:
            if audio_data:
                # Process provided audio data
                return await self._process_audio_data(audio_data)
            else:
                # Record from microphone
                return await self._record_and_transcribe(duration)
                
        except Exception as e:
            logger.error(f"Speech-to-text error: {e}")
            return ""
    
    async def _process_audio_data(self, audio_data: bytes) -> str:
        """Process audio data using Whisper."""
        if not self.whisper_model:
            return ""
        
        try:
            # Save audio data to temporary file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_path = temp_file.name
            
            # Transcribe using Whisper
            result = self.whisper_model.transcribe(temp_path)
            text = result["text"].strip()
            
            # Clean up temporary file
            os.unlink(temp_path)
            
            logger.info(f"🎤 Transcribed: {text}")
            return text
            
        except Exception as e:
            logger.error(f"Audio processing error: {e}")
            return ""
    
    async def _record_and_transcribe(self, duration: int) -> str:
        """Record audio from microphone and transcribe."""
        if not self.recognizer or not self.microphone:
            return ""
        
        try:
            logger.info(f"🎤 Listening for {duration} seconds...")
            
            with self.microphone as source:
                # Record audio
                audio = self.recognizer.listen(source, timeout=duration, phrase_time_limit=duration)
            
            # Try different recognition engines
            try:
                # Try Google Speech Recognition (requires internet)
                text = self.recognizer.recognize_google(audio)
                logger.info(f"🎤 Google STT: {text}")
                return text
            except:
                try:
                    # Try offline recognition if available
                    text = self.recognizer.recognize_sphinx(audio)
                    logger.info(f"🎤 Sphinx STT: {text}")
                    return text
                except:
                    logger.warning("Could not recognize speech")
                    return ""
                    
        except Exception as e:
            logger.error(f"Recording error: {e}")
            return ""
    
    async def text_to_speech(self, text: str, async_mode: bool = True) -> bool:
        """Convert text to speech."""
        if not self.tts_engine:
            return False
        
        try:
            logger.info(f"🔊 Speaking: {text[:50]}...")
            
            if async_mode:
                # Run TTS in background
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, self._speak_sync, text)
            else:
                self._speak_sync(text)
            
            return True
            
        except Exception as e:
            logger.error(f"Text-to-speech error: {e}")
            return False
    
    def _speak_sync(self, text: str):
        """Synchronous speech synthesis."""
        self.tts_engine.say(text)
        self.tts_engine.runAndWait()
    
    async def start_continuous_listening(self, callback_func):
        """Start continuous listening mode."""
        if not self.recognizer or not self.microphone:
            logger.error("Continuous listening not available")
            return
        
        logger.info("🎤 Starting continuous listening...")
        
        def audio_callback(recognizer, audio):
            try:
                text = recognizer.recognize_google(audio)
                if text:
                    asyncio.create_task(callback_func(text))
            except:
                pass  # Ignore recognition errors in continuous mode
        
        # Start background listening
        stop_listening = self.recognizer.listen_in_background(
            self.microphone, 
            audio_callback,
            phrase_time_limit=5
        )
        
        return stop_listening
    
    def get_voice_status(self) -> dict:
        """Get status of voice components."""
        return {
            "stt_available": self.whisper_model is not None or self.recognizer is not None,
            "tts_available": self.tts_engine is not None,
            "whisper_model": self.config.voice.whisper_model if self.whisper_model else None,
            "engines": {
                "whisper": WHISPER_AVAILABLE,
                "speech_recognition": SR_AVAILABLE,
                "pyttsx3": PYTTSX3_AVAILABLE
            }
        }
    
    async def shutdown(self):
        """Shutdown voice manager."""
        logger.info("🛑 Shutting down voice manager...")
        
        if self.tts_engine:
            try:
                self.tts_engine.stop()
            except:
                pass
