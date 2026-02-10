"""
Voice Generator Module
Generates speech audio from text using Bark TTS.
"""
import os
from pathlib import Path
from datetime import datetime
import numpy as np
from scipy.io.wavfile import write as write_wav
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import BARK_SETTINGS, OUTPUT_DIR

# Set environment variable for 8GB VRAM before importing Bark
if BARK_SETTINGS.get("use_small_models", True):
    os.environ["SUNO_USE_SMALL_MODELS"] = "True"

# Fix for PyTorch 2.6+ weights_only change
# Bark's model files require weights_only=False for loading
import torch
_original_torch_load = torch.load

def _patched_torch_load(*args, **kwargs):
    """Patched torch.load that defaults to weights_only=False for compatibility."""
    if 'weights_only' not in kwargs:
        kwargs['weights_only'] = False
    return _original_torch_load(*args, **kwargs)

torch.load = _patched_torch_load

# Lazy import of Bark (heavy model)
_bark_loaded = False
_generate_audio = None
_preload_models = None
_SAMPLE_RATE = 24000


def _load_bark():
    """Lazy load Bark TTS to avoid memory usage when not needed."""
    global _bark_loaded, _generate_audio, _preload_models, _SAMPLE_RATE
    
    if _bark_loaded:
        return
    
    try:
        from bark import generate_audio, preload_models, SAMPLE_RATE
        _generate_audio = generate_audio
        _preload_models = preload_models
        _SAMPLE_RATE = SAMPLE_RATE
        _bark_loaded = True
        print("Bark TTS loaded successfully!")
    except ImportError:
        raise ImportError(
            "Bark TTS not installed. Run:\n"
            "pip install git+https://github.com/suno-ai/bark.git"
        )


def preload():
    """Preload Bark models into GPU memory."""
    _load_bark()
    print("Preloading Bark models...")
    _preload_models()
    print("Models loaded!")


def generate_voice(
    script: str,
    output_path: str = None,
    voice_preset: str = None
) -> str:
    """
    Generate speech audio from script text using Bark TTS.
    
    Args:
        script: The text to convert to speech
        output_path: Optional path for output file
        voice_preset: Bark voice preset (default from settings)
    
    Returns:
        str: Path to the generated audio file
    """
    _load_bark()
    
    voice_preset = voice_preset or BARK_SETTINGS["voice_preset"]
    
    # Generate output path if not provided
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = str(OUTPUT_DIR / f"voice_{timestamp}.wav")
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    print(f"Generating voice with preset: {voice_preset}")
    print(f"Script length: {len(script)} characters")
    
    # Split long scripts into chunks (Bark works best with shorter texts)
    # Max ~200 characters per chunk for best quality
    MAX_CHUNK_LENGTH = 200
    
    if len(script) <= MAX_CHUNK_LENGTH:
        chunks = [script]
    else:
        # Split by sentences, then recombine into chunks
        sentences = script.replace(".", ".|").replace("!", "!|").replace("?", "?|").split("|")
        sentences = [s.strip() for s in sentences if s.strip()]
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            if len(current_chunk) + len(sentence) < MAX_CHUNK_LENGTH:
                current_chunk += " " + sentence if current_chunk else sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = sentence
        
        if current_chunk:
            chunks.append(current_chunk)
    
    print(f"Processing {len(chunks)} audio chunks...")
    
    # Generate audio for each chunk
    audio_arrays = []
    for i, chunk in enumerate(chunks):
        print(f"  Generating chunk {i+1}/{len(chunks)}: {chunk[:50]}...")
        audio_array = _generate_audio(chunk, history_prompt=voice_preset)
        audio_arrays.append(audio_array)
        
        # Add small pause between chunks (0.3 seconds of silence)
        if i < len(chunks) - 1:
            silence = np.zeros(int(_SAMPLE_RATE * 0.3))
            audio_arrays.append(silence)
    
    # Concatenate all audio
    full_audio = np.concatenate(audio_arrays)
    
    # Normalize audio to prevent clipping
    full_audio = full_audio / np.max(np.abs(full_audio))
    
    # Convert to int16 for WAV file
    audio_int16 = (full_audio * 32767).astype(np.int16)
    
    # Save to file
    write_wav(output_path, _SAMPLE_RATE, audio_int16)
    
    duration = len(full_audio) / _SAMPLE_RATE
    print(f"Audio saved to: {output_path}")
    print(f"Duration: {duration:.2f} seconds")
    
    return output_path


def get_available_voices() -> list:
    """Get list of available Bark voice presets."""
    voices = [
        "v2/en_speaker_0",
        "v2/en_speaker_1",
        "v2/en_speaker_2",
        "v2/en_speaker_3",
        "v2/en_speaker_4",
        "v2/en_speaker_5",
        "v2/en_speaker_6",  # Default - clear male voice
        "v2/en_speaker_7",
        "v2/en_speaker_8",
        "v2/en_speaker_9",
    ]
    return voices


if __name__ == "__main__":
    # Test the module
    test_script = """
    OpenAI just dropped something insane.
    GPT-5 is here, and it changes everything.
    First, it can now reason through complex problems.
    Second, the pricing is actually affordable.
    Third, it's available to everyone starting today.
    Comment AI for the full breakdown.
    """
    
    try:
        audio_path = generate_voice(test_script.strip())
        print(f"\nTest audio saved to: {audio_path}")
    except ImportError as e:
        print(f"Error: {e}")
    except Exception as e:
        print(f"Error generating voice: {e}")
