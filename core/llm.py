"""
Core LLM module for Jarvis
Handles communication with Ollama and decision making
"""
import json
import re
from typing import Dict, Any, Tuple
import requests

from config.settings import (
    OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT,
    SYSTEM_PROMPT, VALID_ACTIONS, REQUIRED_PARAMS
)
from memory.storage import Memory


def log_error(message: str) -> None:
    """Log an error"""
    from config.settings import ERROR_LOG_FILE
    try:
        with open(ERROR_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(message + "\n---\n")
    except Exception as e:
        print(f"[ERROR] Could not write to error log: {e}")


def clean_json_response(raw_text: str) -> str:
    """
    Clean and repair JSON response from LLM
    Handles common issues with HTML content and special characters
    
    Args:
        raw_text: Raw response text from LLM
    
    Returns:
        Cleaned JSON string
    """
    text = raw_text.strip()
    
    # Remove markdown code blocks
    if text.startswith("```"):
        text = text.strip("`").replace("json", "", 1).strip()
    
    # Try to extract JSON object if wrapped in extra text
    json_match = re.search(r'\{.*\}', text, re.DOTALL)
    if json_match:
        text = json_match.group(0)
    
    # Fix common JSON issues
    # 1. Replace smart quotes with regular quotes
    text = text.replace('"', '"').replace('"', '"').replace(''', "'").replace(''', "'")
    
    # 2. Escape unescaped quotes in string values (but not the wrapping quotes)
    # This is complex, so we'll use a different approach
    
    # Try multiple parsing strategies
    strategies = [
        lambda: json.loads(text),  # Try direct parse first
        lambda: json.loads(text.replace('\n', ' ')),  # Remove newlines
        lambda: json.loads(re.sub(r'(?<!\\)"', '\\"', text)),  # Escape quotes (risky)
    ]
    
    for strategy in strategies:
        try:
            return text
        except:
            continue
    
    return text


def validate_decision(decision: Any) -> Tuple[bool, str]:
    """
    Validate that the LLM's response is a proper decision
    
    Args:
        decision: The parsed decision from the LLM
    
    Returns:
        (is_valid, reason)
    """
    if not isinstance(decision, dict):
        return False, "Response was not a JSON object"
    
    action = decision.get("action")
    if action not in VALID_ACTIONS:
        return False, f"Unknown or missing action: {action}"
    
    params = decision.get("params")
    if not isinstance(params, dict):
        return False, "Missing or invalid params"
    
    for field in REQUIRED_PARAMS.get(action, []):
        if field not in params or params[field] in (None, ""):
            return False, f"Missing required field '{field}' for action '{action}'"
    
    return True, ""


def call_ollama(user_command: str, memory: Memory, retry_note: str = "") -> str:
    """
    Call Ollama to get a decision for the user's command
    
    Args:
        user_command: The user's natural language command
        memory: Memory object for context
        retry_note: Additional note for retry attempts
    
    Returns:
        Raw response from Ollama
    """
    context_block = memory.get_context_block()
    
    prompt = f"{SYSTEM_PROMPT}\n\n{context_block}\n\nUser command: {user_command}"
    if retry_note:
        prompt += f"\n\nPrevious error: {retry_note}. Please ensure your response is valid JSON with properly escaped content."
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }
    
    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=OLLAMA_TIMEOUT)
        response.raise_for_status()
        raw_text = response.json()["response"].strip()
        
        # Clean up the response
        if raw_text.startswith("```"):
            raw_text = raw_text.strip("`").replace("json", "", 1).strip()
        
        # Remove any leading/trailing whitespace and extra text
        raw_text = raw_text.strip()
        
        # If there are multiple lines, take the first complete JSON object
        lines = raw_text.split('\n')
        if len(lines) > 1:
            # Try to find the JSON object (starts with { and ends with })
            for line in lines:
                if line.strip().startswith('{') and line.strip().endswith('}'):
                    raw_text = line.strip()
                    break
        
        print(f"[LLM] Response: {raw_text[:100]}..." if len(raw_text) > 100 else f"[LLM] Response: {raw_text}")
        return raw_text
        
    except requests.exceptions.ConnectionError:
        raise RuntimeError("Cannot reach Ollama. Make sure it's running (ollama serve)")
    except requests.exceptions.Timeout:
        raise RuntimeError(f"Ollama timeout after {OLLAMA_TIMEOUT} seconds")
    except Exception as e:
        raise RuntimeError(f"Ollama communication error: {e}")


def ask_brain(user_command: str, memory: Memory, max_retries: int = 2) -> Dict[str, Any]:
    """
    Ask the LLM for a decision on what action to take
    Validates the response and retries if necessary with robust JSON parsing
    
    Args:
        user_command: The user's natural language command
        memory: Memory object for context
        max_retries: Number of retry attempts
    
    Returns:
        Decision dict with action and params
    """
    last_reason = ""
    
    for attempt in range(max_retries + 1):
        try:
            raw_text = call_ollama(user_command, memory, retry_note=last_reason)
        except RuntimeError as e:
            print(f"[ERROR] {e}")
            return {
                "action": "answer_question",
                "params": {"answer": f"Sorry, I cannot reach my brain: {e}"}
            }
        
        # Try multiple JSON parsing strategies
        decision = None
        parse_error = None
        
        # Strategy 1: Direct JSON parse
        try:
            decision = json.loads(raw_text)
        except json.JSONDecodeError as e:
            parse_error = str(e)
            
            # Strategy 2: Clean and retry
            try:
                cleaned = clean_json_response(raw_text)
                decision = json.loads(cleaned)
                print(f"[LLM] JSON cleaned and parsed successfully (attempt {attempt + 1})")
            except json.JSONDecodeError as e2:
                parse_error = str(e2)
                
                # Strategy 3: Try to extract and fix JSON object
                try:
                    # Find the first { and last } and try to parse that
                    start = raw_text.find('{')
                    end = raw_text.rfind('}')
                    if start != -1 and end != -1 and end > start:
                        extracted = raw_text[start:end+1]
                        decision = json.loads(extracted)
                        print(f"[LLM] JSON extracted and parsed (attempt {attempt + 1})")
                except json.JSONDecodeError as e3:
                    parse_error = str(e3)
        
        if decision is None:
            last_reason = f"invalid JSON: {parse_error}"
            log_error(f"Command: {user_command}\nAttempt {attempt}: JSON parse failed\nError: {parse_error}\nRaw output (first 500 chars): {raw_text[:500]}")
            continue
        
        is_valid, reason = validate_decision(decision)
        if is_valid:
            return decision
        
        last_reason = reason
        log_error(f"Command: {user_command}\nAttempt {attempt}: validation failed ({reason})\nRaw output (first 500 chars): {raw_text[:500]}")
    
    # All retries exhausted - fail safely
    error_msg = f"Sorry, I couldn't confidently understand that command. (Last error: {last_reason})"
    print(f"[ERROR] {error_msg}")
    return {
        "action": "answer_question",
        "params": {"answer": error_msg}
    }
