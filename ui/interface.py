"""
Basic UI Interface for the AI Desktop Agent.
"""

import asyncio
import logging
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class AgentInterface:
    """Basic GUI interface for the AI Desktop Agent."""
    
    def __init__(self, agent, config):
        self.agent = agent
        self.config = config
        self.root = None
        self.command_entry = None
        self.output_text = None
        self.status_label = None
        self.voice_button = None
        self.is_listening = False
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the main UI window."""
        self.root = tk.Tk()
        self.root.title("AI Desktop Agent")
        self.root.geometry("800x600")
        self.root.configure(bg="#2b2b2b")
        
        # Configure style
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.TFrame", background="#2b2b2b")
        style.configure("Dark.TLabel", background="#2b2b2b", foreground="white")
        style.configure("Dark.TButton", background="#404040", foreground="white")
        
        self._create_widgets()
        self._setup_layout()
        self._bind_events()
    
    def _create_widgets(self):
        """Create UI widgets."""
        # Main frame
        self.main_frame = ttk.Frame(self.root, style="Dark.TFrame")
        
        # Title
        self.title_label = ttk.Label(
            self.main_frame, 
            text="🤖 AI Desktop Agent", 
            font=("Arial", 16, "bold"),
            style="Dark.TLabel"
        )
        
        # Status frame
        self.status_frame = ttk.Frame(self.main_frame, style="Dark.TFrame")
        self.status_label = ttk.Label(
            self.status_frame, 
            text="🟢 Ready", 
            style="Dark.TLabel"
        )
        
        # Output area
        self.output_frame = ttk.Frame(self.main_frame, style="Dark.TFrame")
        self.output_text = scrolledtext.ScrolledText(
            self.output_frame,
            height=20,
            width=80,
            bg="#1e1e1e",
            fg="white",
            insertbackground="white",
            font=("Consolas", 10)
        )
        
        # Input frame
        self.input_frame = ttk.Frame(self.main_frame, style="Dark.TFrame")
        
        # Command entry
        self.command_entry = tk.Entry(
            self.input_frame,
            font=("Arial", 12),
            bg="#404040",
            fg="white",
            insertbackground="white"
        )
        
        # Buttons
        self.send_button = ttk.Button(
            self.input_frame,
            text="Send",
            command=self._send_command,
            style="Dark.TButton"
        )
        
        self.voice_button = ttk.Button(
            self.input_frame,
            text="🎤 Voice",
            command=self._toggle_voice,
            style="Dark.TButton"
        )
        
        self.clear_button = ttk.Button(
            self.input_frame,
            text="Clear",
            command=self._clear_output,
            style="Dark.TButton"
        )
        
        # Menu
        self._create_menu()
    
    def _create_menu(self):
        """Create menu bar."""
        menubar = tk.Menu(self.root, bg="#2b2b2b", fg="white")
        self.root.config(menu=menubar)
        
        # Agent menu
        agent_menu = tk.Menu(menubar, tearoff=0, bg="#2b2b2b", fg="white")
        menubar.add_cascade(label="Agent", menu=agent_menu)
        agent_menu.add_command(label="Status", command=self._show_status)
        agent_menu.add_command(label="Skills", command=self._show_skills)
        agent_menu.add_separator()
        agent_menu.add_command(label="Exit", command=self.root.quit)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0, bg="#2b2b2b", fg="white")
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Commands", command=self._show_commands)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _setup_layout(self):
        """Setup widget layout."""
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Title
        self.title_label.pack(pady=(0, 10))
        
        # Status
        self.status_frame.pack(fill=tk.X, pady=(0, 10))
        self.status_label.pack(side=tk.LEFT)
        
        # Output
        self.output_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        self.output_text.pack(fill=tk.BOTH, expand=True)
        
        # Input
        self.input_frame.pack(fill=tk.X)
        self.command_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.send_button.pack(side=tk.RIGHT, padx=(5, 0))
        self.voice_button.pack(side=tk.RIGHT, padx=(5, 0))
        self.clear_button.pack(side=tk.RIGHT, padx=(5, 0))
    
    def _bind_events(self):
        """Bind keyboard events."""
        self.command_entry.bind("<Return>", lambda e: self._send_command())
        self.command_entry.bind("<Up>", self._history_up)
        self.command_entry.bind("<Down>", self._history_down)
        
        # Focus on command entry
        self.command_entry.focus_set()
    
    def _send_command(self):
        """Send command to agent."""
        command = self.command_entry.get().strip()
        if not command:
            return
        
        # Clear input
        self.command_entry.delete(0, tk.END)
        
        # Display command
        self._append_output(f"👤 {command}\n", "user")
        
        # Update status
        self._update_status("🔄 Processing...")
        
        # Process command in background
        threading.Thread(target=self._process_command_async, args=(command,), daemon=True).start()
    
    def _process_command_async(self, command: str):
        """Process command asynchronously."""
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Process command
            response = loop.run_until_complete(self.agent.process_command(command))
            
            # Update UI in main thread
            self.root.after(0, self._handle_response, response)
            
        except Exception as e:
            error_msg = f"❌ Error: {e}"
            self.root.after(0, self._handle_response, error_msg)
        finally:
            self.root.after(0, self._update_status, "🟢 Ready")
    
    def _handle_response(self, response: str):
        """Handle agent response in main thread."""
        self._append_output(f"🤖 {response}\n\n", "agent")
    
    def _toggle_voice(self):
        """Toggle voice input."""
        if not self.agent.voice_manager or not self.agent.voice_manager.is_available():
            messagebox.showwarning("Voice Not Available", "Voice functionality is not available")
            return
        
        if not self.is_listening:
            self._start_voice_input()
        else:
            self._stop_voice_input()
    
    def _start_voice_input(self):
        """Start voice input."""
        self.is_listening = True
        self.voice_button.config(text="🔴 Stop")
        self._update_status("🎤 Listening...")
        
        # Start voice input in background
        threading.Thread(target=self._voice_input_async, daemon=True).start()
    
    def _stop_voice_input(self):
        """Stop voice input."""
        self.is_listening = False
        self.voice_button.config(text="🎤 Voice")
        self._update_status("🟢 Ready")
    
    def _voice_input_async(self):
        """Handle voice input asynchronously."""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            # Record and transcribe
            text = loop.run_until_complete(self.agent.voice_manager.speech_to_text(duration=5))
            
            if text:
                # Process voice command
                self.root.after(0, self._append_output, f"🎤 {text}\n", "voice")
                response = loop.run_until_complete(self.agent.process_command(text, source="voice"))
                self.root.after(0, self._handle_response, response)
            
        except Exception as e:
            error_msg = f"❌ Voice error: {e}"
            self.root.after(0, self._handle_response, error_msg)
        finally:
            self.root.after(0, self._stop_voice_input)
    
    def _append_output(self, text: str, source: str = "system"):
        """Append text to output area."""
        self.output_text.insert(tk.END, text)
        
        # Color coding
        if source == "user":
            # User messages in blue
            start_line = self.output_text.index(tk.END + "-2l linestart")
            end_line = self.output_text.index(tk.END + "-1l lineend")
            self.output_text.tag_add("user", start_line, end_line)
            self.output_text.tag_config("user", foreground="#87CEEB")
        elif source == "agent":
            # Agent messages in green
            start_line = self.output_text.index(tk.END + "-2l linestart")
            end_line = self.output_text.index(tk.END + "-1l lineend")
            self.output_text.tag_add("agent", start_line, end_line)
            self.output_text.tag_config("agent", foreground="#90EE90")
        elif source == "voice":
            # Voice messages in yellow
            start_line = self.output_text.index(tk.END + "-2l linestart")
            end_line = self.output_text.index(tk.END + "-1l lineend")
            self.output_text.tag_add("voice", start_line, end_line)
            self.output_text.tag_config("voice", foreground="#FFD700")
        
        # Auto-scroll
        self.output_text.see(tk.END)
    
    def _clear_output(self):
        """Clear output area."""
        self.output_text.delete(1.0, tk.END)
    
    def _update_status(self, status: str):
        """Update status label."""
        self.status_label.config(text=status)
    
    def _history_up(self, event):
        """Handle up arrow for command history."""
        # TODO: Implement command history
        pass
    
    def _history_down(self, event):
        """Handle down arrow for command history."""
        # TODO: Implement command history
        pass
    
    def _show_status(self):
        """Show agent status dialog."""
        status = self.agent.get_status()
        status_text = f"""Agent Status:
        
Running: {status['is_running']}
LLM Available: {status['llm_available']}
Skills Loaded: {status['skills_loaded']}
Memory Items: {status['memory_items']}
Voice Enabled: {status['voice_enabled']}
Conversation Length: {status['conversation_length']}"""
        
        messagebox.showinfo("Agent Status", status_text)
    
    def _show_skills(self):
        """Show available skills dialog."""
        if self.agent.skill_manager:
            skills_info = self.agent.skill_manager.get_available_skills()
            messagebox.showinfo("Available Skills", skills_info)
        else:
            messagebox.showinfo("Skills", "No skills loaded")
    
    def _show_commands(self):
        """Show available commands dialog."""
        commands = self.agent.get_available_commands()
        commands_text = "\n".join(commands)
        messagebox.showinfo("Available Commands", commands_text)
    
    def _show_about(self):
        """Show about dialog."""
        about_text = """AI Desktop Agent v1.0

A comprehensive AI-powered desktop automation agent.

Features:
• WhatsApp, Gmail, Office automation
• Voice interface (STT/TTS)
• Local LLM integration
• Memory and learning system

Built with Python, Tkinter, and local AI models."""
        
        messagebox.showinfo("About", about_text)
    
    def run(self):
        """Run the interface."""
        # Display welcome message
        welcome_msg = f"""🤖 AI Desktop Agent Started
Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Type 'help' for available commands or use the voice button to speak.
Ready to assist with your desktop automation tasks!

"""
        self._append_output(welcome_msg, "system")
        
        # Start the GUI
        logger.info("🖥️ Starting GUI interface...")
        self.root.mainloop()
