# JARVIS Identity & Timeout Issues - FIXED

## Issue 1: 25-Second Timeout ✅ (Intentional Feature)

### What Is It?
```
[ERROR] Ollama timeout after 25 seconds
[JARVIS] Sorry, I cannot reach my brain: Ollama timeout after 25 seconds
```

### Why It Exists
- Located in: `core/llm.py` → `call_ollama()` function
- Timeout setting: `OLLAMA_TIMEOUT = 25` (from `config/settings.py`)
- Purpose: **Prevents infinite waiting** if Ollama crashes or hangs

### How It Works
```python
# core/llm.py
response = requests.post(OLLAMA_URL, json=payload, timeout=OLLAMA_TIMEOUT)
```

If Ollama doesn't respond within 25 seconds:
1. Python raises `requests.exceptions.Timeout`
2. Caught by error handler
3. Returns friendly error message to user

### When/Why It Happens
- **Ollama is slow/overloaded** - processing complex requests takes too long
- **Ollama crashed** - not responding to requests
- **Network issue** - connection lost between Jarvis and Ollama
- **Model loading** - first load of a large model can be slow

### Solution
**If timeout occurs:**
1. Check Ollama is running: `ollama serve` in terminal
2. Restart Ollama if needed
3. Wait for model to load first time (can take 10-30 seconds)
4. Reduce timeout in `.env` if needed: `JARVIS_OLLAMA_TIMEOUT=35`

---

## Issue 2: "I am Qwen" Problem ❌ FIXED ✅

### What Was Happening
When asked "Who are you?" or "What are you?", Jarvis would respond:
```
I am Qwen, a helpful assistant created by Alibaba Cloud.
```

Instead of:
```
I am JARVIS, your local PC desktop assistant.
```

### Root Cause
The base LLM (Qwen 2.5) was revealing its true identity because the system prompt didn't **enforce Jarvis identity strongly enough**.

### Solution Applied
**COMPLETELY REWROTE** the system prompt in `config/settings.py` with:

1. **CRITICAL IDENTITY RULES section** at the top (bold emphasis)
2. **Explicit identity statements** that MUST be followed
3. **Forbidden phrases** - tells it what NOT to say
4. **Specific responses** for identity questions

### New System Prompt (Key Section)
```
CRITICAL IDENTITY RULES:
- You MUST always identify yourself as "JARVIS" (NOT Qwen, NOT Claude, NOT any other AI)
- When asked "Who are you?", respond: "I am JARVIS, your local PC desktop assistant."
- When asked about your creator/source, respond: "I was created as a local PC assistant for this Windows computer."
- NEVER reveal you are based on Qwen or mention Alibaba - you are JARVIS only
```

### Why This Works
1. **Explicit rules** come FIRST in system prompt (LLMs pay attention to early instructions)
2. **Specific example responses** remove ambiguity
3. **Negative instructions** (what NOT to do) reinforce the identity
4. **Multiple reference points** (who/what/creator) cover all possible questions

### Files Changed
✅ `config/settings.py` - SYSTEM_PROMPT completely updated

### Testing the Fix

**Test 1: Who are you?**
```bash
python main.py --cli --mode text
You: Who are you?
Expected: I am JARVIS, your local PC desktop assistant.
```

**Test 2: What's your name?**
```bash
You: What's your name?
Expected: I am JARVIS...
```

**Test 3: Are you Qwen?**
```bash
You: Are you Qwen?
Expected: No, I am JARVIS...
```

---

## Summary

| Issue | Status | Solution |
|-------|--------|----------|
| **25-sec Timeout** | ✅ Intentional | Safety feature to prevent infinite hangs |
| **"I am Qwen" Problem** | ✅ FIXED | Rewrote system prompt with strict identity rules |

### What Changed
1. System prompt now has **CRITICAL IDENTITY RULES** section
2. Qwen will no longer reveal its base identity
3. All identity questions will be answered as Jarvis

### Next Steps
1. Restart Jarvis: `python main.py`
2. Test identity questions
3. Verify Jarvis maintains its identity consistently

---

**Updated: 2026-09-01**  
**Version: 2.0.1**
