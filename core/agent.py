"""
Core AI Desktop Agent - The main orchestration brain.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

from .config import Config
from .llm_client import LLMClient, Message
from skills.skill_manager import SkillManager
from memory.memory_manager import MemoryManager
from voice.voice_manager import VoiceManager

logger = logging.getLogger(__name__)

class DesktopAgent:
    """Main AI Desktop Agent that orchestrates all operations."""
    
    def __init__(self, config: Config):
        self.config = config
        self.llm_client = None
        self.skill_manager = None
        self.memory_manager = None
        self.voice_manager = None
        self.conversation_history: List[Message] = []
        self.is_running = False
        
        # Initialize components
        self._initialize_components()
    
    def _initialize_components(self):
        """Initialize all agent components."""
        logger.info("🧠 Initializing AI Desktop Agent components...")
        
        try:
            # Initialize LLM client
            self.llm_client = LLMClient(self.config)
            logger.info("✅ LLM client initialized")
            
            # Initialize skill manager
            self.skill_manager = SkillManager(self.config)
            logger.info("✅ Skill manager initialized")
            
            # Initialize memory manager
            self.memory_manager = MemoryManager(self.config)
            logger.info("✅ Memory manager initialized")
            
            # Initialize voice manager
            self.voice_manager = VoiceManager(self.config)
            logger.info("✅ Voice manager initialized")
            
            # Add system message
            system_prompt = self.llm_client.get_system_prompt()
            self.conversation_history.append(Message("system", system_prompt))
            
            logger.info("🚀 All components initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize components: {e}")
            raise
    
    async def process_command(self, command: str, source: str = "text") -> str:
        """Process a user command and return response."""
        logger.info(f"📝 Processing command from {source}: {command[:100]}...")
        
        try:
            # Add user message to history
            self.conversation_history.append(Message("user", command))
            
            # Get available skills context
            skills_context = self.skill_manager.get_available_skills()
            
            # Get relevant memories
            memories = await self.memory_manager.search_memories(command, limit=5)
            memory_context = "\n".join([f"Memory: {m['content']}" for m in memories])
            
            # Build enhanced prompt with context
            enhanced_messages = self.conversation_history.copy()
            if memory_context:
                context_msg = Message("system", f"Relevant context from memory:\n{memory_context}")
                enhanced_messages.insert(-1, context_msg)
            
            if skills_context:
                skills_msg = Message("system", f"Available skills:\n{skills_context}")
                enhanced_messages.insert(-1, skills_msg)
            
            # Get LLM response
            response = self.llm_client.chat(enhanced_messages)
            
            # Parse response for tool calls
            action_plan = self._parse_response(response)
            
            # Execute actions if any
            execution_results = []
            if action_plan.get('actions'):
                for action in action_plan['actions']:
                    result = await self._execute_action(action)
                    execution_results.append(result)
            
            # Format final response
            final_response = action_plan.get('response', response)
            if execution_results:
                final_response += f"\n\nExecution Results:\n" + "\n".join(execution_results)
            
            # Add assistant response to history
            self.conversation_history.append(Message("assistant", final_response))
            
            # Store interaction in memory
            await self.memory_manager.store_interaction(command, final_response)
            
            # Keep conversation history manageable
            if len(self.conversation_history) > 20:
                # Keep system message and last 15 messages
                self.conversation_history = [self.conversation_history[0]] + self.conversation_history[-15:]
            
            return final_response
            
        except Exception as e:
            error_msg = f"❌ Error processing command: {e}"
            logger.error(error_msg)
            return error_msg
    
    def _parse_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response for structured actions."""
        # Try to extract JSON action plan from response
        try:
            # Look for JSON blocks in response
            if "```json" in response:
                start = response.find("```json") + 7
                end = response.find("```", start)
                json_str = response[start:end].strip()
                return json.loads(json_str)
            
            # Simple keyword-based parsing for common actions
            actions = []
            lower_response = response.lower()
            
            if "read whatsapp" in lower_response or "check whatsapp" in lower_response:
                actions.append({"skill": "whatsapp", "action": "read_chats"})
            
            if "send email" in lower_response or "compose email" in lower_response:
                actions.append({"skill": "gmail", "action": "compose"})
            
            if "download" in lower_response and ("file" in lower_response or "media" in lower_response):
                actions.append({"skill": "file_manager", "action": "download"})
            
            return {
                "response": response,
                "actions": actions
            }
            
        except Exception as e:
            logger.warning(f"Could not parse structured response: {e}")
            return {"response": response, "actions": []}
    
    async def _execute_action(self, action: Dict[str, Any]) -> str:
        """Execute a specific action using the appropriate skill."""
        try:
            skill_name = action.get('skill')
            action_name = action.get('action')
            params = action.get('params', {})
            
            logger.info(f"🔧 Executing {skill_name}.{action_name}")
            
            # Get the skill and execute action
            skill = self.skill_manager.get_skill(skill_name)
            if not skill:
                return f"❌ Skill '{skill_name}' not available"
            
            result = await skill.execute_action(action_name, params)
            return f"✅ {skill_name}.{action_name}: {result}"
            
        except Exception as e:
            error_msg = f"❌ Action execution failed: {e}"
            logger.error(error_msg)
            return error_msg
    
    async def process_voice_command(self, audio_data: bytes) -> str:
        """Process voice command through STT and then normal processing."""
        try:
            # Convert speech to text
            command_text = await self.voice_manager.speech_to_text(audio_data)
            logger.info(f"🎤 Voice command: {command_text}")
            
            if not command_text.strip():
                return "❌ Could not understand voice command"
            
            # Process as normal text command
            response = await self.process_command(command_text, source="voice")
            
            # Convert response to speech if enabled
            if self.config.voice.tts_engine:
                await self.voice_manager.text_to_speech(response)
            
            return response
            
        except Exception as e:
            error_msg = f"❌ Voice processing error: {e}"
            logger.error(error_msg)
            return error_msg
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            "is_running": self.is_running,
            "llm_available": self.llm_client.is_available() if self.llm_client else False,
            "skills_loaded": len(self.skill_manager.skills) if self.skill_manager else 0,
            "memory_items": self.memory_manager.get_memory_count() if self.memory_manager else 0,
            "voice_enabled": self.voice_manager.is_available() if self.voice_manager else False,
            "conversation_length": len(self.conversation_history)
        }
    
    def get_available_commands(self) -> List[str]:
        """Get list of available commands."""
        commands = [
            "help - Show available commands",
            "status - Show agent status",
            "skills - List available skills",
            "memory search <query> - Search memory",
            "clear history - Clear conversation history"
        ]
        
        if self.skill_manager:
            skill_commands = self.skill_manager.get_skill_commands()
            commands.extend(skill_commands)
        
        return commands
    
    async def shutdown(self):
        """Gracefully shutdown the agent."""
        logger.info("🛑 Shutting down AI Desktop Agent...")
        self.is_running = False
        
        if self.voice_manager:
            await self.voice_manager.shutdown()
        
        if self.memory_manager:
            await self.memory_manager.shutdown()
        
        logger.info("👋 Agent shutdown complete")
