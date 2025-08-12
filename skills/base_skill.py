"""
Base Skill class - Abstract base for all automation skills.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)

class BaseSkill(ABC):
    """Abstract base class for all automation skills."""
    
    def __init__(self, config):
        self.config = config
        self.name = self.__class__.__name__.replace('Skill', '').lower()
        self.logger = logging.getLogger(f"skill.{self.name}")
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if this skill is available and can be used."""
        pass
    
    @abstractmethod
    def get_description(self) -> str:
        """Get a description of what this skill does."""
        pass
    
    @abstractmethod
    def get_available_actions(self) -> Dict[str, Dict[str, Any]]:
        """Get dictionary of available actions and their metadata."""
        pass
    
    @abstractmethod
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> str:
        """Execute a specific action with given parameters."""
        pass
    
    def log_action(self, action: str, params: Dict[str, Any] = None, result: str = None):
        """Log an action for audit purposes."""
        log_entry = {
            "skill": self.name,
            "action": action,
            "params": params,
            "result": result,
            "timestamp": self._get_timestamp()
        }
        
        if self.config.security.audit_log:
            self.logger.info(f"Action: {action}, Params: {params}, Result: {result}")
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def _validate_params(self, params: Dict[str, Any], required_params: List[str]) -> bool:
        """Validate that required parameters are present."""
        for param in required_params:
            if param not in params:
                raise ValueError(f"Missing required parameter: {param}")
        return True
    
    def _rate_limit_check(self) -> bool:
        """Check rate limiting if enabled."""
        if self.config.security.rate_limit_seconds > 0:
            # Simple rate limiting implementation
            import time
            current_time = time.time()
            
            if not hasattr(self, '_last_action_time'):
                self._last_action_time = 0
            
            if current_time - self._last_action_time < self.config.security.rate_limit_seconds:
                return False
            
            self._last_action_time = current_time
        
        return True
    
    def _require_confirmation(self, action: str, params: Dict[str, Any]) -> bool:
        """Check if action requires user confirmation."""
        if not self.config.security.require_confirmation:
            return True
        
        # Define actions that require confirmation
        sensitive_actions = [
            'send_message', 'send_email', 'delete_file', 'make_call',
            'install_software', 'modify_system', 'share_file'
        ]
        
        return action not in sensitive_actions
