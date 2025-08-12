#!/usr/bin/env python3
"""
AI Desktop Agent - Main Entry Point
A comprehensive AI-powered desktop automation agent.
"""

import asyncio
import logging
from pathlib import Path
import sys
import os

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.agent import DesktopAgent
from core.config import Config
from ui.interface import AgentInterface
from core.logger import setup_logging

def main():
    """Main entry point for the AI Desktop Agent."""
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("🤖 Starting AI Desktop Agent...")
    
    try:
        # Load configuration
        config = Config()
        
        # Initialize the core agent
        agent = DesktopAgent(config)
        
        # Initialize the UI interface
        interface = AgentInterface(agent, config)
        
        # Start the agent
        logger.info("✅ Agent initialized successfully")
        logger.info("🎤 Voice commands ready")
        logger.info("💬 Type 'help' for available commands")
        
        # Run the interface
        interface.run()
        
    except KeyboardInterrupt:
        logger.info("👋 Shutting down agent...")
    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        raise

if __name__ == "__main__":
    main()
