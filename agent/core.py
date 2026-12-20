"""
Agent module for Jarvis
Handles decision making, action execution, and task orchestration
"""
from typing import Dict, Any, Tuple
import os

from config.settings import (
    DESTRUCTIVE_ACTIONS, CREATION_ACTIONS, COMMON_LOCATIONS
)
from core.llm import ask_brain
from memory.storage import Memory
from tools.system import (
    create_folder, create_file, create_webpage, open_app, open_website,
    delete_path, rename_path, describe_action, resolve_existing_path
)
from voice.audio import speak


class JarvisAgent:
    """Main agent class that orchestrates Jarvis's decision making and action execution"""
    
    def __init__(self, memory: Memory):
        self.memory = memory
    
    def execute_action(self, decision: Dict[str, Any]) -> str:
        """
        Execute the action specified in the decision
        
        Args:
            decision: Action decision from the LLM
        
        Returns:
            Response string to speak/display to user
        """
        action = decision.get("action")
        params = decision.get("params", {})
        spoken = ""
        
        if action == "create_folder":
            success, msg = create_folder(params.get("path", "new_folder"))
            spoken = msg if success else msg
        
        elif action == "create_file":
            success, msg = create_file(
                params.get("path", "new_file.txt"),
                params.get("content", "")
            )
            spoken = msg if success else msg
        
        elif action == "create_webpage":
            success, msg = create_webpage(
                params.get("path", "new_website"),
                params.get("title", "My Website"),
                params.get("body_html", "<h1>Welcome</h1>")
            )
            spoken = msg if success else msg
        
        elif action == "open_app":
            success, msg = open_app(params.get("app", ""))
            spoken = msg if success else msg
        
        elif action == "open_website":
            success, msg = open_website(params.get("url", ""))
            spoken = msg if success else msg
        
        elif action == "delete_path":
            success, msg = delete_path(params.get("path", ""))
            spoken = msg if success else msg
        
        elif action == "rename_path":
            success, msg = rename_path(
                params.get("old_path", ""),
                params.get("new_path", "")
            )
            spoken = msg if success else msg
        
        elif action == "remember_fact":
            fact = params.get("fact", "").strip()
            if not fact:
                spoken = "I didn't get a clear fact to remember."
            else:
                if self.memory.add_fact(fact):
                    spoken = f"Got it, I'll remember that {fact}."
                else:
                    spoken = f"I already know that: {fact}."
        
        elif action == "answer_question":
            answer = params.get("answer", "(no answer)")
            print(f"[JARVIS] {answer}")
            spoken = answer
        
        else:
            spoken = f"Sorry, I don't know how to do: {action}"
            print(f"[ERROR] Unknown action: {action}")
        
        return spoken
    
    def ask_location(self, decision: Dict[str, Any], input_mode: str) -> Dict[str, Any]:
        """
        For creation actions, ask where to save the item
        
        Args:
            decision: The action decision
            input_mode: 'v' for voice, 'w' for wake-word, 't' for text
        
        Returns:
            Updated decision
        """
        if decision.get("action") not in CREATION_ACTIONS:
            return decision
        
        params = decision.get("params", {})
        name = params.get("path", "new_item")
        
        prompt_text = (
            f"Where should I save '{name}'? Say 'here' for this project folder, "
            f"or say Desktop, Documents, or Downloads."
        )
        print(f"[LOCATION] {prompt_text}")
        
        if input_mode in ("v", "w"):
            speak(prompt_text)
            try:
                from voice.audio import get_voice_command
                response = get_voice_command()
            except Exception:
                response = ""
        else:
            response = input(f"{prompt_text} [here]: ").strip()
        
        print(f"[LOCATION] Heard: '{response}'")
        
        cleaned = (response or "").lower().strip(" .,!?")
        
        # If user wants to save in default location
        if cleaned in ("", "here", "yahan", "yahin", "is folder", "isi folder", 
                      "project folder", "default", "same", "ok", "okay"):
            return decision
        
        # Check for common locations
        for key, folder_path in COMMON_LOCATIONS.items():
            if key in cleaned:
                params["path"] = os.path.join(folder_path, name)
                decision["params"] = params
                print(f"[LOCATION] Will save to: {params['path']}")
                return decision
        
        # Check if response looks like a sentence rather than a location
        word_count = len(cleaned.split())
        looks_like_sentence = word_count > 4 or any(
            w in cleaned for w in ("said", "stop", "thank", "sorry", "please", "sir")
        )
        
        if looks_like_sentence:
            print(f"[LOCATION] '{response}' doesn't look like a clear location - defaulting to project folder.")
            speak("I didn't catch a clear location, so I'll save it in the project folder.")
            return decision
        
        # Treat response as custom path
        params["path"] = os.path.join(response.strip(), name)
        decision["params"] = params
        print(f"[LOCATION] Will save to: {params['path']}")
        return decision
    
    def confirm_destructive(self, decision: Dict[str, Any], input_mode: str) -> bool:
        """
        For risky actions (delete/rename), ask for explicit confirmation
        
        Args:
            decision: The action decision
            input_mode: 'v' for voice, 'w' for wake-word, 't' for text
        
        Returns:
            True if confirmed, False if cancelled
        """
        if decision.get("action") not in DESTRUCTIVE_ACTIONS:
            return True
        
        action = decision.get("action")
        params = decision.get("params", {})
        
        # Check if target path exists
        if action == "delete_path":
            raw_path = params.get("path", "").strip().strip("'\"")
            resolved, _ = resolve_existing_path(raw_path)
            if not os.path.exists(resolved):
                msg = f"I couldn't find '{raw_path}' - nothing to delete."
                print(f"[INFO] {msg}")
                speak(msg)
                return False
        elif action == "rename_path":
            raw_path = params.get("old_path", "").strip().strip("'\"")
            resolved, _ = resolve_existing_path(raw_path)
            if not os.path.exists(resolved):
                msg = f"I couldn't find '{raw_path}' - nothing to rename."
                print(f"[INFO] {msg}")
                speak(msg)
                return False
        
        desc = describe_action(action, params)
        prompt_text = (
            f"Are you sure you want to {desc}? This cannot be undone. "
            f"Say yes to confirm, or no to cancel."
        )
        print(f"[CONFIRM] {prompt_text}")
        
        if input_mode in ("v", "w"):
            speak(prompt_text)
            try:
                from voice.audio import get_voice_command
                response = get_voice_command()
            except Exception:
                response = ""
        else:
            response = input(f"{prompt_text} (yes/no): ").strip()
        
        print(f"[CONFIRM] Heard: '{response}'")
        
        cleaned = (response or "").lower().strip(" .,!?")
        confirmed = cleaned in (
            "yes", "yes sir", "confirm", "haan", "ha", "yeah", "yep", "sure", "ok", "okay", "yes please"
        )
        
        if not confirmed:
            print("[CANCELLED] Action cancelled - nothing was changed.")
        
        return confirmed
    
    def process_command(self, user_command: str, input_mode: str) -> str:
        """
        Process a user command end-to-end
        
        Args:
            user_command: The user's natural language command
            input_mode: 'v' for voice, 'w' for wake-word, 't' for text
        
        Returns:
            Response to speak/display to user
        """
        try:
            # Check if this is a location response (don't send to LLM)
            location_response = (
                user_command.lower().strip() in 
                ("here", "here please", "haan", "yes", "desktop", "documents", "downloads", 
                 "yahan", "yahin", "is folder", "isi folder", "project folder", "default")
            )
            
            if location_response:
                # This is just a location response, don't send to LLM
                print(f"[LOCATION] Skipping LLM - location response detected: '{user_command}'")
                return ""
            
            # Get decision from LLM
            decision = ask_brain(user_command, self.memory)
            
            # Ask location for creation actions
            decision = self.ask_location(decision, input_mode)
            
            # Ask for confirmation on destructive actions
            if self.confirm_destructive(decision, input_mode):
                spoken = self.execute_action(decision)
            else:
                spoken = "Okay, cancelled."
            
            # Remember this turn
            self.memory.add_turn(user_command, decision.get("action"))
            
            return spoken
        
        except Exception as e:
            print(f"[ERROR] {e}")
            return f"Sorry, something went wrong: {e}"
