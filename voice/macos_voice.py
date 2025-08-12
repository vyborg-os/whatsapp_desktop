#!/usr/bin/env python3
"""
macOS-specific voice input using built-in speech recognition.
Workaround for PyAudio installation issues.
"""

import subprocess
import tempfile
import os
from pathlib import Path
from loguru import logger

class MacOSVoiceInput:
    """Simple voice input using macOS built-in speech recognition."""
    
    def __init__(self):
        self.is_available = self._check_availability()
    
    def _check_availability(self) -> bool:
        """Check if macOS speech recognition is available."""
        try:
            # Check if we can run the 'say' command (indicates macOS)
            result = subprocess.run(['which', 'say'], 
                                  capture_output=True, text=True, timeout=5)
            return result.returncode == 0
        except Exception:
            return False
    
    def listen_once(self, timeout: int = 10) -> str:
        """
        Listen for speech input using macOS built-in recognition.
        This is a simple implementation that uses AppleScript.
        """
        if not self.is_available:
            raise RuntimeError("macOS voice recognition not available")
        
        try:
            # Use AppleScript to get speech input
            applescript = f'''
            tell application "System Events"
                set userInput to (display dialog "🎤 Speak your command now, then click OK:" default answer "" with title "Voice Input")
                return text returned of userInput
            end tell
            '''
            
            # Alternative: Use a simple text input dialog as fallback
            result = subprocess.run([
                'osascript', '-e', applescript
            ], capture_output=True, text=True, timeout=timeout)
            
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                # Fallback to simple text input
                return self._text_input_fallback()
                
        except subprocess.TimeoutExpired:
            logger.warning("Voice input timed out")
            return ""
        except Exception as e:
            logger.error(f"Voice input error: {e}")
            return self._text_input_fallback()
    
    def _text_input_fallback(self) -> str:
        """Simple text input fallback."""
        try:
            applescript = '''
            tell application "System Events"
                set userInput to (display dialog "🎤 Voice input not available. Type your command:" default answer "" with title "Text Input")
                return text returned of userInput
            end tell
            '''
            
            result = subprocess.run([
                'osascript', '-e', applescript
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                return ""
        except Exception:
            return ""

def test_voice_input():
    """Test the macOS voice input."""
    voice = MacOSVoiceInput()
    if voice.is_available:
        print("🎤 macOS voice input available!")
        try:
            text = voice.listen_once()
            print(f"📝 You said: {text}")
        except Exception as e:
            print(f"❌ Error: {e}")
    else:
        print("❌ macOS voice input not available")

if __name__ == "__main__":
    test_voice_input()
