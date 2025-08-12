# AI Desktop Agent

A comprehensive AI-powered desktop automation agent that can operate various applications including WhatsApp, Gmail, Microsoft Office, and more using local AI models.

## Features

- **Multi-App Automation**: WhatsApp Desktop, Telegram, WeChat, Gmail, Microsoft Office
- **Voice Interface**: Speech-to-text and text-to-speech capabilities
- **Local AI**: Runs on Ollama/Hugging Face models for offline operation
- **Memory System**: Vector database for context and file management
- **Workflow Learning**: Record and replicate operations across apps
- **Cross-Platform**: Desktop support for Windows and macOS

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   UI Shell      │    │   AI Brain       │    │  Skill Modules  │
│ (Electron/Tauri)│◄──►│ (Local LLM +     │◄──►│ - WhatsApp      │
│ - Command bar   │    │  Orchestrator)   │    │ - Gmail         │
│ - Voice input   │    │ - Intent parsing │    │ - Office        │
│ - Activity log  │    │ - Task planning  │    │ - Browser       │
└─────────────────┘    │ - Tool selection │    │ - File ops      │
                       └──────────────────┘    └─────────────────┘
                                │
                       ┌──────────────────┐
                       │  Memory System   │
                       │ - Vector DB      │
                       │ - File index     │
                       │ - Workflow lib   │
                       └──────────────────┘
```

## Quick Start

1. Install dependencies: `pip install -r requirements.txt`
2. Set up Ollama: `ollama pull llama3`
3. Run the agent: `python main.py`

## Project Structure

- `core/` - Core AI brain and orchestration
- `skills/` - Application-specific automation modules
- `ui/` - Desktop interface (Electron/Tauri)
- `memory/` - Vector database and file management
- `voice/` - Speech-to-text and text-to-speech
- `config/` - Configuration and settings
- `tests/` - Unit and integration tests

## Safety & Security

- Rate limiting to prevent abuse
- Audit logging for all actions
- Confirmation prompts for sensitive operations
- Encrypted storage for API keys and tokens
