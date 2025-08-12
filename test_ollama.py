#!/usr/bin/env python3
"""
Simple test to verify Ollama connection works.
"""

import sys
from pathlib import Path
import asyncio

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config import Config
from core.llm_client import LLMClient, Message

async def test_ollama():
    """Test Ollama connection directly."""
    print("🧪 Testing Ollama connection...")
    
    # Initialize config and LLM client
    config = Config()
    llm_client = LLMClient(config)
    
    print(f"✅ LLM client initialized: {llm_client.is_available()}")
    print(f"🤖 Active client: {type(llm_client.active_client).__name__}")
    
    # Test simple conversation
    messages = [
        Message("system", "You are a helpful AI assistant."),
        Message("user", "Hello! Can you tell me what you are?")
    ]
    
    print("\n🔄 Sending test message to Ollama...")
    try:
        response = llm_client.chat(messages)
        print(f"✅ Ollama Response: {response}")
        return True
    except Exception as e:
        print(f"❌ Ollama Error: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_ollama())
    if success:
        print("\n🎉 Ollama is working perfectly!")
    else:
        print("\n❌ Ollama test failed")
