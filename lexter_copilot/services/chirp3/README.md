# Chirp3 Audio Generation Service

Simple text-to-speech service using Google Cloud Chirp 3 HD voices for Brazilian Portuguese.

## Features

- **High-quality audio**: Google Cloud Chirp 3 HD voices optimized for Brazilian Portuguese
- **Voice selection**: Multiple voice options with context-based recommendations
- **Pause control**: Official Chirp3 pause tags for natural speech flow
- **Audio processing**: Speed acceleration and format conversion support
- **Debug mode**: Audio file saving for development and testing
- **Simple interface**: Direct text-to-speech with natural pause support

## Basic Usage

```python
from lexter_copilot.services.chirp3 import generate_audio_chirp3, Chirp3Voice

# Generate audio with default settings
audio_bytes = generate_audio_chirp3(
    message="Olá, Lucas! Como posso te ajudar hoje?",
    voice=Chirp3Voice.LEDA,
    speaking_rate=1.1
)

# Generate audio with pause control
audio_bytes = generate_audio_chirp3(
    message="Olá, [pause] como você está? [pause short] Posso ajudar em algo?",
    voice=Chirp3Voice.LEDA,
    speaking_rate=1.0,
    use_markup=True
)

# Save to file
with open("output.wav", "wb") as f:
    f.write(audio_bytes)
```

## Available Functions

- `generate_audio_chirp3()` - Main audio generation function
- `get_voice_for_context()` - Get voice recommendation based on context
- `list_available_voices()` - List all available voices

## Voice Options

Available through `Chirp3Voice` enum:
- **KORE** - Conversational, warm (default)
- **LEDA** - Professional, clear
- **ZEPHYR** - Friendly, approachable
- **CHARON** - Deep, professional (male)
- And more...

## Parameters

- `message` - Text to convert to speech (supports pause tags)
- `voice` - Voice to use (Chirp3Voice enum)
- `speaking_rate` - Speech speed (0.25x to 2.0x, default: 1.0)
- `use_markup` - Enable pause tag processing (default: True)
- `custom_pronunciations` - Dict for custom word pronunciations
- `debug_mode` - Save audio files for testing

## Pause Control

Chirp3 service supports intelligent pause tags that are automatically converted to natural punctuation:

- `[pause]` - Natural pause (converted to `...`)
- `[pause short]` - Short pause (converted to `,`)
- `[pause long]` - Long pause (converted to `... ,`)

```python
# Example with different pause types
message = "Primeiro... [pause] vamos explicar isso. [pause short] Depois, [pause long] partimos para a prática."
audio_bytes = generate_audio_chirp3(message, use_markup=True)

# The service automatically converts this to:
# "Primeiro... ... vamos explicar isso, Depois, ... , partimos para a prática."
```

**How it works:**
1. Tags are detected automatically
2. Converted to natural punctuation that TTS engines understand better
3. Results in more natural and consistent pause behavior

## Configuration

Requires Google Cloud service account credentials configured in `cfg.secrets.GCP_SERVICE_ACCOUNT_SECRET_KEY`.
