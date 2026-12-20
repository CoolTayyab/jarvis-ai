"""
JARVIS v2 - Text + Voice command assistant
Now supports: create_folder, create_file, create_webpage, open_app, answer_question
Plus optional voice input using faster-whisper.

Run:
    python jarvis_v2.py
"""

import subprocess
import os
import shutil
import requests
import json
import tempfile

_oww_model = None


def get_wake_word_model():
    """Load (and cache) the openWakeWord 'hey jarvis' model."""
    global _oww_model
    if _oww_model is None:
        import openwakeword
        from openwakeword.model import Model
        print("[SETUP] Downloading/loading wake word model (first time only)...")
        openwakeword.utils.download_models()
        _oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
    return _oww_model


def wait_for_wake_word(samplerate=16000, chunk_size=1280, threshold=0.3):
    """Continuously listen until 'Hey Jarvis' is detected."""
    import sounddevice as sd
    import numpy as np

    model = get_wake_word_model()
    print("[WAKE] Say 'Hey Jarvis' to activate...")

    with sd.InputStream(samplerate=samplerate, channels=1, dtype="int16", blocksize=chunk_size) as stream:
        while True:
            chunk, _ = stream.read(chunk_size)
            chunk = chunk.flatten()
            prediction = model.predict(chunk)
            score = prediction.get("hey_jarvis", 0)
            if score > threshold:
                model.reset()
                print("[WAKE] Detected! Listening for your command...")
                return

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = os.getenv("JARVIS_OLLAMA_MODEL", "qwen2.5:1.5b-instruct")
OLLAMA_TIMEOUT = 25

SYSTEM_PROMPT = """You are Jarvis, a local PC assistant. Decide on the single best action for the user's command and return ONLY valid JSON in this form:

{"action": "create_folder", "params": {"path": "folder name here"}}
{"action": "create_file", "params": {"path": "filename here", "content": "file content here"}}
{"action": "create_webpage", "params": {"path": "foldername_for_site", "title": "page title", "body_html": "<h1>...</h1><p>...</p>"}}
{"action": "open_app", "params": {"app": "notepad OR calc OR chrome OR explorer"}}
{"action": "open_website", "params": {"url": "https://example.com"}}
{"action": "delete_path", "params": {"path": "file or folder path"}}
{"action": "rename_path", "params": {"old_path": "current path", "new_path": "new path"}}
{"action": "remember_fact", "params": {"fact": "short fact to remember"}}
{"action": "answer_question", "params": {"answer": "answer here"}}

Rules:
- Use create_webpage for requests to make a website or landing page.
- Use open_app only for desktop apps like notepad, calc, chrome, explorer, cmd, mspaint, wordpad.
- Use open_website for real websites like Gmail, YouTube, Facebook, WhatsApp Web, Google, Outlook, Instagram.
- Use delete_path for deleting files or folders.
- Use rename_path for renaming files or folders.
- Use remember_fact when the user wants you to remember something.
- Use answer_question for general questions.
- Keep the reply in the same language as the user (English or Roman Urdu).
- Output only JSON, no markdown, no explanation.
"""


VALID_ACTIONS = {"create_folder", "create_file", "create_webpage", "open_app", "open_website",
                  "delete_path", "rename_path", "remember_fact", "answer_question"}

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

DESTRUCTIVE_ACTIONS = {"delete_path", "rename_path"}


def log_error(message):
    with open("jarvis_errors.log", "a", encoding="utf-8") as f:
        f.write(message + "\n---\n")


def validate_decision(decision):
    """Check the model's output has a known action and all required fields. Returns (is_valid, reason)."""
    if not isinstance(decision, dict):
        return False, "Response was not a JSON object"
    action = decision.get("action")
    if action not in VALID_ACTIONS:
        return False, f"Unknown or missing action: {action}"
    params = decision.get("params")
    if not isinstance(params, dict):
        return False, "Missing or invalid params"
    for field in REQUIRED_PARAMS[action]:
        if field not in params or params[field] in (None, ""):
            return False, f"Missing required field '{field}' for action '{action}'"
    return True, ""


MEMORY_FILE = "jarvis_memory.json"


def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"facts": [], "history": []}


def save_memory(memory):
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(memory, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[MEMORY ERROR] Could not save memory: {e}")


_memory = load_memory()


def build_context_block():
    lines = []
    if _memory.get("facts"):
        lines.append("Known facts you should remember about the user:")
        for f in _memory["facts"][-20:]:
            lines.append(f"- {f}")
    if _memory.get("history"):
        lines.append("Recent conversation (most recent last, use this for context like 'this folder'):")
        for turn in _memory["history"][-6:]:
            lines.append(f"- User said: \"{turn['user']}\" -> action taken: {turn['action']}")
    return "\n".join(lines)


def remember_turn(user_command, action):
    if not user_command or not str(user_command).strip():
        return

    history = _memory.setdefault("history", [])
    last_turn = history[-1] if history else None
    if last_turn and last_turn.get("user", "").strip().lower() == str(user_command).strip().lower() and last_turn.get("action") == action:
        return

    history.append({"user": user_command, "action": action})
    _memory["history"] = history[-20:]
    save_memory(_memory)


def call_ollama(user_command, retry_note=""):
    context_block = build_context_block()
    prompt = f"{SYSTEM_PROMPT}\n\n{context_block}\n\nUser command: {user_command}"
    if retry_note:
        prompt += f"\n\nNOTE: Your previous response was invalid because: {retry_note}. Try again, respond with ONLY valid JSON matching the format above."

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json"
    }
    response = requests.post(OLLAMA_URL, json=payload, timeout=OLLAMA_TIMEOUT)
    response.raise_for_status()
    raw_text = response.json()["response"].strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").replace("json", "", 1).strip()
    return raw_text


def ask_brain(user_command, max_retries=1):
    """Ask the model for a decision, validate it, and retry once automatically if it's malformed or incomplete."""
    last_reason = ""
    for attempt in range(max_retries + 1):
        raw_text = call_ollama(user_command, retry_note=last_reason)
        try:
            decision = json.loads(raw_text)
        except json.JSONDecodeError as e:
            last_reason = f"invalid JSON ({e})"
            log_error(f"Command: {user_command}\nAttempt {attempt}: JSON parse failed\nRaw output: {raw_text}")
            continue

        is_valid, reason = validate_decision(decision)
        if is_valid:
            return decision
        last_reason = reason
        log_error(f"Command: {user_command}\nAttempt {attempt}: validation failed ({reason})\nRaw output: {raw_text}")

    # All retries exhausted - fail safely, do nothing destructive
    return {"action": "answer_question",
            "params": {"answer": f"Sorry, I couldn't confidently understand that command after {max_retries + 1} tries. Please rephrase. (Logged to jarvis_errors.log)"}}


def resolve_existing_path(path):
    """Try to find the actual path. Returns (resolved_path, was_exact_match)."""
    if os.path.exists(path):
        return path, True
    candidates = []
    stripped = path.strip()
    for word in ("folder", "file", "directory"):
        if stripped.lower().endswith(" " + word):
            candidates.append(stripped[: -(len(word) + 1)].strip())
        if stripped.lower().startswith(word + " "):
            candidates.append(stripped[len(word) + 1:].strip())
    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate, False  # found it, but only via a guessed fallback
    return path, True  # nothing found either way - report as-is, will 404 downstream


def execute_action(decision):
    action = decision.get("action")
    params = decision.get("params", {})
    spoken = ""

    if action == "create_folder":
        path = params.get("path", "new_folder")
        os.makedirs(path, exist_ok=True)
        print(f"[DONE] Folder created: {path}")
        spoken = f"Done. I created the folder {path}."

    elif action == "create_file":
        path = params.get("path", "new_file.txt")
        content = params.get("content", "")
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[DONE] File created: {path}")
        spoken = f"Done. I created the file {path}."

    elif action == "create_webpage":
        folder = params.get("path", "new_website")
        title = params.get("title", "My Website")
        body_html = params.get("body_html", "<h1>Welcome</h1>")
        os.makedirs(folder, exist_ok=True)
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 40px; background: #f7f7f7; color: #222; }}
  h1 {{ color: #2c3e50; }}
</style>
</head>
<body>
{body_html}
</body>
</html>"""
        index_path = os.path.join(folder, "index.html")
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"[DONE] Webpage created: {index_path} (double-click to open in browser)")
        spoken = f"Done. I created the webpage in the folder {folder}."

    elif action == "open_app":
        app = params.get("app", "").strip().strip("'\"")
        try:
            os.startfile(app)
            print(f"[DONE] Opening: {app}")
            spoken = f"Opening {app}."
        except Exception as e1:
            try:
                subprocess.Popen(f'start "" {app}', shell=True)
                print(f"[DONE] Opening (fallback): {app}")
                spoken = f"Opening {app}."
            except Exception as e2:
                print(f"[ERROR] Could not open {app}: {e1} / {e2}")
                spoken = f"Sorry, I could not open {app}."

    elif action == "open_website":
        url = params.get("url", "").strip().strip("'\"")
        try:
            os.startfile(url)
            print(f"[DONE] Opening website: {url}")
            spoken = f"Opening {url}."
        except Exception as e:
            print(f"[ERROR] Could not open {url}: {e}")
            spoken = f"Sorry, I could not open that website."

    elif action == "delete_path":
        path = params.get("path", "").strip().strip("'\"")
        path, _ = resolve_existing_path(path)
        abs_target = os.path.abspath(path)
        abs_project = os.path.abspath(os.getcwd())
        if abs_target == abs_project or abs_project.startswith(abs_target + os.sep):
            print(f"[BLOCKED] Refusing to delete the project folder or a parent of it: {abs_target}")
            spoken = "Sorry, I won't delete the project folder or anything above it. That's blocked for safety."
            return spoken
        try:
            if not os.path.exists(path):
                print(f"[ERROR] Not found: {path}")
                spoken = f"I couldn't find {path}."
            elif os.path.isdir(path):
                shutil.rmtree(path)
                print(f"[DONE] Deleted folder: {path}")
                spoken = f"Deleted the folder {path}."
            else:
                os.remove(path)
                print(f"[DONE] Deleted file: {path}")
                spoken = f"Deleted the file {path}."
        except Exception as e:
            print(f"[ERROR] Could not delete {path}: {e}")
            spoken = f"Sorry, I could not delete {path}."

    elif action == "rename_path":
        old_path = params.get("old_path", "").strip().strip("'\"")
        old_path, _ = resolve_existing_path(old_path)
        new_path = params.get("new_path", "").strip().strip("'\"")
        try:
            if not os.path.exists(old_path):
                print(f"[ERROR] Not found: {old_path}")
                spoken = f"I couldn't find {old_path}."
            else:
                os.rename(old_path, new_path)
                print(f"[DONE] Renamed {old_path} -> {new_path}")
                spoken = f"Renamed it to {new_path}."
        except Exception as e:
            print(f"[ERROR] Could not rename {old_path}: {e}")
            spoken = f"Sorry, I could not rename that."

    elif action == "remember_fact":
        fact = params.get("fact", "").strip()
        if not fact:
            print("[MEMORY] Empty fact ignored.")
            spoken = "I didn't get a clear fact to remember."
            return spoken

        normalized = fact.lower()
        facts = _memory.setdefault("facts", [])
        if any(str(existing).strip().lower() == normalized for existing in facts):
            print(f"[MEMORY] Fact already known: {fact}")
            spoken = f"I already know that: {fact}."
            return spoken

        facts.append(fact)
        save_memory(_memory)
        print(f"[MEMORY] Remembered: {fact}")
        spoken = f"Got it, I'll remember that {fact}."

    elif action == "answer_question":
        answer = params.get('answer', '(no answer)')
        print(f"[JARVIS] {answer}")
        spoken = answer

    else:
        print(f"[JARVIS] Sorry, I don't know how to do: {action}")
        spoken = "Sorry, I don't know how to do that yet."

    return spoken


VOICE_OPTIONS = {
    "1": ("Female (Lessac)", "en_US-lessac-medium"),
    "2": ("Male (HFC Male)", "en_US-hfc_male-medium"),
}
PIPER_VOICE_NAME = VOICE_OPTIONS["1"][1]  # default; overwritten by user choice in main()
VOICES_DIR = "voices"

_piper_voice_cache = {}


def resolve_voice_model_path(voice_name):
    """Return the absolute path to a local Piper model, regardless of the current working directory."""
    repo_root = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(repo_root, VOICES_DIR, voice_name + ".onnx"),
        os.path.join(os.getcwd(), VOICES_DIR, voice_name + ".onnx"),
        os.path.join(VOICES_DIR, voice_name + ".onnx"),
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate
    return candidates[0]


def get_piper_voice(voice_name):
    """Load (and cache) a Piper voice using the Python API directly - avoids CLI/stdin issues."""
    if voice_name not in _piper_voice_cache:
        try:
            from piper import PiperVoice
        except Exception as exc:  # pragma: no cover - runtime dependency check
            raise RuntimeError("Piper TTS package is not installed or not importable in this environment.") from exc

        model_path = resolve_voice_model_path(voice_name)
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Piper voice model not found: {model_path}")
        _piper_voice_cache[voice_name] = PiperVoice.load(model_path)
    return _piper_voice_cache[voice_name]


def speak(text):
    """Convert text to speech using Piper's Python API directly and play it aloud."""
    global PIPER_VOICE_NAME

    if not text:
        return

    print(f"[SPEAKING] {text}")
    try:
        import wave
        import uuid
        import numpy as np
        import scipy.io.wavfile as wavfile
        import sounddevice as sd

        voice = get_piper_voice(PIPER_VOICE_NAME)
    except Exception as e:
        fallback_voice = VOICE_OPTIONS.get("2", (None, None))[1]
        if fallback_voice and fallback_voice != PIPER_VOICE_NAME:
            try:
                print(f"[TTS] Primary voice unavailable ({e}). Trying fallback voice: {fallback_voice}")
                PIPER_VOICE_NAME = fallback_voice
                voice = get_piper_voice(PIPER_VOICE_NAME)
            except Exception as fallback_error:
                print(f"[TTS ERROR] Could not speak: {fallback_error}")
                print("[TTS] Voice output is unavailable in this environment; continuing without speech.")
                return
        else:
            print(f"[TTS ERROR] Could not speak: {e}")
            print("[TTS] Voice output is unavailable in this environment; continuing without speech.")
            return

    try:
        import wave
        import uuid
        import numpy as np
        import scipy.io.wavfile as wavfile
        import sounddevice as sd

        wav_path = os.path.join(tempfile.gettempdir(), f"jarvis_reply_{uuid.uuid4().hex}.wav")
        with wave.open(wav_path, "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)

        rate, data = wavfile.read(wav_path)
        pad_samples = int(rate * 0.4)
        padding = np.zeros(pad_samples, dtype=data.dtype)
        data = np.concatenate([data, padding])
        sd.play(data, rate)
        sd.wait()
        try:
            os.remove(wav_path)
        except OSError:
            pass
    except Exception as e:
        print(f"[TTS ERROR] Could not speak: {e}")
        print("[TTS] Voice output is unavailable in this environment; continuing without speech.")


def record_until_silence(samplerate=16000, silence_threshold=0.02, silence_duration=1.3, max_duration=20):
    """Record from mic, starting when you speak and stopping automatically once you go quiet.
    Keeps a small rolling pre-buffer so the very first syllable isn't clipped."""
    import sounddevice as sd
    import numpy as np

    block_duration = 0.1  # seconds per chunk we check
    block_size = int(samplerate * block_duration)
    silence_blocks_needed = int(silence_duration / block_duration)
    max_blocks = int(max_duration / block_duration)
    pre_buffer_blocks = 3  # ~0.3s of audio kept before speech is detected

    recorded = []
    pre_buffer = []
    silence_count = 0
    started_speaking = False

    with sd.InputStream(samplerate=samplerate, channels=1, dtype="float32", blocksize=block_size) as stream:
        for _ in range(max_blocks):
            block, _ = stream.read(block_size)
            volume = float(np.sqrt(np.mean(block.astype(np.float64) ** 2)))
            is_voice = volume > silence_threshold

            if not started_speaking:
                if is_voice:
                    started_speaking = True
                    recorded.extend(pre_buffer)
                    recorded.append(block.copy())
                    silence_count = 0
                else:
                    pre_buffer.append(block.copy())
                    if len(pre_buffer) > pre_buffer_blocks:
                        pre_buffer.pop(0)
            else:
                recorded.append(block.copy())
                if is_voice:
                    silence_count = 0
                else:
                    silence_count += 1
                    if silence_count >= silence_blocks_needed:
                        break

    if not recorded:
        return np.zeros((0, 1), dtype="float32")
    return np.concatenate(recorded, axis=0)


_whisper_model = None


CREATION_ACTIONS = {"create_folder", "create_file", "create_webpage"}
COMMON_LOCATIONS = {
    "desktop": os.path.join(os.path.expanduser("~"), "Desktop"),
    "documents": os.path.join(os.path.expanduser("~"), "Documents"),
    "downloads": os.path.join(os.path.expanduser("~"), "Downloads"),
}


def ask_location(decision, mode):
    """For create actions, ask where to save it before executing."""
    if decision.get("action") not in CREATION_ACTIONS:
        return decision

    params = decision.get("params", {})
    name = params.get("path", "new_item")
    prompt_text = (f"Where should I save '{name}'? Say 'here' for this project folder, "
                    f"or say Desktop, Documents, or Downloads.")
    print(f"[LOCATION] {prompt_text}")

    if mode in ("v", "w"):
        speak(prompt_text)
        try:
            response = get_voice_command()
        except Exception:
            response = ""
    else:
        response = input(f"{prompt_text} [here]: ").strip()

    print(f"[LOCATION] Heard: '{response}'")

    cleaned = (response or "").lower().strip(" .,!?")
    if cleaned in ("", "here", "yahan", "yahin", "is folder", "isi folder", "project folder", "default", "same", "ok", "okay"):
        return decision  # unchanged - relative to the project folder

    for key, folder_path in COMMON_LOCATIONS.items():
        if key in cleaned:
            params["path"] = os.path.join(folder_path, name)
            decision["params"] = params
            print(f"[LOCATION] Will save to: {params['path']}")
            return decision

    # If the response doesn't look like a real location (too long / sentence-like),
    # don't use it as a folder name - fall back safely to the project folder instead.
    word_count = len(cleaned.split())
    looks_like_a_sentence = word_count > 4 or any(
        w in cleaned for w in ("said", "stop", "thank", "sorry", "please", "sir", "sorry")
    )
    if looks_like_a_sentence:
        print(f"[LOCATION] '{response}' doesn't look like a clear location - defaulting to the project folder.")
        speak("I didn't catch a clear location, so I'll save it in the project folder.")
        return decision

    # Otherwise treat their answer as a custom folder path
    params["path"] = os.path.join(response.strip(), name)
    decision["params"] = params
    print(f"[LOCATION] Will save to: {params['path']}")
    return decision


def describe_action(decision):
    action = decision.get("action")
    params = decision.get("params", {})
    if action == "delete_path":
        raw_path = params.get("path", "").strip().strip("'\"")
        resolved, exact = resolve_existing_path(raw_path)
        abs_path = os.path.abspath(resolved)
        if exact:
            return f"delete '{abs_path}'"
        else:
            return (f"delete '{abs_path}' -- NOTE: you said '{raw_path}', which doesn't exist exactly. "
                    f"This is my closest guess. Please double check this is really what you want to delete")
    if action == "rename_path":
        raw_path = params.get("old_path", "").strip().strip("'\"")
        resolved, exact = resolve_existing_path(raw_path)
        abs_path = os.path.abspath(resolved)
        if exact:
            return f"rename '{abs_path}' to '{params.get('new_path')}'"
        else:
            return (f"rename '{abs_path}' -- NOTE: you said '{raw_path}', which doesn't exist exactly. "
                    f"This is my closest guess -- to '{params.get('new_path')}'. Please double check")
    return action


def confirm_destructive(decision, mode):
    """For risky actions (delete/rename), ask for explicit confirmation before proceeding."""
    if decision.get("action") not in DESTRUCTIVE_ACTIONS:
        return True

    action = decision.get("action")
    params = decision.get("params", {})

    # If the target path doesn't actually exist, don't even ask to confirm - just say so.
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

    desc = describe_action(decision)
    prompt_text = f"Are you sure you want to {desc}? This cannot be undone. Say yes to confirm, or no to cancel."
    print(f"[CONFIRM] {prompt_text}")

    if mode in ("v", "w"):
        speak(prompt_text)
        try:
            response = get_voice_command()
        except Exception:
            response = ""
    else:
        response = input(f"{prompt_text} (yes/no): ").strip()

    print(f"[CONFIRM] Heard: '{response}'")
    cleaned = (response or "").lower().strip(" .,!?")
    confirmed = cleaned in ("yes", "yes sir", "confirm", "haan", "ha", "yeah", "yep", "sure", "ok", "okay", "yes please")
    if not confirmed:
        print("[CANCELLED] Action cancelled - nothing was changed.")
    return confirmed


def get_voice_command():
    """Record until the user stops talking, then transcribe with faster-whisper."""
    global _whisper_model
    from faster_whisper import WhisperModel

    if _whisper_model is None:
        print("[SETUP] Loading speech recognition model (first time only)...")
        _whisper_model = WhisperModel("tiny.en", device="cpu", compute_type="int8")

    samplerate = 16000
    print("[LISTENING] Speak now... (I'll stop automatically when you go quiet)")
    audio = record_until_silence(samplerate=samplerate)
    if audio.shape[0] < samplerate * 0.3:  # less than ~0.3s of audio, nothing meaningful said
        return ""
    print("[PROCESSING] Transcribing...")

    # Save to temp wav file for whisper
    import scipy.io.wavfile as wavfile
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wavfile.write(tmp.name, samplerate, audio)
        tmp_path = tmp.name

    segments, _ = _whisper_model.transcribe(
        tmp_path,
        vad_filter=True,
        initial_prompt="Commands like: open notepad, open calculator, open chrome, open gmail, "
                        "open youtube, open facebook, open whatsapp web, open instagram, "
                        "make a folder called, create a file, make a website about, "
                        "delete the folder called, delete the file called, remove this folder, "
                        "rename the folder to, rename the file to, "
                        "what is the capital of, sleep, exit, quit, yes, no."
    )
    segments = list(segments)
    os.remove(tmp_path)

    if not segments:
        return ""

    avg_logprob = sum(s.avg_logprob for s in segments) / len(segments)
    no_speech_prob = sum(s.no_speech_prob for s in segments) / len(segments)
    text = " ".join(s.text for s in segments).strip()

    if no_speech_prob > 0.6 or avg_logprob < -0.9:
        print(f"[STT] Not confident about what I heard (sounded unclear) - ignoring: '{text}'")
        return ""

    return text


def main():
    global PIPER_VOICE_NAME
    print("=== JARVIS v2 ===")
    mode = input("Mode - type 'w' for wake-word (Hey Jarvis), 'v' for manual voice, or 't' for text [default: w]: ").strip().lower()
    if mode == "":
        mode = "w"

    if mode in ("v", "w"):
        print("\nChoose a voice:")
        for key, (label, _) in VOICE_OPTIONS.items():
            print(f"  {key}. {label}")
        choice = input("Voice number: ").strip()
        if choice in VOICE_OPTIONS:
            PIPER_VOICE_NAME = VOICE_OPTIONS[choice][1]
        else:
            PIPER_VOICE_NAME = VOICE_OPTIONS["1"][1]
            print(f"Invalid choice, defaulting to: {VOICE_OPTIONS['1'][0]}")

        resolved_path = resolve_voice_model_path(PIPER_VOICE_NAME)
        if not os.path.exists(resolved_path):
            fallback_voice = VOICE_OPTIONS.get("2", (None, None))[1]
            if fallback_voice and fallback_voice != PIPER_VOICE_NAME:
                PIPER_VOICE_NAME = fallback_voice
                print(f"[TTS] Selected voice model not found at {resolved_path}. Falling back to: {fallback_voice}")
            else:
                print(f"[TTS] Voice model not found at {resolved_path}. Speech will stay disabled for this session.")
        print(f"Using voice: {PIPER_VOICE_NAME}")

    print()

    while True:
        if mode == "w":
            try:
                wait_for_wake_word()
                speak("Yes sir, what can I do today?")
            except Exception as e:
                print(f"[ERROR] Wake word listener failed: {e}")
                continue

            # Active session: keep taking commands without needing the wake word again,
            # until the user explicitly says "sleep"/"stop listening" or "exit"/"quit".
            while True:
                try:
                    user_input = get_voice_command()
                except Exception as e:
                    print(f"[ERROR] Voice input failed: {e}")
                    break

                if not user_input:
                    print("[INFO] No speech heard. Waiting for a clearer command...\n")
                    continue
                print(f"You (voice): {user_input}")

                cleaned_input = user_input.lower().strip(" .,!?")
                if cleaned_input in ("exit", "quit") or "exit" in cleaned_input.split() or "quit" in cleaned_input.split():
                    print("Jarvis: Goodbye!")
                    return
                if "sleep" in cleaned_input or "stop listening" in cleaned_input:
                    speak("Going to sleep.")
                    print("[INFO] Going back to sleep. Say 'Hey Jarvis' to wake me again.\n")
                    break

                try:
                    decision = ask_brain(user_input)
                    decision = ask_location(decision, mode)
                    if confirm_destructive(decision, mode):
                        spoken = execute_action(decision)
                    else:
                        spoken = "Okay, cancelled."
                    remember_turn(user_input, decision.get("action"))
                    speak(spoken)
                except requests.exceptions.ConnectionError:
                    print("[ERROR] Can't reach Ollama. Make sure it's running (ollama serve)")
                except Exception as e:
                    print(f"[ERROR] {e}")
                    log_error(f"Unexpected error on command '{user_input}': {e}")
                print()
            continue

        if mode == "v":
            try:
                user_input = get_voice_command()
                if not user_input:
                    print("[INFO] Didn't catch anything, listening again...\n")
                    continue
                print(f"You (voice): {user_input}")
            except Exception as e:
                print(f"[ERROR] Voice input failed: {e}")
                continue
        else:
            user_input = input("You: ").strip()

        cleaned_input = user_input.lower().strip(" .,!?")
        if cleaned_input in ("exit", "quit") or "exit" in cleaned_input.split() or "quit" in cleaned_input.split():
            print("Jarvis: Goodbye!")
            break
        if not user_input:
            continue

        try:
            decision = ask_brain(user_input)
            decision = ask_location(decision, mode)
            if confirm_destructive(decision, mode):
                spoken = execute_action(decision)
            else:
                spoken = "Okay, cancelled."
            remember_turn(user_input, decision.get("action"))
            if mode == "v":
                speak(spoken)
        except requests.exceptions.ConnectionError:
            print("[ERROR] Can't reach Ollama. Make sure it's running (ollama serve)")
        except Exception as e:
            print(f"[ERROR] {e}")
            log_error(f"Unexpected error on command '{user_input}': {e}")
        print()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nJarvis: Goodbye! (stopped with Ctrl+C)")
    except Exception as e:
        log_error(f"FATAL ERROR: {e}")
        print(f"\n[FATAL ERROR] Something unexpected went wrong: {e}")
        print("This has been logged to jarvis_errors.log. Please restart Jarvis (python jarvis_pro.py).")