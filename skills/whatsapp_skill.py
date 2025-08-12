"""
WhatsApp Desktop Skill - Automates WhatsApp Desktop application.
"""

import time
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import pyautogui
import subprocess
import psutil

from .base_skill import BaseSkill

logger = logging.getLogger(__name__)

class WhatsAppSkill(BaseSkill):
    """Skill for automating WhatsApp Desktop."""
    
    def __init__(self, config):
        super().__init__(config)
        self.app_name = "WhatsApp"
        self.process_name = "WhatsApp.exe"  # Windows
        self.mac_process_name = "WhatsApp"  # macOS
        self.download_folder = config.downloads_dir / "whatsapp"
        self.download_folder.mkdir(exist_ok=True)
    
    def is_available(self) -> bool:
        """Check if WhatsApp Desktop is installed and can be automated."""
        try:
            # Check if WhatsApp process is running
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'] and (
                    'whatsapp' in proc.info['name'].lower() or
                    'WhatsApp' in proc.info['name']
                ):
                    return True
            
            # Try to find WhatsApp installation
            import platform
            system = platform.system()
            
            if system == "Windows":
                import winreg
                try:
                    # Check common installation paths
                    paths = [
                        Path(os.environ.get('LOCALAPPDATA', '')) / "WhatsApp" / "WhatsApp.exe",
                        Path(os.environ.get('PROGRAMFILES', '')) / "WhatsApp" / "WhatsApp.exe"
                    ]
                    return any(path.exists() for path in paths)
                except:
                    pass
            
            elif system == "Darwin":  # macOS
                app_path = Path("/Applications/WhatsApp.app")
                return app_path.exists()
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking WhatsApp availability: {e}")
            return False
    
    def get_description(self) -> str:
        """Get description of this skill."""
        return "Automates WhatsApp Desktop - read chats, download media, send messages, make calls"
    
    def get_available_actions(self) -> Dict[str, Dict[str, Any]]:
        """Get available WhatsApp actions."""
        return {
            "read_chats": {
                "description": "Read recent messages from active chat",
                "params": ["limit"],
                "required": []
            },
            "read_chat_list": {
                "description": "Get list of recent chats",
                "params": ["limit"],
                "required": []
            },
            "send_message": {
                "description": "Send a message to a contact or group",
                "params": ["contact", "message"],
                "required": ["contact", "message"]
            },
            "download_media": {
                "description": "Download media files from current chat",
                "params": ["file_types", "limit"],
                "required": []
            },
            "make_call": {
                "description": "Make a voice or video call",
                "params": ["contact", "call_type"],
                "required": ["contact"]
            },
            "search_chat": {
                "description": "Search for messages in current chat",
                "params": ["query", "limit"],
                "required": ["query"]
            },
            "open_chat": {
                "description": "Open a specific chat by contact name",
                "params": ["contact"],
                "required": ["contact"]
            }
        }
    
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> str:
        """Execute a WhatsApp action."""
        if not self._rate_limit_check():
            return "Rate limit exceeded, please wait"
        
        self.log_action(action_name, params)
        
        try:
            # Ensure WhatsApp is running and focused
            if not self._ensure_whatsapp_active():
                return "❌ Could not activate WhatsApp Desktop"
            
            # Execute specific action
            if action_name == "read_chats":
                return await self._read_chats(params.get('limit', 10))
            
            elif action_name == "read_chat_list":
                return await self._read_chat_list(params.get('limit', 20))
            
            elif action_name == "send_message":
                return await self._send_message(params['contact'], params['message'])
            
            elif action_name == "download_media":
                return await self._download_media(
                    params.get('file_types', ['image', 'document']),
                    params.get('limit', 5)
                )
            
            elif action_name == "make_call":
                return await self._make_call(params['contact'], params.get('call_type', 'voice'))
            
            elif action_name == "search_chat":
                return await self._search_chat(params['query'], params.get('limit', 10))
            
            elif action_name == "open_chat":
                return await self._open_chat(params['contact'])
            
            else:
                return f"Unknown action: {action_name}"
                
        except Exception as e:
            error_msg = f"WhatsApp action failed: {e}"
            logger.error(error_msg)
            return error_msg
    
    def _ensure_whatsapp_active(self) -> bool:
        """Ensure WhatsApp Desktop is running and focused."""
        try:
            import platform
            system = platform.system()
            
            # Check if WhatsApp is running
            whatsapp_running = False
            for proc in psutil.process_iter(['pid', 'name']):
                if proc.info['name'] and 'whatsapp' in proc.info['name'].lower():
                    whatsapp_running = True
                    break
            
            if not whatsapp_running:
                # Try to start WhatsApp
                if system == "Windows":
                    subprocess.Popen(["start", "whatsapp:"], shell=True)
                elif system == "Darwin":  # macOS
                    subprocess.Popen(["open", "-a", "WhatsApp"])
                
                time.sleep(3)  # Wait for app to start
            
            # Focus WhatsApp window
            if system == "Windows":
                import pygetwindow as gw
                windows = gw.getWindowsWithTitle("WhatsApp")
                if windows:
                    windows[0].activate()
                    return True
            elif system == "Darwin":
                # Use AppleScript to focus WhatsApp
                subprocess.run([
                    "osascript", "-e", 
                    'tell application "WhatsApp" to activate'
                ])
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to activate WhatsApp: {e}")
            return False
    
    async def _read_chats(self, limit: int) -> str:
        """Read recent messages from the active chat."""
        try:
            # Take screenshot for OCR
            screenshot = pyautogui.screenshot()
            
            # Use OCR to extract text from chat area
            # This is a simplified implementation - in practice you'd need more sophisticated
            # UI element detection and text extraction
            
            import pytesseract
            
            # Define chat area (this would need to be calibrated for different screen sizes)
            # For now, use a general area where messages typically appear
            chat_area = screenshot.crop((300, 100, 1000, 600))  # Approximate chat area
            
            # Extract text
            text = pytesseract.image_to_string(chat_area)
            
            # Parse messages (simplified)
            lines = text.split('\n')
            messages = []
            
            for line in lines:
                line = line.strip()
                if line and len(line) > 5:  # Filter out noise
                    # Try to identify message patterns
                    if any(char.isalpha() for char in line):
                        messages.append(line)
            
            # Limit results
            recent_messages = messages[-limit:] if len(messages) > limit else messages
            
            if recent_messages:
                return f"📱 Recent WhatsApp messages:\n" + "\n".join(f"- {msg}" for msg in recent_messages)
            else:
                return "📱 No messages found in current chat"
                
        except Exception as e:
            return f"❌ Failed to read chats: {e}"
    
    async def _read_chat_list(self, limit: int) -> str:
        """Get list of recent chats."""
        try:
            # This would involve clicking on the chat list area and extracting contact names
            # Simplified implementation
            return "📋 Chat list reading not fully implemented yet"
        except Exception as e:
            return f"❌ Failed to read chat list: {e}"
    
    async def _send_message(self, contact: str, message: str) -> str:
        """Send a message to a contact."""
        try:
            if not self._require_confirmation("send_message", {"contact": contact, "message": message}):
                return "❌ Action requires confirmation"
            
            # This would involve:
            # 1. Opening the chat with the contact
            # 2. Clicking in the message input area
            # 3. Typing the message
            # 4. Pressing send
            
            return f"📤 Message sending not fully implemented yet (would send to {contact}: {message})"
            
        except Exception as e:
            return f"❌ Failed to send message: {e}"
    
    async def _download_media(self, file_types: List[str], limit: int) -> str:
        """Download media files from current chat."""
        try:
            # This would involve:
            # 1. Scanning the chat for media elements
            # 2. Right-clicking and selecting download
            # 3. Saving to the designated folder
            
            return f"💾 Media download not fully implemented yet"
            
        except Exception as e:
            return f"❌ Failed to download media: {e}"
    
    async def _make_call(self, contact: str, call_type: str) -> str:
        """Make a voice or video call."""
        try:
            if not self._require_confirmation("make_call", {"contact": contact, "call_type": call_type}):
                return "❌ Action requires confirmation"
            
            # This would involve:
            # 1. Opening the chat with the contact
            # 2. Clicking the call button (voice or video)
            
            return f"📞 Call functionality not fully implemented yet (would call {contact})"
            
        except Exception as e:
            return f"❌ Failed to make call: {e}"
    
    async def _search_chat(self, query: str, limit: int) -> str:
        """Search for messages in current chat."""
        try:
            # This would involve using WhatsApp's search functionality
            return f"🔍 Chat search not fully implemented yet (query: {query})"
            
        except Exception as e:
            return f"❌ Failed to search chat: {e}"
    
    async def _open_chat(self, contact: str) -> str:
        """Open a specific chat by contact name."""
        try:
            # This would involve:
            # 1. Clicking the search box
            # 2. Typing the contact name
            # 3. Clicking on the contact
            
            return f"💬 Opening chat not fully implemented yet (contact: {contact})"
            
        except Exception as e:
            return f"❌ Failed to open chat: {e}"
