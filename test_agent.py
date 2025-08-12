#!/usr/bin/env python3
"""
Test script for AI Desktop Agent functionality.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.agent import DesktopAgent
from core.config import Config

async def test_agent():
    """Test the AI Desktop Agent functionality."""
    print("🧪 Testing AI Desktop Agent...")
    
    # Initialize agent
    config = Config()
    agent = DesktopAgent(config)
    
    # Test commands
    test_commands = [
        "help",
        "status", 
        "skills",
        "read whatsapp messages",
        "organize my downloads folder",
        "create a word document with hello world",
        "search google for AI automation"
    ]
    
    print("\n" + "="*50)
    print("🤖 AI Desktop Agent Test Results")
    print("="*50)
    
    for i, command in enumerate(test_commands, 1):
        print(f"\n{i}. Testing: '{command}'")
        print("-" * 40)
        
        try:
            response = await agent.process_command(command)
            print(f"✅ Response: {response}")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n" + "="*50)
    print("🎉 Test completed!")
    print("="*50)
    
    # Show agent status
    status = agent.get_status()
    print(f"\n📊 Agent Status:")
    for key, value in status.items():
        print(f"  {key}: {value}")

if __name__ == "__main__":
    asyncio.run(test_agent())
