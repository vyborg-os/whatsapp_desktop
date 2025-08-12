"""
Skill Manager - Manages and coordinates application-specific automation skills.
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import importlib
import inspect

from .base_skill import BaseSkill
from .whatsapp_skill import WhatsAppSkill
from .gmail_skill import GmailSkill
from .office_skill import OfficeSkill
from .file_skill import FileSkill
from .browser_skill import BrowserSkill

logger = logging.getLogger(__name__)

class SkillManager:
    """Manages all automation skills for the AI Desktop Agent."""
    
    def __init__(self, config):
        self.config = config
        self.skills: Dict[str, BaseSkill] = {}
        self.skill_registry: Dict[str, Dict[str, Any]] = {}
        
        self._load_skills()
    
    def _load_skills(self):
        """Load all available skills."""
        logger.info("🔧 Loading automation skills...")
        
        # Core skills to load
        skill_classes = [
            ("whatsapp", WhatsAppSkill),
            ("gmail", GmailSkill),
            ("office", OfficeSkill),
            ("file_manager", FileSkill),
            ("browser", BrowserSkill)
        ]
        
        for skill_name, skill_class in skill_classes:
            try:
                skill_instance = skill_class(self.config)
                if skill_instance.is_available():
                    self.skills[skill_name] = skill_instance
                    self.skill_registry[skill_name] = {
                        "name": skill_name,
                        "description": skill_instance.get_description(),
                        "actions": skill_instance.get_available_actions(),
                        "enabled": True
                    }
                    logger.info(f"✅ Loaded skill: {skill_name}")
                else:
                    logger.warning(f"⚠️ Skill {skill_name} not available")
            except Exception as e:
                logger.error(f"❌ Failed to load skill {skill_name}: {e}")
    
    def get_skill(self, skill_name: str) -> Optional[BaseSkill]:
        """Get a skill by name."""
        return self.skills.get(skill_name)
    
    def get_available_skills(self) -> str:
        """Get formatted string of available skills and their actions."""
        if not self.skills:
            return "No skills available"
        
        skills_info = []
        for name, skill in self.skills.items():
            actions = skill.get_available_actions()
            actions_str = ", ".join(actions.keys()) if actions else "No actions"
            skills_info.append(f"- {name}: {actions_str}")
        
        return "Available skills:\n" + "\n".join(skills_info)
    
    def get_skill_commands(self) -> List[str]:
        """Get list of all available skill commands."""
        commands = []
        for name, skill in self.skills.items():
            actions = skill.get_available_actions()
            for action_name, action_info in actions.items():
                description = action_info.get('description', 'No description')
                commands.append(f"{name}.{action_name} - {description}")
        return commands
    
    async def execute_skill_action(self, skill_name: str, action_name: str, params: Dict[str, Any] = None) -> str:
        """Execute an action on a specific skill."""
        skill = self.get_skill(skill_name)
        if not skill:
            return f"Skill '{skill_name}' not found"
        
        try:
            result = await skill.execute_action(action_name, params or {})
            return result
        except Exception as e:
            logger.error(f"Error executing {skill_name}.{action_name}: {e}")
            return f"Error: {e}"
    
    def get_skill_status(self) -> Dict[str, Any]:
        """Get status of all skills."""
        status = {}
        for name, skill in self.skills.items():
            status[name] = {
                "available": skill.is_available(),
                "description": skill.get_description(),
                "actions_count": len(skill.get_available_actions())
            }
        return status
    
    def reload_skill(self, skill_name: str) -> bool:
        """Reload a specific skill."""
        try:
            if skill_name in self.skills:
                # Remove old skill
                del self.skills[skill_name]
                del self.skill_registry[skill_name]
            
            # Reload skill (this is simplified - in practice you'd need more complex reloading)
            self._load_skills()
            return skill_name in self.skills
            
        except Exception as e:
            logger.error(f"Failed to reload skill {skill_name}: {e}")
            return False
    
    def add_custom_skill(self, skill_name: str, skill_instance: BaseSkill) -> bool:
        """Add a custom skill at runtime."""
        try:
            if skill_instance.is_available():
                self.skills[skill_name] = skill_instance
                self.skill_registry[skill_name] = {
                    "name": skill_name,
                    "description": skill_instance.get_description(),
                    "actions": skill_instance.get_available_actions(),
                    "enabled": True,
                    "custom": True
                }
                logger.info(f"✅ Added custom skill: {skill_name}")
                return True
            else:
                logger.warning(f"Custom skill {skill_name} not available")
                return False
        except Exception as e:
            logger.error(f"Failed to add custom skill {skill_name}: {e}")
            return False
