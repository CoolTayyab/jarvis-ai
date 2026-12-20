"""
Desktop UI for Jarvis
Native Windows GUI using CustomTkinter
"""
import tkinter as tk
from tkinter import scrolledtext
import threading
from typing import Optional, Callable
import queue

import customtkinter as ctk
from config.settings import (
    UI_THEME, UI_WIDTH, UI_HEIGHT, UI_CORNER_RADIUS, UI_PADDING,
    VOICE_OPTIONS, DEFAULT_TTS_VOICE
)
from voice.audio import set_voice, get_active_voice


class JarvisUI:
    """Main Jarvis Desktop UI using CustomTkinter"""
    
    def __init__(self, process_callback: Callable[[str, str], None]):
        """
        Initialize the Jarvis UI
        
        Args:
            process_callback: Callback function to process user commands
                            Should accept (command: str, mode: str)
        """
        self.process_callback = process_callback
        self.message_queue = queue.Queue()
        
        # Set appearance
        ctk.set_appearance_mode(UI_THEME)
        ctk.set_default_color_theme("blue")
        
        # Create main window
        self.root = ctk.CTk()
        self.root.title("JARVIS - Personal AI Computer Agent")
        self.root.geometry(f"{UI_WIDTH}x{UI_HEIGHT}")
        self.root.configure(corner_radius=UI_CORNER_RADIUS)
        
        # Configure window close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        self.is_listening = False
        self.stop_event = threading.Event()
        self.current_mode = "t"  # Default to text mode
        
        self._setup_ui()
        self._start_message_processor()
    
    def _setup_ui(self):
        """Set up the UI components"""
        # Main container with padding
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill="both", expand=True, padx=UI_PADDING, pady=UI_PADDING)
        
        # ============================================
        # HEADER
        # ============================================
        header_frame = ctk.CTkFrame(main_frame)
        header_frame.pack(fill="x", pady=(0, UI_PADDING))
        
        title_label = ctk.CTkLabel(
            header_frame,
            text="J A R V I S",
            font=("Arial", 32, "bold")
        )
        title_label.pack(side="left")
        
        subtitle_label = ctk.CTkLabel(
            header_frame,
            text="Personal AI Computer Agent",
            font=("Arial", 12),
            text_color="gray"
        )
        subtitle_label.pack(side="left", padx=(10, 0), pady=(10, 0))
        
        # ============================================
        # CONVERSATION AREA
        # ============================================
        self.conversation_text = scrolledtext.ScrolledText(
            main_frame,
            height=20,
            width=70,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg="#1a1a1a",
            fg="#e0e0e0",
            insertbackground="#0096ff"
        )
        self.conversation_text.pack(fill="both", expand=True, pady=(0, UI_PADDING))
        self.conversation_text.config(state=tk.DISABLED)
        
        # ============================================
        # INPUT AREA
        # ============================================
        input_frame = ctk.CTkFrame(main_frame)
        input_frame.pack(fill="x", pady=(0, UI_PADDING))
        
        self.input_text = ctk.CTkEntry(
            input_frame,
            placeholder_text="Type your command here...",
            height=40,
            border_width=2
        )
        self.input_text.pack(side="left", fill="both", expand=True, padx=(0, UI_PADDING))
        self.input_text.bind("<Return>", self._on_send_text)
        
        send_button = ctk.CTkButton(
            input_frame,
            text="Send",
            width=80,
            height=40,
            command=self._on_send_text
        )
        send_button.pack(side="left")
        
        # ============================================
        # CONTROL PANEL
        # ============================================
        control_frame = ctk.CTkFrame(main_frame)
        control_frame.pack(fill="x")
        
        # Voice/Text mode selector
        mode_frame = ctk.CTkFrame(control_frame)
        mode_frame.pack(side="left", padx=(0, UI_PADDING))
        
        mode_label = ctk.CTkLabel(mode_frame, text="Mode:")
        mode_label.pack(side="left", padx=(0, 5))
        
        self.mode_var = tk.StringVar(value="t")
        mode_menu = ctk.CTkOptionMenu(
            mode_frame,
            values=["Text (t)", "Voice (v)", "Wake-word (w)"],
            command=self._on_mode_changed,
            variable=self.mode_var
        )
        mode_menu.pack(side="left")
        
        # Voice selector (only shown if voice modes are available)
        voice_frame = ctk.CTkFrame(control_frame)
        voice_frame.pack(side="left", padx=(0, UI_PADDING))
        
        voice_label = ctk.CTkLabel(voice_frame, text="Voice:")
        voice_label.pack(side="left", padx=(0, 5))
        
        voice_options = [f"{label}" for _, (label, _) in VOICE_OPTIONS.items()]
        self.voice_var = tk.StringVar(value=voice_options[0])
        voice_menu = ctk.CTkOptionMenu(
            voice_frame,
            values=voice_options,
            command=self._on_voice_changed
        )
        voice_menu.pack(side="left")
        
        # Listen button
        self.listen_button = ctk.CTkButton(
            control_frame,
            text="🎤 Listen",
            width=100,
            command=self._on_listen_button
        )
        self.listen_button.pack(side="left", padx=(0, UI_PADDING))
        
        # Status indicator
        self.status_label = ctk.CTkLabel(
            control_frame,
            text="Ready",
            text_color="green",
            font=("Arial", 10, "bold")
        )
        self.status_label.pack(side="left")
        
        # Initial message
        self.add_message("JARVIS", "Hello! I'm ready to help. Type or speak your commands.", "jarvis")
    
    # ============================================
    # EVENT HANDLERS
    # ============================================
    
    def _on_send_text(self, event=None):
        """Handle text input submission"""
        command = self.input_text.get().strip()
        if not command:
            return
        
        self.input_text.delete(0, "end")
        self.add_message("You", command, "user")
        
        # Process in background thread
        def process():
            self.process_callback(command, "t")
        
        thread = threading.Thread(target=process, daemon=True)
        thread.start()
    
    def _on_mode_changed(self, value):
        """Handle mode selection change"""
        mode_map = {"Text (t)": "t", "Voice (v)": "v", "Wake-word (w)": "w"}
        self.current_mode = mode_map.get(value, "t")
        self.add_message("JARVIS", f"Mode changed to: {value}", "jarvis")
    
    def _on_voice_changed(self, value):
        """Handle voice selection change"""
        # Find the voice model name from the label
        for key, (label, model_name) in VOICE_OPTIONS.items():
            if label == value:
                set_voice(model_name)
                self.add_message("JARVIS", f"Voice changed to: {label}", "jarvis")
                break
    
    def _on_listen_button(self):
        """Handle listen button click"""
        if self.is_listening:
            self.stop_event.set()
            self.is_listening = False
            self.listen_button.configure(text="🎤 Listen", fg_color="default")
            self.set_status("Stopped", "orange")
            return

        self.is_listening = True
        self.stop_event = threading.Event()
        self.listen_button.configure(text="⏹️  Stop", fg_color="red")
        self.set_status("Listening...", "orange")

        def listen():
            try:
                from voice.audio import get_voice_command
                command = get_voice_command(stop_event=self.stop_event)
                if command and not self.stop_event.is_set():
                    self.message_queue.put(("user_command", command))
            finally:
                if self.is_listening:
                    self.is_listening = False
                self.root.after(0, lambda: self.listen_button.configure(text="🎤 Listen", fg_color="default"))
                self.root.after(0, lambda: self.set_status("Ready", "green"))

        thread = threading.Thread(target=listen, daemon=True)
        thread.start()
    
    # ============================================
    # PUBLIC METHODS
    # ============================================
    
    def add_message(self, sender: str, message: str, message_type: str = "jarvis"):
        """
        Add a message to the conversation
        
        Args:
            sender: Who sent the message (e.g., "You", "JARVIS")
            message: The message content
            message_type: "user", "jarvis", or "system"
        """
        self.conversation_text.config(state=tk.NORMAL)
        
        # Add timestamp and sender
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Color code by type
        if message_type == "user":
            self.conversation_text.insert(tk.END, f"[{timestamp}] ", "time")
            self.conversation_text.insert(tk.END, f"{sender}: ", "user_label")
        elif message_type == "system":
            self.conversation_text.insert(tk.END, f"[{timestamp}] ", "time")
            self.conversation_text.insert(tk.END, f"[{sender}] ", "system_label")
        else:  # jarvis
            self.conversation_text.insert(tk.END, f"[{timestamp}] ", "time")
            self.conversation_text.insert(tk.END, f"{sender}: ", "jarvis_label")
        
        self.conversation_text.insert(tk.END, f"{message}\n", message_type)
        self.conversation_text.insert(tk.END, "\n")
        
        # Configure tags for coloring
        self.conversation_text.tag_config("time", foreground="#888888")
        self.conversation_text.tag_config("user_label", foreground="#00ff00")
        self.conversation_text.tag_config("jarvis_label", foreground="#00aaff")
        self.conversation_text.tag_config("system_label", foreground="#ffaa00")
        self.conversation_text.tag_config("user", foreground="#e0e0e0")
        self.conversation_text.tag_config("jarvis", foreground="#e0e0e0")
        self.conversation_text.tag_config("system", foreground="#ffaa00")
        
        # Auto-scroll to bottom
        self.conversation_text.see(tk.END)
        self.conversation_text.config(state=tk.DISABLED)
    
    def set_status(self, status: str, color: str = "green"):
        """Update the status indicator"""
        self.status_label.configure(text=status, text_color=color)
        self.root.update()
    
    def _start_message_processor(self):
        """Start processing messages from the queue"""
        def process_messages():
            while True:
                try:
                    msg_type, msg_data = self.message_queue.get(timeout=0.1)
                    if msg_type == "user_command":
                        self.add_message("You", msg_data, "user")
                        self.process_callback(msg_data, self.current_mode)
                except queue.Empty:
                    pass
                except Exception as e:
                    print(f"[ERROR] Message processor error: {e}")
        
        processor_thread = threading.Thread(target=process_messages, daemon=True)
        processor_thread.start()
    
    def on_close(self):
        """Handle window close"""
        self.root.quit()
        self.root.destroy()
    
    def run(self):
        """Start the UI event loop"""
        self.root.mainloop()
    
    def show_response(self, response: str):
        """Show a response from Jarvis"""
        self.add_message("JARVIS", response, "jarvis")
