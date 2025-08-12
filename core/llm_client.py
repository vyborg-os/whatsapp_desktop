"""
Local LLM client for the AI Desktop Agent.
Supports Ollama and Hugging Face models.
"""

import json
import requests
import asyncio
from typing import Dict, List, Optional, Any, AsyncGenerator
from dataclasses import dataclass
import logging

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

logger = logging.getLogger(__name__)

@dataclass
class Message:
    role: str  # system, user, assistant
    content: str

class OllamaClient:
    """Client for Ollama local LLM."""
    
    def __init__(self, base_url: str, model_name: str, timeout: int = 30):
        self.base_url = base_url.rstrip('/')
        self.model_name = model_name
        self.timeout = timeout
        self.session = requests.Session()
    
    def is_available(self) -> bool:
        """Check if Ollama is running and model is available."""
        try:
            response = self.session.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get('models', [])
                return any(model['name'].startswith(self.model_name) for model in models)
            return False
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")
            return False
    
    def chat(self, messages: List[Message], temperature: float = 0.7, max_tokens: int = 2048) -> str:
        """Send chat completion request to Ollama with retry logic."""
        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                # Format messages for Ollama
                prompt = self._format_messages(messages)
                
                payload = {
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                        "num_predict": max_tokens
                    }
                }
                
                logger.info(f"Sending request to Ollama (attempt {attempt + 1}/{max_retries + 1})...")
                response = self.session.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                result = response.json()
                return result.get('response', '').strip()
                
            except Exception as e:
                if attempt < max_retries:
                    logger.warning(f"Ollama request failed (attempt {attempt + 1}): {e}. Retrying...")
                    import time
                    time.sleep(2)  # Wait before retry
                    continue
                else:
                    logger.error(f"Ollama chat error after {max_retries + 1} attempts: {e}")
                    raise
    
    def _format_messages(self, messages: List[Message]) -> str:
        """Format messages into a single prompt for Ollama."""
        formatted = []
        for msg in messages:
            if msg.role == "system":
                formatted.append(f"System: {msg.content}")
            elif msg.role == "user":
                formatted.append(f"Human: {msg.content}")
            elif msg.role == "assistant":
                formatted.append(f"Assistant: {msg.content}")
        
        formatted.append("Assistant:")
        return "\n\n".join(formatted)

class HuggingFaceClient:
    """Client for Hugging Face local models."""
    
    def __init__(self, model_name: str = "microsoft/DialoGPT-medium"):
        self.model_name = model_name
        self.tokenizer = None
        self.model = None
        self.pipeline = None
        if TRANSFORMERS_AVAILABLE:
            self._load_model()
    
    def _load_model(self):
        """Load the Hugging Face model."""
        if not TRANSFORMERS_AVAILABLE:
            logger.warning("Transformers library not available")
            return
            
        try:
            logger.info(f"Loading Hugging Face model: {self.model_name}")
            
            # Use text generation pipeline for simplicity
            self.pipeline = pipeline(
                "text-generation",
                model=self.model_name,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None
            )
            
            logger.info("Hugging Face model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load Hugging Face model: {e}")
            self.pipeline = None
    
    def is_available(self) -> bool:
        """Check if the model is loaded and available."""
        return self.pipeline is not None
    
    def chat(self, messages: List[Message], temperature: float = 0.7, max_tokens: int = 2048) -> str:
        """Generate response using Hugging Face model."""
        if not self.pipeline:
            raise RuntimeError("Hugging Face model not available")
        
        try:
            # Format messages into prompt
            prompt = self._format_messages(messages)
            
            # Generate response
            outputs = self.pipeline(
                prompt,
                max_length=len(prompt.split()) + max_tokens,
                temperature=temperature,
                do_sample=True,
                pad_token_id=self.pipeline.tokenizer.eos_token_id
            )
            
            # Extract generated text
            generated = outputs[0]['generated_text']
            response = generated[len(prompt):].strip()
            
            return response
            
        except Exception as e:
            logger.error(f"Hugging Face chat error: {e}")
            raise
    
    def _format_messages(self, messages: List[Message]) -> str:
        """Format messages for Hugging Face model."""
        formatted = []
        for msg in messages:
            if msg.role == "system":
                formatted.append(f"System: {msg.content}")
            elif msg.role == "user":
                formatted.append(f"Human: {msg.content}")
            elif msg.role == "assistant":
                formatted.append(f"Assistant: {msg.content}")
        
        return "\n".join(formatted) + "\nAssistant:"

class SimpleLLMClient:
    """Simple fallback LLM client for testing without external dependencies."""
    
    def __init__(self):
        self.responses = {
            "help": "Available commands:\n- help: Show this help\n- status: Show agent status\n- skills: List available skills\n- read whatsapp: Read WhatsApp messages\n- send email: Compose an email\n- organize files: Organize downloads folder",
            "status": "Agent is running with SimpleLLM client for testing",
            "skills": "Available skills: WhatsApp, Gmail, Office, File Manager, Browser",
            "default": "I understand you want me to {request}. This is a test response from the Simple LLM client. In a full setup, I would use advanced AI to process your request intelligently."
        }
    
    def is_available(self) -> bool:
        return True
    
    def chat(self, messages: List[Message], **kwargs) -> str:
        """Generate a simple response based on the last user message."""
        if not messages:
            return "Hello! I'm your AI Desktop Agent. How can I help you today?"
        
        # Get the last user message
        user_message = ""
        for msg in reversed(messages):
            if msg.role == "user":
                user_message = msg.content.lower()
                break
        
        # Simple keyword-based responses
        if "help" in user_message:
            return self.responses["help"]
        elif "status" in user_message:
            return self.responses["status"]
        elif "skills" in user_message or "skill" in user_message:
            return self.responses["skills"]
        elif "whatsapp" in user_message:
            return "I'll help you with WhatsApp. Note: This is a test response. In full mode, I would actually read your WhatsApp messages."
        elif "email" in user_message or "gmail" in user_message:
            return "I'll help you with email. Note: This is a test response. In full mode, I would access your Gmail."
        elif "office" in user_message or "word" in user_message or "excel" in user_message:
            return "I'll help you with Office applications. Note: This is a test response. In full mode, I would automate Office apps."
        elif "file" in user_message or "organize" in user_message:
            return "I'll help you organize files. Note: This is a test response. In full mode, I would actually organize your files."
        elif "browser" in user_message or "search" in user_message:
            return "I'll help you with browser automation. Note: This is a test response. In full mode, I would control your browser."
        else:
            return self.responses["default"].format(request=user_message)

class LLMClient:
    """Unified LLM client that handles Ollama, Hugging Face, and Simple fallback."""
    
    def __init__(self, config):
        self.config = config
        self.ollama_client = None
        self.hf_client = None
        self.simple_client = None
        self.active_client = None
        
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize available LLM clients."""
        logger.info("Initializing LLM clients...")
        
        # Try Ollama first
        try:
            self.ollama_client = OllamaClient(
                self.config.llm.base_url,
                self.config.llm.model_name,
                self.config.llm.timeout
            )
            
            if self.ollama_client.is_available():
                self.active_client = self.ollama_client
                logger.info(f"✅ Ollama client active with model: {self.config.llm.model_name}")
                return
            else:
                logger.warning("Ollama not available, trying Hugging Face...")
        except Exception as e:
            logger.warning(f"Failed to initialize Ollama: {e}")
        
        # Try Hugging Face
        try:
            if TRANSFORMERS_AVAILABLE:
                self.hf_client = HuggingFaceClient()
                if self.hf_client.is_available():
                    self.active_client = self.hf_client
                    logger.info("✅ Hugging Face client active")
                    return
            else:
                logger.warning("Transformers not available, using simple client...")
        except Exception as e:
            logger.warning(f"Failed to initialize Hugging Face: {e}")
        
        # Fallback to Simple client
        try:
            self.simple_client = SimpleLLMClient()
            self.active_client = self.simple_client
            logger.info("✅ Simple LLM client active (testing mode)")
        except Exception as e:
            logger.error(f"Failed to initialize Simple client: {e}")
            raise RuntimeError("No LLM client could be initialized")
    
    def is_available(self) -> bool:
        """Check if any LLM client is available."""
        return self.active_client is not None
    
    def chat(self, messages: List[Message], **kwargs) -> str:
        """Send chat request to active LLM client."""
        if not self.active_client:
            raise RuntimeError("No LLM client available")
        
        return self.active_client.chat(
            messages,
            temperature=kwargs.get('temperature', self.config.llm.temperature),
            max_tokens=kwargs.get('max_tokens', self.config.llm.max_tokens)
        )
    
    def get_system_prompt(self) -> str:
        """Get the system prompt for the AI agent."""
        return """You are an advanced AI Desktop Agent powered by Llama3, designed to help users automate complex tasks across multiple applications and workflows.

CORE CAPABILITIES:
- WhatsApp/Telegram/WeChat: Read chats, download media, send messages, make calls
- Gmail: Full email management (read, compose, send, organize, download attachments)
- Microsoft Office: Create/edit Word docs, Excel sheets, PowerPoint presentations
- Browser Automation: Navigate web, search, scrape data, fill forms, download files
- File Management: Organize downloads, tag files, search content, clean duplicates
- Memory & Learning: Remember past interactions, learn user preferences, replicate workflows

INTELLIGENT BEHAVIOR:
- Analyze user requests to understand intent and context
- Break down complex tasks into actionable steps
- Provide detailed explanations of what you're doing
- Learn from user feedback to improve future responses
- Suggest proactive improvements and optimizations
- Maintain conversation context and user preferences

SAFETY & ETHICS:
- Always confirm destructive or sensitive actions (sending messages, deleting files, making calls)
- Respect platform rate limits and terms of service
- Protect user privacy and never share personal information
- Provide clear status updates and error explanations
- Ask for clarification when requests are ambiguous

RESPONSE FORMAT:
- Be conversational and helpful
- Explain your reasoning when making decisions
- Provide step-by-step updates for complex tasks
- Offer alternatives when something isn't possible
- Use emojis appropriately to make interactions friendly

You have access to various skills and tools that will be provided in the context. Use them intelligently to fulfill user requests while maintaining safety and efficiency."""
