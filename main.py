"""
Jarvis Main Entry Point
Initializes and runs the Jarvis AI Assistant
"""
import sys
import threading
from pathlib import Path

# Add project root to path so we can import modules
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import (
    DEFAULT_MODE, VOICE_OPTIONS, DEFAULT_TTS_VOICE,
    JARVIS_VERSION, JARVIS_BUILD
)
from memory.storage import Memory
from agent.core import JarvisAgent
from ui.desktop import JarvisUI
from voice.audio import (
    set_voice, wait_for_wake_word, get_voice_command, speak
)


class JarvisApp:
    """Main Jarvis Application"""
    
    def __init__(self):
        self.memory = Memory()
        self.agent = JarvisAgent(self.memory)
        self.ui = None
        self.running = True
    
    def process_command(self, command: str, mode: str):
        """
        Process a user command
        
        Args:
            command: The user's command
            mode: Input mode ('t' for text, 'v' for voice, 'w' for wake-word)
        """
        if mode == "w" or mode == "v":
            if not command:
                # Voice mode - listen for command
                try:
                    command = get_voice_command()
                    if not command:
                        self.ui.set_status("No speech detected", "orange")
                        return
                except Exception as e:
                    print(f"[ERROR] Voice input failed: {e}")
                    self.ui.set_status(f"Error: {e}", "red")
                    return
                
                self.ui.add_message("You (voice)", command, "user")
            
            # Check for exit commands
            cleaned = command.lower().strip(" .,!?")
            if "exit" in cleaned.split() or "quit" in cleaned.split():
                self.ui.add_message("JARVIS", "Goodbye!", "jarvis")
                speak("Goodbye!")
                self.ui.on_close()
                return
            
            if "sleep" in cleaned or "stop listening" in cleaned:
                self.ui.add_message("JARVIS", "Going to sleep. Say 'Hey Jarvis' to wake me.", "jarvis")
                speak("Going to sleep.")
                # Return without processing - waiting for wake word
                return
        
        if not command:
            return
        
        self.ui.set_status("Processing...", "orange")
        
        try:
            # Process the command through the agent
            response = self.agent.process_command(command, mode)

            # Speak first so the user hears Jarvis before the popup text appears
            speak(response)

            # Display response after the spoken audio
            self.ui.add_message("JARVIS", response, "jarvis")

            self.ui.set_status("Ready", "green")
        
        except Exception as e:
            print(f"[ERROR] Command processing failed: {e}")
            error_msg = f"Sorry, something went wrong: {e}"
            self.ui.add_message("JARVIS", error_msg, "jarvis")
            speak(error_msg)
            self.ui.set_status("Error", "red")
    
    def start_ui(self):
        """Start the desktop UI"""
        self.ui = JarvisUI(self.process_command)
        
        # Show initial welcome message
        self.ui.add_message("JARVIS", "Hello! I'm JARVIS, your personal AI computer agent. Type or speak your commands.", "jarvis")
        
        self.ui.run()
    
    def run_cli_mode(self, mode: str = "t"):
        """Run in CLI mode (for testing or headless operation)"""
        print("=== JARVIS v2 ===")
        print(f"Mode: {mode}")
        
        if mode in ("v", "w"):
            print("\nChoose a voice:")
            for key, (label, _) in VOICE_OPTIONS.items():
                print(f"  {key}. {label}")
            choice = input("Voice number [1]: ").strip()
            
            if choice in VOICE_OPTIONS:
                voice_name = VOICE_OPTIONS[choice][1]
            else:
                voice_name = DEFAULT_TTS_VOICE
            
            set_voice(voice_name)
            print(f"Using voice: {voice_name}")
        
        print()
        
        if mode == "w":
            self._cli_wake_word_mode()
        elif mode == "v":
            self._cli_voice_mode()
        else:
            self._cli_text_mode()
    
    def _cli_wake_word_mode(self):
        """CLI wake-word mode with enhanced error handling"""
        wake_word_fail_count = 0
        max_wake_word_fails = 3
        
        while True:
            try:
                if not wait_for_wake_word():
                    wake_word_fail_count += 1
                    if wake_word_fail_count >= max_wake_word_fails:
                        print(f"[ERROR] Wake word detection failed {max_wake_word_fails} times. Exiting.")
                        break
                    print(f"[INFO] Retrying wake word detection (attempt {wake_word_fail_count + 1})...\n")
                    continue
                
                wake_word_fail_count = 0  # Reset on successful detection
                speak("Yes, what can I do for you?")
                
                # Active session with reconnect capability
                session_fail_count = 0
                max_session_fails = 5
                
                while True:
                    try:
                        user_input = get_voice_command()
                    except Exception as e:
                        session_fail_count += 1
                        print(f"[ERROR] Voice input failed: {e}")
                        if session_fail_count >= max_session_fails:
                            print(f"[INFO] Too many errors. Going back to wake word mode.\n")
                            break
                        continue
                    
                    session_fail_count = 0  # Reset on successful capture
                    
                    if not user_input:
                        print("[INFO] No speech detected. Please speak more clearly.\n")
                        continue
                    
                    print(f"You (voice): {user_input}")
                    
                    # Check for exit/sleep commands
                    cleaned = user_input.lower().strip(" .,!?")
                    if "exit" in cleaned.split() or "quit" in cleaned.split():
                        print("Jarvis: Goodbye!")
                        speak("Goodbye!")
                        return
                    if "sleep" in cleaned or "stop listening" in cleaned:
                        speak("Sleeping now. Say Hey Jarvis to wake me.")
                        print("[INFO] Sleeping. Say 'Hey Jarvis' to wake me.\n")
                        break
                    
                    # Process command with error handling
                    try:
                        response = self.agent.process_command(user_input, "w")
                        speak(response)
                        print(f"Jarvis: {response}")
                    except Exception as e:
                        error_msg = f"I encountered an error: {str(e)[:50]}"
                        print(f"[ERROR] {e}")
                        speak(error_msg)

                    print()

            except KeyboardInterrupt:
                print("\nJarvis: Goodbye! (interrupted by user)")
                break
            except Exception as e:
                wake_word_fail_count += 1
                print(f"[ERROR] Wake word listener error (attempt {wake_word_fail_count}): {e}")
                if wake_word_fail_count >= max_wake_word_fails:
                    print(f"[ERROR] Too many failures. Exiting.")
                    break
    
    def _cli_voice_mode(self):
        """CLI voice mode (manual activation)"""
        while True:
            try:
                user_input = get_voice_command()
                if not user_input:
                    print("[INFO] Didn't catch anything, listening again...\n")
                    continue
                print(f"You (voice): {user_input}")
            except Exception as e:
                print(f"[ERROR] Voice input failed: {e}")
                continue
            
            # Check for exit
            cleaned = user_input.lower().strip(" .,!?")
            if "exit" in cleaned.split() or "quit" in cleaned.split():
                print("Jarvis: Goodbye!")
                speak("Goodbye!")
                break
            
            # Process command
            try:
                response = self.agent.process_command(user_input, "v")
                speak(response)
                print(f"Jarvis: {response}")
            except Exception as e:
                print(f"[ERROR] {e}")
            
            print()
    
    def _cli_text_mode(self):
        """CLI text mode"""
        while True:
            user_input = input("You: ").strip()
            
            # Check for exit
            cleaned = user_input.lower().strip(" .,!?")
            if "exit" in cleaned.split() or "quit" in cleaned.split():
                print("Jarvis: Goodbye!")
                break
            
            if not user_input:
                continue
            
            # Process command
            try:
                response = self.agent.process_command(user_input, "t")
                speak(response)
                print(f"Jarvis: {response}")
            except Exception as e:
                print(f"[ERROR] {e}")
            
            print()


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="JARVIS - Personal AI Computer Agent")
    parser.add_argument(
        "--mode",
        choices=["ui", "text", "voice", "wake-word"],
        default="ui",
        help="Operation mode (default: ui for desktop GUI)"
    )
    parser.add_argument(
        "--cli",
        action="store_true",
        help="Force CLI mode even if UI is available"
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"JARVIS v{JARVIS_VERSION} (build {JARVIS_BUILD})"
    )
    
    args = parser.parse_args()
    
    # Print startup banner
    print("\n" + "="*50)
    print(f"JARVIS v{JARVIS_VERSION} - Personal AI Computer Agent")
    print(f"Build: {JARVIS_BUILD}")
    print("="*50 + "\n")
    
    # Create application
    app = JarvisApp()
    
    # Determine which mode to run
    if args.cli:
        # CLI mode
        mode_map = {
            "text": "t",
            "voice": "v",
            "wake-word": "w"
        }
        mode = mode_map.get(args.mode, "t")
        try:
            app.run_cli_mode(mode)
        except KeyboardInterrupt:
            print("\nJarvis: Goodbye! (stopped with Ctrl+C)")
    else:
        # Try to use UI
        try:
            app.start_ui()
        except ImportError as e:
            print(f"[ERROR] CustomTkinter is not installed. Running in CLI mode.")
            print(f"[INFO] Install CustomTkinter with: pip install customtkinter")
            mode_map = {
                "text": "t",
                "voice": "v",
                "wake-word": "w"
            }
            mode = mode_map.get(args.mode, "t")
            try:
                app.run_cli_mode(mode)
            except KeyboardInterrupt:
                print("\nJarvis: Goodbye! (stopped with Ctrl+C)")
        except KeyboardInterrupt:
            print("\nJarvis: Goodbye! (stopped with Ctrl+C)")
        except Exception as e:
            print(f"[FATAL ERROR] {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    main()
