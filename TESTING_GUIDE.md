# JARVIS v2.0.1 - Quick Start & Testing Guide

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Verify installation
python main.py --version
```

## Running JARVIS

### GUI Mode (Recommended)
```bash
python main.py
```
This starts the native Windows desktop application with full voice support.

### CLI Modes
```bash
# Text input mode
python main.py --cli --mode text

# Voice input mode (manual activation)
python main.py --cli --mode voice

# Wake-word mode (hands-free, say "Hey Jarvis")
python main.py --cli --mode wake-word
```

## Requirements

### Core Dependencies
- **Python 3.8+**
- **Ollama** - Local LLM server (download from ollama.ai)
  - Must be running: `ollama serve`
  - Default model: `qwen2.5:1.5b-instruct`

### Optional for Better Performance
- **CUDA** - For GPU acceleration on NVIDIA GPUs
- **Intel OpenVINO** - For Intel GPU support

## Features

### ✅ Implemented
- 🎤 Voice input with faster-whisper (CPU/GPU)
- 🔊 Voice output with Piper TTS (multiple voices)
- 🎯 Wake-word detection ("Hey Jarvis")
- 📁 File operations (create, delete, rename, move)
- 💻 Application control (open apps, websites)
- 🌐 Web browsing automation
- 📝 Content creation (HTML websites, text files)
- 💾 Persistent memory (facts, conversation history)
- 🧠 Local LLM integration (Ollama)
- 🎨 Modern desktop UI (CustomTkinter)

### Performance Features
- Model caching for fast subsequent runs
- Multi-confirmation wake-word detection (reduces false positives)
- Automatic audio silence detection
- Confidence scoring for speech recognition
- Fallback voice support

## Testing Checklist

### 1. Basic Startup
```bash
# Should show version and startup banner
python main.py --version
```
✅ **Expected**: Version 2.0.1 displayed

### 2. Module Imports
```bash
python -c "from memory.storage import Memory; from agent.core import JarvisAgent; print('✓ OK')"
```
✅ **Expected**: "✓ OK" printed without errors

### 3. Configuration Check
```bash
python -c "from config.settings import JARVIS_VERSION, OLLAMA_MODEL, ERROR_LOG_FILE; print(f'Version: {JARVIS_VERSION}'); print(f'Model: {OLLAMA_MODEL}')"
```
✅ **Expected**: Shows version 2.0.1 and model name

### 4. Text Mode Test
```bash
python main.py --cli --mode text
# Type: what is 2+2
# Type: exit
```
✅ **Expected**: Jarvis responds with calculation and exits gracefully

### 5. Voice Setup
Before running voice modes, ensure:
- Microphone is working and unmuted
- Speakers are working and not muted
- Ollama is running: `ollama serve`

### 6. Wake-Word Testing
```bash
python main.py --cli --mode wake-word
# Speak: "Hey Jarvis"
# Speak: "what time is it"
# Speak: "exit"
```
✅ **Expected**: 
- Detects "Hey Jarvis" and activates
- Processes speech command
- Responds with spoken answer
- Exits cleanly

## Troubleshooting

### "Cannot reach Ollama" Error
**Solution**: Make sure Ollama is running
```bash
ollama serve
# In another terminal:
python main.py --cli --mode text
```

### "Model not found" Error
**Solution**: Download the required model
```bash
ollama pull qwen2.5:1.5b-instruct
```

### "No audio device" Error
**Solution**: Check Windows audio settings and ensure microphone is enabled

### Voice output not working
**Solution**: Ensure Piper voice models are in `voices/` directory:
- `en_US-lessac-medium.onnx`
- `en_US-hfc_male-medium.onnx`

### UI won't start
**Solution**: Install CustomTkinter
```bash
pip install customtkinter
```

## Performance Tips

1. **First Run**: Model loading takes 2-5 minutes (cached after first run)
2. **GPU Acceleration**: Set environment variable for faster inference
   ```bash
   set JARVIS_STT_DEVICE=cuda
   python main.py
   ```
3. **Wake-Word Sensitivity**: Adjust threshold in settings
   ```bash
   set JARVIS_WAKE_WORD_THRESHOLD=0.4
   ```

## Version History

### v2.0.1 (2026-09-01)
- Enhanced wake-word detection with multi-confirmation
- Improved model loading with retry logic
- Better error handling and recovery
- Browser automation fallback support
- Comprehensive logging and debugging
- Performance optimizations

### v2.0.0 (Previous)
- Initial production release
- All core features working
- Desktop UI
- Voice support

## Support & Debugging

For detailed debugging:
```bash
# Check error log
type logs/jarvis_errors.log

# Run in verbose mode with debugging
python main.py --cli --mode text
```

## System Specifications

**Minimum**:
- CPU: Intel i5 / AMD Ryzen 5
- RAM: 8GB
- Storage: 10GB (for models)
- OS: Windows 10/11

**Recommended**:
- CPU: Intel i7 / AMD Ryzen 7
- GPU: NVIDIA RTX 3050+ or Intel Arc
- RAM: 16GB
- Storage: 20GB (SSD)

## License & Credits

Built with:
- Ollama (Local LLM)
- faster-whisper (Speech Recognition)
- Piper (Text-to-Speech)
- openWakeWord (Wake Word Detection)
- CustomTkinter (Desktop UI)
