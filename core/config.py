"""
Configuration management for the AI Desktop Agent.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class LLMConfig:
    """Configuration for local LLM."""
    provider: str = "ollama"  # ollama, huggingface
    model_name: str = "llama3:latest"
    base_url: str = "http://localhost:11434"
    temperature: float = 0.7
    max_tokens: int = 2048
    timeout: int = 300  # Extra time for heavy model loads

@dataclass
class VoiceConfig:
    """Configuration for voice processing."""
    stt_model: str = "whisper"  # whisper, vosk
    tts_engine: str = "pyttsx3"  # pyttsx3, coqui
    whisper_model: str = "base"  # tiny, base, small, medium, large
    voice_activation_key: str = "space"
    auto_listen: bool = False

@dataclass
class MemoryConfig:
    """Configuration for memory system."""
    vector_db: str = "chroma"  # chroma, faiss
    embedding_model: str = "all-MiniLM-L6-v2"
    max_memory_items: int = 10000
    similarity_threshold: float = 0.7

@dataclass
class SecurityConfig:
    """Security and safety configuration."""
    require_confirmation: bool = True
    rate_limit_seconds: int = 1
    audit_log: bool = True
    safe_mode: bool = True
    allowed_file_extensions: list = None

    def __post_init__(self):
        if self.allowed_file_extensions is None:
            self.allowed_file_extensions = [
                '.txt', '.pdf', '.doc', '.docx', '.xls', '.xlsx', 
                '.ppt', '.pptx', '.jpg', '.jpeg', '.png', '.gif',
                '.mp4', '.mp3', '.wav', '.zip', '.csv'
            ]

class Config:
    """Main configuration class for the AI Desktop Agent."""
    
    def __init__(self, config_path: Optional[str] = None):
        self.project_root = Path(__file__).parent.parent
        self.config_path = Path(config_path) if config_path else self.project_root / "config" / "settings.json"
        
        # Create config directory if it doesn't exist
        self.config_path.parent.mkdir(exist_ok=True)
        
        # Initialize configurations
        self.llm = LLMConfig()
        self.voice = VoiceConfig()
        self.memory = MemoryConfig()
        self.security = SecurityConfig()
        
        # Paths
        self.data_dir = self.project_root / "data"
        self.logs_dir = self.project_root / "logs"
        self.downloads_dir = self.project_root / "downloads"
        self.memory_dir = self.data_dir / "memory"
        
        # Create necessary directories
        for directory in [self.data_dir, self.logs_dir, self.downloads_dir, self.memory_dir]:
            directory.mkdir(exist_ok=True)
        
        # Load existing config if available
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    data = json.load(f)
                
                # Update configurations
                if 'llm' in data:
                    self.llm = LLMConfig(**data['llm'])
                if 'voice' in data:
                    self.voice = VoiceConfig(**data['voice'])
                if 'memory' in data:
                    self.memory = MemoryConfig(**data['memory'])
                if 'security' in data:
                    self.security = SecurityConfig(**data['security'])
                    
            except Exception as e:
                print(f"Warning: Could not load config file: {e}")
    
    def save_config(self) -> None:
        """Save current configuration to file."""
        config_data = {
            'llm': asdict(self.llm),
            'voice': asdict(self.voice),
            'memory': asdict(self.memory),
            'security': asdict(self.security)
        }
        
        with open(self.config_path, 'w') as f:
            json.dump(config_data, f, indent=2)
    
    def get_api_key(self, service: str) -> Optional[str]:
        """Get API key for a service from environment variables."""
        env_var = f"{service.upper()}_API_KEY"
        return os.getenv(env_var)
    
    @property
    def ollama_url(self) -> str:
        """Get Ollama API URL."""
        return f"{self.llm.base_url}/api/generate"
    
    @property
    def is_ollama_available(self) -> bool:
        """Check if Ollama is available."""
        try:
            import requests
            response = requests.get(f"{self.llm.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
