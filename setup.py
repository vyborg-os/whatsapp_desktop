#!/usr/bin/env python3
"""
Setup script for AI Desktop Agent.
"""

import subprocess
import sys
import os
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")

def install_requirements():
    """Install required packages."""
    print("📦 Installing requirements...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Requirements installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install requirements: {e}")
        return False
    return True

def setup_ollama():
    """Check and setup Ollama."""
    print("🤖 Checking Ollama installation...")
    try:
        # Check if ollama command exists
        subprocess.run(["ollama", "--version"], capture_output=True, check=True)
        print("✅ Ollama is installed")
        
        # Try to pull a model
        print("📥 Pulling Llama3 model (this may take a while)...")
        result = subprocess.run(["ollama", "pull", "llama3"], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Llama3 model ready")
        else:
            print("⚠️ Could not pull Llama3 model - you can do this manually later")
            
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("⚠️ Ollama not found. Please install from https://ollama.ai/")
        print("   After installation, run: ollama pull llama3")

def create_directories():
    """Create necessary directories."""
    print("📁 Creating directories...")
    directories = [
        "data", "logs", "downloads", "downloads/whatsapp", 
        "downloads/gmail", "downloads/office", "downloads/browser",
        "data/memory", "config"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
    
    print("✅ Directories created")

def create_config_files():
    """Create initial configuration files."""
    print("⚙️ Creating configuration files...")
    
    # Create .env file
    env_content = """# AI Desktop Agent Configuration
# Add your API keys here (optional)

# Gmail API (optional - for Gmail integration)
# GMAIL_API_KEY=your_gmail_api_key_here

# Other API keys as needed
# OPENAI_API_KEY=your_openai_key_here
"""
    
    with open(".env", "w") as f:
        f.write(env_content)
    
    print("✅ Configuration files created")

def main():
    """Main setup function."""
    print("🚀 Setting up AI Desktop Agent...")
    print("=" * 50)
    
    # Check Python version
    check_python_version()
    
    # Create directories
    create_directories()
    
    # Create config files
    create_config_files()
    
    # Install requirements
    if not install_requirements():
        print("❌ Setup failed during requirements installation")
        return
    
    # Setup Ollama
    setup_ollama()
    
    print("\n" + "=" * 50)
    print("🎉 Setup complete!")
    print("\nNext steps:")
    print("1. Start Ollama: ollama serve")
    print("2. Run the agent: python main.py")
    print("3. For Gmail integration, set up Gmail API credentials")
    print("4. For WhatsApp automation, ensure WhatsApp Desktop is installed")
    print("\nEnjoy your AI Desktop Agent! 🤖")

if __name__ == "__main__":
    main()
