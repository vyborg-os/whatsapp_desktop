"""
Skills module for AI Desktop Agent.
"""

from .base_skill import BaseSkill
from .skill_manager import SkillManager
from .whatsapp_skill import WhatsAppSkill
from .gmail_skill import GmailSkill
from .office_skill import OfficeSkill
from .file_skill import FileSkill
from .browser_skill import BrowserSkill

__all__ = [
    'BaseSkill', 'SkillManager', 
    'WhatsAppSkill', 'GmailSkill', 'OfficeSkill', 
    'FileSkill', 'BrowserSkill'
]
