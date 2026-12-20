"""
Memory management for Jarvis
Handles persistent facts and conversation history
"""
import json
import os
from pathlib import Path
from typing import Dict, List, Any

from config.settings import MEMORY_FILE


class Memory:
    """Manages Jarvis's persistent memory and conversation history"""
    
    def __init__(self, memory_file: Path = None):
        self.memory_file = memory_file or MEMORY_FILE
        self.data: Dict[str, Any] = self._load()
    
    def _load(self) -> Dict[str, Any]:
        """Load memory from JSON file or create new"""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"[MEMORY WARNING] Could not load memory: {e}. Starting fresh.")
        
        return {"facts": [], "history": []}
    
    def save(self) -> None:
        """Save memory to JSON file"""
        try:
            os.makedirs(os.path.dirname(self.memory_file), exist_ok=True)
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[MEMORY ERROR] Could not save memory: {e}")
    
    # ============================================
    # FACTS MANAGEMENT
    # ============================================
    
    def add_fact(self, fact: str) -> bool:
        """Add a fact to memory if it's not already known"""
        if not fact or not isinstance(fact, str):
            return False
        
        fact = fact.strip()
        normalized = fact.lower()
        
        facts = self.data.setdefault("facts", [])
        
        # Check if fact already exists
        if any(str(existing).strip().lower() == normalized for existing in facts):
            print(f"[MEMORY] Fact already known: {fact}")
            return False
        
        facts.append(fact)
        self.save()
        print(f"[MEMORY] Remembered: {fact}")
        return True
    
    def get_facts(self, limit: int = 20) -> List[str]:
        """Get recent facts from memory"""
        facts = self.data.get("facts", [])
        return facts[-limit:] if facts else []
    
    # ============================================
    # HISTORY MANAGEMENT
    # ============================================
    
    def add_turn(self, user_command: str, action: str) -> None:
        """Record a conversation turn"""
        if not user_command or not str(user_command).strip():
            return
        
        history = self.data.setdefault("history", [])
        
        # Avoid adding duplicate consecutive turns
        if history:
            last_turn = history[-1]
            if (last_turn.get("user", "").strip().lower() == str(user_command).strip().lower() and 
                last_turn.get("action") == action):
                return
        
        history.append({
            "user": user_command,
            "action": action
        })
        
        # Keep only recent history
        self.data["history"] = history[-20:]
        self.save()
    
    def get_history(self, limit: int = 6) -> List[Dict[str, str]]:
        """Get recent conversation history"""
        history = self.data.get("history", [])
        return history[-limit:] if history else []
    
    def get_context_block(self) -> str:
        """Build a context block for the LLM prompt"""
        lines = []
        
        facts = self.get_facts()
        if facts:
            lines.append("Known facts you should remember about the user:")
            for f in facts:
                lines.append(f"- {f}")
            lines.append("")
        
        history = self.get_history()
        if history:
            lines.append("Recent conversation (most recent last, use this for context like 'this folder'):")
            for turn in history:
                lines.append(f"- User said: \"{turn['user']}\" -> action taken: {turn['action']}")
        
        return "\n".join(lines)
