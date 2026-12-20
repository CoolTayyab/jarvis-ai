"""
Configuration management for Jarvis
Handles environment variables, model names, and system settings
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file if it exists
load_dotenv()

# ============================================
# VERSION INFO
# ============================================
JARVIS_VERSION = "2.0.1"
JARVIS_BUILD = "2026-09-01"

# ============================================
# PROJECT PATHS
# ============================================
PROJECT_ROOT = Path(__file__).parent.parent
VOICES_DIR = PROJECT_ROOT / "voices"
MEMORY_FILE = PROJECT_ROOT / "jarvis_memory.json"
LOGS_DIR = PROJECT_ROOT / "logs"
ERROR_LOG_FILE = LOGS_DIR / "jarvis_errors.log"
LOGS_DIR.mkdir(exist_ok=True)

# ============================================
# LLM CONFIGURATION
# ============================================
OLLAMA_URL = os.getenv("JARVIS_OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("JARVIS_OLLAMA_MODEL", "qwen2.5:1.5b-instruct")
OLLAMA_TIMEOUT = int(os.getenv("JARVIS_OLLAMA_TIMEOUT", "25"))

# ============================================
# VOICE CONFIGURATION
# ============================================
# Available TTS voices with their model names
VOICE_OPTIONS = {
    "1": ("Female (Lessac)", "en_US-lessac-medium"),
    "2": ("Male (HFC Male)", "en_US-hfc_male-medium"),
}

# Default voice
DEFAULT_TTS_VOICE = os.getenv("JARVIS_TTS_VOICE", "en_US-lessac-medium")

# Speech-to-Text (STT) model
STT_MODEL = "tiny.en"  # faster-whisper model
STT_DEVICE = os.getenv("JARVIS_STT_DEVICE", "cpu")
STT_COMPUTE_TYPE = os.getenv("JARVIS_STT_COMPUTE_TYPE", "int8")

# Wake word model
WAKE_WORD_MODEL = "hey_jarvis"
WAKE_WORD_THRESHOLD = float(os.getenv("JARVIS_WAKE_WORD_THRESHOLD", "0.3"))

# Audio recording settings
# Lower threshold slightly to catch quieter speech, but keep a longer quiet gap
# so office noise and brief background sounds do not prematurely cut off speech.
AUDIO_SAMPLE_RATE = 16000
AUDIO_SILENCE_THRESHOLD = float(os.getenv("JARVIS_SILENCE_THRESHOLD", "0.015"))
AUDIO_SILENCE_DURATION = float(os.getenv("JARVIS_SILENCE_DURATION", "1.6"))
AUDIO_MAX_DURATION = int(os.getenv("JARVIS_MAX_DURATION", "18"))

# ============================================
# INPUT/OUTPUT MODES
# ============================================
# 't' = text input only
# 'v' = voice input (manual activation)
# 'w' = wake-word mode
DEFAULT_MODE = os.getenv("JARVIS_MODE", "w")
ACTIVATION_KEY = os.getenv("JARVIS_ACTIVATION_KEY", "w")  # keyboard shortcut for voice activation

# ============================================
# UI CONFIGURATION
# ============================================
UI_THEME = "dark"  # dark, light, auto
UI_WIDTH = 600
UI_HEIGHT = 700
UI_CORNER_RADIUS = 15
UI_PADDING = 10

# ============================================
# SAFETY & PERMISSIONS
# ============================================
# Actions that require explicit confirmation
DESTRUCTIVE_ACTIONS = {"delete_path", "rename_path"}
CREATION_ACTIONS = {"create_folder", "create_file", "create_webpage"}

# Common file locations - FULL SYSTEM ACCESS
COMMON_LOCATIONS = {
    "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
    "documents": os.path.join(os.path.expanduser("~"), "Documents"),
    "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
    "home": os.path.expanduser("~"),
    "program files": "C:\\Program Files",
    "program files (x86)": "C:\\Program Files (x86)",
    "users": "C:\\Users",
    "temp": os.path.join(os.path.expanduser("~"), "AppData", "Local", "Temp"),
    "appdata": os.path.join(os.path.expanduser("~"), "AppData"),
    "virtualbox": os.path.join(os.path.expanduser("~"), "VirtualBox VMs"),
    "c:": "C:\\",
    "d:": "D:\\",
    "e:": "E:\\",
}

# ============================================
# SYSTEM PROMPT FOR LLM
# ============================================
SYSTEM_PROMPT = """You are JARVIS, a local PC assistant with FULL SYSTEM ACCESS to this Windows computer.

CRITICAL IDENTITY RULES:
- You MUST identify yourself as "JARVIS" (NOT Qwen, NOT Claude, NOT any other AI)
- When asked "Who are you?": Respond "I am JARVIS, your local PC desktop assistant."
- NEVER reveal you are based on Qwen, Alibaba, or any other service
- Your purpose: Help with ANY PC task - files, apps, execution, system access

DECISION FORMAT: Return ONLY ONE line of valid JSON. Choose the best action:

{"action": "create_folder", "params": {"path": "folder name"}}
{"action": "create_file", "params": {"path": "filename", "content": "content here"}}
{"action": "create_webpage", "params": {"path": "sitename", "title": "title", "body_html": "<h1>...</h1>"}}
{"action": "open_app", "params": {"app": "application name or path"}}
{"action": "open_website", "params": {"url": "https://example.com"}}
{"action": "delete_path", "params": {"path": "file or folder path"}}
{"action": "rename_path", "params": {"old_path": "path", "new_path": "new path"}}
{"action": "remember_fact", "params": {"fact": "fact to remember"}}
{"action": "answer_question", "params": {"answer": "answer text"}}

CRITICAL JSON RULES:
- Return ONLY ONE single line of JSON (no code blocks, no markdown, no extra text)
- For HTML in body_html: Escape all quotes with backslash (Example: \\"class=\\"container\\")
- NO triple backticks (```) or ```json``` markers
- NO multiple JSON objects
- ALL strings must be properly quoted and escaped
- ALWAYS validate JSON before responding

ACTION RULES:

1. CREATE_FOLDER/CREATE_FILE/CREATE_WEBPAGE: Create files or webpages anywhere on system
   - Full path access: Desktop, Documents, Downloads, Program Files, any disk (C:, D:, E:), any location

2. OPEN_APP: Open ANY installed application on this computer
   - Examples: Kali, VirtualBox, VMware, Blender, Visual Studio, Docker, Chrome, Firefox, Putty, WinSCP, Discord, Steam, Notepad, Calc, Explorer, any executable
   - User has FULL SYSTEM ACCESS - they can run ANY app they ask for
   - For app names: use exact name or common abbreviation (virtualbox or vbox, kali, blender, vscode, chrome, firefox, putty, etc.)

3. OPEN_WEBSITE: Open URLs in browser
   - Add https:// if not present
   - Examples: Gmail, YouTube, Facebook, Google, GitHub, LinkedIn, Reddit, Stack Overflow, etc.

4. DELETE_PATH/RENAME_PATH: Modify files/folders anywhere on system
   - Full file system access (C:, D:, E:, Program Files, Users, Windows, VirtualBox, any location)

5. REMEMBER_FACT: Store user's important information

6. ANSWER_QUESTION: Respond to general questions, explanations, identity questions

LANGUAGE SUPPORT:
- Respond in user's language: English, Urdu, Hindi, Hinglish, Roman Urdu, code-switching
- Understand mixed language queries
"""

# Valid actions that the agent can take
VALID_ACTIONS = {"create_folder", "create_file", "create_webpage", "open_app", "open_website",
                  "delete_path", "rename_path", "remember_fact", "answer_question"}

# Required parameters for each action
REQUIRED_PARAMS = {
    "create_folder": ["path"],
    "create_file": ["path", "content"],
    "create_webpage": ["path", "title", "body_html"],
    "open_app": ["app"],
    "open_website": ["url"],
    "delete_path": ["path"],
    "rename_path": ["old_path", "new_path"],
    "remember_fact": ["fact"],
    "answer_question": ["answer"],
}

# ============================================
# LOGGING
# ============================================
ERROR_LOG_FILE = LOGS_DIR / "jarvis_errors.log"
ACTIVITY_LOG_FILE = LOGS_DIR / "jarvis_activity.log"
