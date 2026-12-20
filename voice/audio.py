"""
Voice module for Jarvis
Handles speech recognition (STT), text-to-speech (TTS), wake word detection, and audio I/O
"""
import os
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Optional

import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wavfile

from config.settings import (
    VOICES_DIR, STT_MODEL, STT_DEVICE, STT_COMPUTE_TYPE,
    WAKE_WORD_MODEL, WAKE_WORD_THRESHOLD, AUDIO_SAMPLE_RATE, AUDIO_SILENCE_THRESHOLD,
    AUDIO_SILENCE_DURATION, AUDIO_MAX_DURATION, VOICE_OPTIONS, DEFAULT_TTS_VOICE
)

# Global model caches
_piper_voice_cache = {}
_whisper_model = None
_oww_model = None
_active_voice = DEFAULT_TTS_VOICE


def set_voice(voice_name: str) -> None:
    """Set the active TTS voice"""
    global _active_voice
    _active_voice = voice_name


def get_active_voice() -> str:
    """Get the currently active TTS voice name"""
    return _active_voice


def resolve_voice_model_path(voice_name: str) -> Path:
    """Locate a Piper voice model file in the voices directory"""
    candidates = [
        Path(__file__).parent.parent / VOICES_DIR / f"{voice_name}.onnx",
        Path.cwd() / VOICES_DIR / f"{voice_name}.onnx",
        VOICES_DIR / f"{voice_name}.onnx",
    ]
    
    for candidate in candidates:
        if candidate.exists():
            return candidate
    
    return candidates[0]


def get_piper_voice(voice_name: str):
    """Load and cache a Piper voice model with optimized caching"""
    if voice_name not in _piper_voice_cache:
        try:
            from piper import PiperVoice
        except ImportError as e:
            raise RuntimeError(
                "Piper TTS package is not installed or not importable. "
                "Install with: pip install piper-tts"
            ) from e
        
        model_path = resolve_voice_model_path(voice_name)
        if not model_path.exists():
            raise FileNotFoundError(f"Piper voice model not found: {model_path}")
        
        print(f"[CACHE] Loading voice model: {voice_name}...")
        try:
            _piper_voice_cache[voice_name] = PiperVoice.load(model_path)
            print(f"[CACHE] Voice model cached: {voice_name}")
        except Exception as e:
            raise RuntimeError(f"Failed to load Piper voice {voice_name}: {e}") from e
    
    return _piper_voice_cache[voice_name]


def speak(text: str, voice_name: Optional[str] = None) -> bool:
    """
    Convert text to speech and play it with enhanced error handling
    
    Args:
        text: Text to speak
        voice_name: Optional voice to use (uses default if None)
    
    Returns:
        True if successful, False if TTS unavailable
    """
    global _active_voice
    
    if not text:
        return False
    
    voice_name = voice_name or _active_voice
    text_preview = text[:50] + "..." if len(text) > 50 else text
    print(f"[TTS] Speaking: {text_preview}")
    
    try:
        voice = get_piper_voice(voice_name)
    except Exception as e:
        # Try fallback voice
        fallback_voice = VOICE_OPTIONS.get("2", (None, None))[1]
        if fallback_voice and fallback_voice != _active_voice:
            try:
                print(f"[TTS] Primary voice unavailable. Trying fallback: {fallback_voice}")
                _active_voice = fallback_voice
                voice = get_piper_voice(fallback_voice)
            except Exception as fallback_error:
                print(f"[TTS ERROR] Could not speak: {fallback_error}")
                return False
        else:
            print(f"[TTS ERROR] Could not speak: {e}")
            return False
    
    try:
        import wave
        
        wav_path = Path(tempfile.gettempdir()) / f"jarvis_reply_{uuid.uuid4().hex}.wav"
        
        with wave.open(str(wav_path), "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
        
        print(f"[TTS] Audio file generated: {wav_path.name}")
        
        # Read and play the audio
        rate, data = wavfile.read(str(wav_path))
        
        # Add padding to prevent clipping
        pad_samples = int(rate * 0.4)
        padding = np.zeros(pad_samples, dtype=data.dtype)
        data = np.concatenate([data, padding])
        
        print(f"[TTS] Playing audio ({len(data) / rate:.1f}s)...")
        sd.play(data, rate)
        sd.wait()
        print(f"[TTS] Finished speaking")
        
        try:
            wav_path.unlink()
        except OSError:
            pass
        
        return True
    
    except Exception as e:
        print(f"[TTS ERROR] Audio playback failed: {e}")
        return False


def record_until_silence(
    samplerate: int = AUDIO_SAMPLE_RATE,
    silence_threshold: float = AUDIO_SILENCE_THRESHOLD,
    silence_duration: float = AUDIO_SILENCE_DURATION,
    max_duration: float = AUDIO_MAX_DURATION,
    stop_event: Optional[threading.Event] = None,
) -> np.ndarray:
    """
    Record audio from microphone until silence is detected
    Automatically starts when speech is detected and stops after silence period
    
    Args:
        samplerate: Audio sample rate in Hz
        silence_threshold: Volume threshold for silence detection
        silence_duration: Duration of silence needed to stop recording
        max_duration: Maximum recording duration in seconds
    
    Returns:
        numpy array of audio samples
    """
    block_duration = 0.1  # seconds per chunk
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
            if stop_event is not None and stop_event.is_set():
                break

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


def get_wake_word_model():
    """Load and cache the wake word detection model with retry logic"""
    global _oww_model
    
    if _oww_model is None:
        try:
            import openwakeword
            from openwakeword.model import Model
        except ImportError as e:
            raise RuntimeError(
                "openwakeword package is not installed. "
                "Install with: pip install openwakeword"
            ) from e
        
        print("[SETUP] Downloading/loading wake word model (first time only)...")
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                openwakeword.utils.download_models()
                _oww_model = Model(wakeword_models=["hey_jarvis"], inference_framework="onnx")
                print("[SETUP] Wake word model loaded successfully")
                return _oww_model
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"[SETUP] Model load failed (attempt {attempt + 1}/{max_retries}): {e}")
                    print("[SETUP] Retrying...")
                else:
                    raise RuntimeError(f"Failed to load wake word model after {max_retries} attempts: {e}") from e
    
    return _oww_model


def wait_for_wake_word(
    samplerate: int = AUDIO_SAMPLE_RATE,
    chunk_size: int = 1280,
    threshold: float = WAKE_WORD_THRESHOLD
) -> bool:
    """
    Listen for wake word ("Hey Jarvis") with enhanced reliability
    
    Args:
        samplerate: Audio sample rate
        chunk_size: Size of audio chunks to process
        threshold: Detection threshold (0-1)
    
    Returns:
        True when wake word is detected
    """
    try:
        model = get_wake_word_model()
    except RuntimeError as e:
        print(f"[WAKE WORD ERROR] {e}")
        return False
    
    print("[WAKE] Listening for 'Hey Jarvis'...")
    consecutive_detections = 0
    min_confirmations = 2  # Require 2 consecutive detections to reduce false positives
    
    try:
        with sd.InputStream(samplerate=samplerate, channels=1, dtype="int16", blocksize=chunk_size) as stream:
            while True:
                chunk, _ = stream.read(chunk_size)
                chunk = chunk.flatten()
                
                try:
                    prediction = model.predict(chunk)
                    score = prediction.get("hey_jarvis", 0)
                    
                    if score > threshold:
                        consecutive_detections += 1
                        print(f"[WAKE] Detected (confidence: {score:.2f})")
                        
                        if consecutive_detections >= min_confirmations:
                            model.reset()
                            print("[WAKE] Confirmed! Listening for your command...")
                            return True
                    else:
                        if consecutive_detections > 0:
                            consecutive_detections = 0
                            print("[WAKE] Reset detection counter")
                except Exception as e:
                    print(f"[WAKE] Prediction error: {e}")
                    continue
                    
    except KeyboardInterrupt:
        print("[WAKE] Interrupted by user")
        return False
    except Exception as e:
        print(f"[WAKE WORD ERROR] {e}")
        return False


def get_whisper_model():
    """Load and cache the Whisper STT model with retry logic"""
    global _whisper_model
    
    if _whisper_model is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as e:
            raise RuntimeError(
                "faster-whisper package is not installed. "
                "Install with: pip install faster-whisper"
            ) from e
        
        print("[SETUP] Loading speech recognition model (first time only)...")
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                _whisper_model = WhisperModel(
                    STT_MODEL, 
                    device=STT_DEVICE, 
                    compute_type=STT_COMPUTE_TYPE
                )
                print("[SETUP] Speech recognition model loaded successfully")
                return _whisper_model
            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"[SETUP] Model load failed (attempt {attempt + 1}/{max_retries}): {e}")
                    print("[SETUP] Retrying...")
                else:
                    raise RuntimeError(f"Failed to load Whisper model after {max_retries} attempts: {e}") from e
    
    return _whisper_model


def get_voice_command(samplerate: int = AUDIO_SAMPLE_RATE, stop_event: Optional[threading.Event] = None) -> str:
    """
    Record voice input and transcribe using Whisper
    
    Args:
        samplerate: Audio sample rate in Hz
        stop_event: Optional event used to cancel listening mid-record
    
    Returns:
        Transcribed text or empty string if no speech detected
    """
    try:
        model = get_whisper_model()
    except RuntimeError as e:
        print(f"[STT ERROR] {e}")
        return ""

    if stop_event is not None and stop_event.is_set():
        return ""

    print("[LISTENING] Speak now... (I'll stop automatically when you go quiet)")

    try:
        audio = record_until_silence(samplerate=samplerate, stop_event=stop_event)
        if stop_event is not None and stop_event.is_set():
            return ""

        # Require minimum audio duration
        if audio.shape[0] < samplerate * 0.3:  # less than 0.3 seconds
            return ""
        
        print("[PROCESSING] Transcribing...")
        
        # Save to temp file for transcription
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            wavfile.write(tmp.name, samplerate, audio)
            tmp_path = tmp.name
        
        try:
            segments, _ = model.transcribe(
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
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        
        if not segments:
            return ""
        
        # Calculate confidence metrics
        avg_logprob = sum(s.avg_logprob for s in segments) / len(segments)
        no_speech_prob = sum(s.no_speech_prob for s in segments) / len(segments)
        text = " ".join(s.text for s in segments).strip()
        
        # Filter out low-confidence results
        if no_speech_prob > 0.6 or avg_logprob < -0.9:
            print(f"[STT] Not confident about what I heard (sounded unclear) - ignoring: '{text}'")
            return ""
        
        return text
    
    except KeyboardInterrupt:
        return ""
    except Exception as e:
        print(f"[STT ERROR] {e}")
        return ""
