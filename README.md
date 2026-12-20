# JARVIS - Personal AI Computer Agent

JARVIS is a local-first personal AI assistant that can understand natural language commands and **actually perform tasks** on your Windows PC instead of just explaining how to do them.

## 🎯 Core Principles

- **Local-First**: Runs entirely on your PC with no cloud dependency
- **Privacy**: Your data never leaves your computer
- **No Artificial Limits**: No daily message limits or token quotas
- **Modular Architecture**: Easy to extend with new tools and capabilities
- **Native Desktop UI**: Real Windows application, not a web browser

## 🚀 Features

### Current Capabilities
- 🎤 **Voice Input** - Speak naturally to give commands
- 🔊 **Voice Output** - Jarvis responds with natural speech
- 🧠 **Local LLM** - Ollama integration for on-device inference
- 📁 **File Operations** - Create, delete, rename files and folders
- 💻 **Application Control** - Open desktop apps and websites
- 🌐 **Web Browsing** - Open URLs in your default browser
- 📝 **Content Creation** - Generate HTML websites, text files
- 💾 **Memory** - Remembers facts and conversation history
- ✅ **Safety Checks** - Asks for confirmation on destructive operations
- 🎨 **Modern UI** - Native Windows desktop application

### Input Modes
- **Text (t)** - Type commands in the GUI or terminal
- **Voice (v)** - Speak commands with manual activation
- **Wake-word (w)** - Use "Hey Jarvis" to activate hands-free

## 📋 Requirements

- **Python**: 3.9+
- **Windows**: 10 or later
- **RAM**: 4GB minimum (8GB+ recommended)
- **Audio**: Microphone and speakers

### Dependencies
- `requests` - HTTP client for Ollama communication
- `faster-whisper` - Fast speech-to-text recognition
- `piper-tts` - High-quality text-to-speech synthesis
- `openwakeword` - Wake word detection
- `sounddevice` - Audio input/output
- `scipy` - Scientific computing
- `numpy` - Numerical computing
- `customtkinter` - Modern desktop UI
- `python-dotenv` - Configuration management

## 🔧 Installation

### 1. Clone/Setup the Project
```bash
cd d:\jarvis-ai
```

### 2. Create Virtual Environment (Recommended)
```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Install Ollama (for LLM)
Download and install from [ollama.com](https://ollama.com)

Then start Ollama server in a separate terminal:
```bash
ollama serve
```

And download the default model:
```bash
ollama pull qwen2.5:1.5b-instruct
```

### 5. Verify Voice Models
The voice models should already be in `voices/` directory:
- `en_US-lessac-medium.onnx` (Female voice)
- `en_US-hfc_male-medium.onnx` (Male voice)

## ⚙️ Configuration

### Environment Variables (.env)
Create a `.env` file in the project root:

```env
# LLM Settings
JARVIS_OLLAMA_URL=http://localhost:11434/api/generate
JARVIS_OLLAMA_MODEL=qwen2.5:1.5b-instruct
JARVIS_OLLAMA_TIMEOUT=25

# Voice Settings
JARVIS_TTS_VOICE=en_US-lessac-medium
JARVIS_STT_DEVICE=cpu
JARVIS_STT_COMPUTE_TYPE=int8

# Wake Word Settings
JARVIS_WAKE_WORD_THRESHOLD=0.3

# UI Settings
JARVIS_MODE=w
JARVIS_ACTIVATION_KEY=w
```

## 🎮 Running JARVIS

### Desktop UI (Recommended)
```bash
python main.py
```

This launches the native Windows GUI with:
- Conversation display
- Text input field
- Mode selector (Text, Voice, Wake-word)
- Voice selector
- Microphone activation button
- Status indicator

### CLI Mode (Text Only)
```bash
python main.py --cli --mode text
```

### CLI Mode (Voice)
```bash
python main.py --cli --mode voice
```

### CLI Mode (Wake-word)
```bash
python main.py --cli --mode wake-word
```

## 📝 Project Structure

```
jarvis-ai/
├── main.py                 # Entry point
├── requirements.txt        # Python dependencies
├── .env.example           # Configuration template
├── .gitignore            # Git ignore rules
├── README.md             # This file
│
├── config/
│   ├── __init__.py
│   └── settings.py       # Configuration and constants
│
├── core/
│   ├── __init__.py
│   └── llm.py           # LLM communication (Ollama)
│
├── agent/
│   ├── __init__.py
│   └── core.py          # Agent logic and decision making
│
├── tools/
│   ├── __init__.py
│   └── system.py        # System automation tools
│
├── voice/
│   ├── __init__.py
│   └── audio.py         # Speech recognition and synthesis
│
├── memory/
│   ├── __init__.py
│   └── storage.py       # Memory management
│
├── ui/
│   ├── __init__.py
│   └── desktop.py       # Desktop UI with CustomTkinter
│
├── voices/              # Piper TTS voice models
│   ├── en_US-lessac-medium.onnx
│   ├── en_US-lessac-medium.onnx.json
│   ├── en_US-hfc_male-medium.onnx
│   └── en_US-hfc_male-medium.onnx.json
│
├── logs/                # Error and activity logs
│   ├── jarvis_errors.log
│   └── jarvis_activity.log
│
├── jarvis_memory.json   # Persistent memory (facts and history)
└── __pycache__/         # Python cache (ignored)
```

## 💬 Example Commands

### File Operations
- "Create a folder called MyProject on my Desktop"
- "Create a file called notes.txt with content Hello World"
- "Delete the file old_document.txt"
- "Rename this folder to NewName"

### Applications
- "Open Notepad"
- "Open Chrome and go to Google"
- "Open Calculator"

### Web
- "Open YouTube"
- "Go to CNN.com"
- "Open Gmail"

### Content Creation
- "Create a website about my portfolio"
- "Create an HTML page for my business"

### Memory
- "Remember that my favorite color is blue"
- "Remember John's phone number is 555-1234"
- "What is my favorite color?"

### Control
- "Sleep" or "Stop listening" - (Wake-word/Voice mode) Return to sleep
- "Exit" or "Quit" - Close Jarvis

## 🛠️ Development

### Architecture Overview

1. **config/settings.py** - Centralized configuration
2. **memory/storage.py** - Persistent memory management
3. **core/llm.py** - LLM interaction via Ollama
4. **agent/core.py** - Agent orchestration and decision making
5. **tools/system.py** - System automation functions
6. **voice/audio.py** - Speech I/O (STT, TTS, wake word)
7. **ui/desktop.py** - Native Windows GUI
8. **main.py** - Application entry point

### Adding New Tools

To add a new tool/capability:

1. Create function in `tools/system.py`
2. Add action to `config/settings.py` VALID_ACTIONS
3. Update LLM system prompt to include new action
4. Add handler in `agent/core.py` execute_action()
5. Update requirements.txt if new dependencies needed

### Extending the LLM

To use a different LLM:

1. Modify `core/llm.py` call_ollama() function
2. Update configuration in `config/settings.py`
3. Keep the same decision format (JSON with action/params)

## 🐛 Troubleshooting

### Issue: "Can't reach Ollama"
- Make sure Ollama is running: `ollama serve`
- Check JARVIS_OLLAMA_URL in .env is correct
- Verify model is installed: `ollama list`

### Issue: "Voice output not working"
- Check voice models exist in `voices/` directory
- Verify `JARVIS_TTS_VOICE` is set correctly
- Test speakers/audio output

### Issue: "Speech not recognized"
- Speak clearly and loudly
- Adjust JARVIS_WAKE_WORD_THRESHOLD in .env (lower = more sensitive)
- Check microphone input is working

### Issue: "UI doesn't launch"
- Install CustomTkinter: `pip install customtkinter`
- Try CLI mode: `python main.py --cli --mode text`

## 📈 Performance Tips

- **Fast STT**: Uses `int8` quantization by default (faster)
- **Model Size**: Default uses qwen2.5:1.5b (very small, runs on most hardware)
- **GPU Support**: Can use GPU if available (set JARVIS_STT_DEVICE=cuda)
- **Caching**: Models are cached in memory after first load
- **Async**: Voice processing happens in background threads

## 🔐 Security & Safety

- **Destructive Actions**: Requires explicit confirmation (delete, rename)
- **Path Validation**: Won't delete project folder or parent directories
- **Error Isolation**: One failed command won't crash Jarvis
- **No Credentials**: Set important credentials in `.env` not in code
- **No Cloud**: Everything stays on your machine

## 📚 Next Steps for Development

### Phase 2 Features
- Browser automation (Selenium/Playwright)
- Advanced web search
- File preview/search
- System monitoring
- Application launcher

### Phase 3 Features
- Computer vision (screen understanding)
- Advanced automation workflows
- External API integration
- Plugin/extension system
- Advanced autonomous execution

## 📝 Logging

Errors are logged to `logs/jarvis_errors.log` for debugging. Activity can be logged to `logs/jarvis_activity.log` if enabled.

## 📄 License

This project is for personal use. Ensure compliance with all third-party library licenses.

## 🤝 Contributing

This is a personal project. Feel free to fork and modify for your own use!

## 💡 Tips & Tricks

- **Keyboard Shortcuts**: 
  - In GUI: Press Enter to send text input
  - Use 'w' key to activate voice listening
  
- **Memory**: Jarvis remembers facts you tell it - leverage this!
  
- **Model Options**:
  - qwen2.5:1.5b-instruct (current, fast, uses ~3.5GB)
  - mistral:7b-instruct (more capable, uses ~12GB)
  - neural-chat (smaller, uses ~2GB)

## ❓ FAQ

**Q: Does this work offline?**
A: Yes! Everything runs locally on your PC. You never need internet except for web browsing features.

**Q: Can I use a different LLM?**
A: Yes! Modify `core/llm.py` to use any LLM that can output JSON.

**Q: How do I improve accuracy?**
A: Better microphone, speak clearly, adjust wake-word threshold.

**Q: Can I add voice commands?**
A: Yes! Add them to the system prompt in `config/settings.py`.

**Q: Where do my files get created?**
A: By default in the project folder, but you can specify locations (Desktop, Documents, Downloads).

---

**Status**: ✅ Foundation Phase Complete - Ready for Phase 2 Development

For questions or issues, check the error logs or review the code comments.
