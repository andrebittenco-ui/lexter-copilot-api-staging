# Audio Generation System Architecture

## Overview

The audio generation system provides a unified interface for generating audio from text using multiple providers (ElevenLabs, Gemini, OpenAI) with fallback mechanisms and consistent output formatting.

## High-Level System Overview

The complete audio generation pipeline consists of three main modules that transform a basic text message into a natural, human-like audio experience:

### System Modules

```mermaid
graph TB
    subgraph "INPUT"
        A[Raw Text Message]
    end

    subgraph "PRE-PROCESSING MODULE"
        B[AudioAgent Configuration]
        C[Message Enhancement]
        D[Speech Mannerisms Injection]
        E[Vocabulary Adjustments]
        F[Stylized Speech Message]
    end

    subgraph "CORE PROCESSING MODULE"
        G[TTS Provider Selection]
        H[Audio Generation]
        I[Provider Fallback Chain]
        J[Raw Audio Output]
    end

    subgraph "POST-PROCESSING MODULE"
        K[Audio Enhancement]
        L[Tempo & Speed Optimization]
        M[Equalization & Compression]
        N[Quality Standardization]
        O[Format Conversion]
    end

    subgraph "OUTPUT"
        P[Human-like Audio File]
    end

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> J
    J --> K
    K --> L
    L --> M
    M --> N
    N --> O
    O --> P

    style A fill:#e1f5fe
    style P fill:#e8f5e8
    style B fill:#fff3e0
    style C fill:#fff3e0
    style D fill:#fff3e0
    style E fill:#fff3e0
    style F fill:#fff3e0
    style G fill:#f3e5f5
    style H fill:#f3e5f5
    style I fill:#f3e5f5
    style J fill:#f3e5f5
    style K fill:#fce4ec
    style L fill:#fce4ec
    style M fill:#fce4ec
    style N fill:#fce4ec
    style O fill:#fce4ec
```

### Module Responsibilities

#### 1. Pre-Processing Module
**Purpose**: Transform raw text into speech-optimized, human-like message

**Key Functions**:
- **AudioAgent Configuration**: Fixed agent persona with name, voice, and personality traits
- **Message Enhancement**: Add natural expressions, pauses, and emotional cues
- **Speech Mannerisms Injection**: Apply Brazilian Portuguese conversational patterns via knowledge blocks
- **Vocabulary Adjustments**: Simplify technical terms and acronyms for audio consumption
- **Stylized Speech Message**: Generate final text optimized for natural speech synthesis

**Implementation Approach**:
```python
def convert_message_to_speech_message(
    audio_agent: AudioAgent,
    generation_config: GenerationConfig,
    message: str
) -> str:
    """
    Pipeline:
    1. Apply speech mannerisms via knowledge blocks
    2. Adjust vocabulary and simplify technical terms
    3. Add natural pauses and expressions
    4. Apply agent personality characteristics
    """
```

#### 2. Core Processing Module
**Purpose**: Generate raw audio from stylized text using multiple TTS providers

**Key Functions**:
- **Provider Selection**: Choose optimal TTS provider based on availability and quality
- **Audio Generation**: Convert text to speech using selected provider
- **Fallback Chain**: Automatic fallback between OpenAI → ElevenLabs → Gemini Pro → Gemini Flash
- **Raw Audio Output**: Return audio in provider-native format

**Current Implementation**: `main.py` with provider-specific modules

#### 3. Post-Processing Module
**Purpose**: Transform raw TTS output into polished, human-like audio

**Key Functions**:
- **Audio Enhancement**: Improve naturalness and clarity
- **Tempo & Speed Optimization**: Adjust speaking pace while preserving pitch
- **Equalization & Compression**: Balance frequencies and optimize dynamic range
- **Quality Standardization**: Ensure consistent output quality across providers
- **Format Conversion**: Convert to optimized OGG format

**Current Implementation**: `audio_utils.py` with acceleration support

**Planned Enhancements** (based on video insights):
```python
def enhanced_audio_processing(
    audio_data: bytes,
    processing_config: ProcessingConfig
) -> bytes:
    """
    Enhanced pipeline:
    1. Tempo adjustment for natural pacing
    2. Speed optimization without pitch distortion
    3. Frequency equalization (bass, mid, treble)
    4. Dynamic range compression
    5. Noise reduction and clarity enhancement
    6. Format optimization for delivery
    """
```

### Complete Pipeline Flow

```mermaid
graph TB
    A["Raw Message:<br/>'Preciso que você me envie seu RG'"]

    B["AudioAgent Configuration:<br/>• Name: Lia<br/>• Voice: Sulafat<br/>• Personality: Brazilian friendly assistant"]

    C["Enhanced Message:<br/>'Oi! Então, olha só... eu vou precisar<br/>de alguns documentos aqui, tá bom?'"]

    D["TTS Generation:<br/>Gemini Pro → OpenAI → ElevenLabs"]

    E["Raw Audio:<br/>MP3/PCM format from provider"]

    F["Post-Processing:<br/>• Tempo: 1.25x faster<br/>• EQ: Enhanced clarity<br/>• Compression: Dynamic range<br/>• Format: OGG 256k VBR"]

    G["Human-like Audio:<br/>Natural, conversational output"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G

    style A fill:#ffebee
    style C fill:#e8f5e8
    style G fill:#e3f2fd
```

### Key Differentiators

1. **Conversational Intelligence**: Knowledge blocks inject natural Brazilian Portuguese mannerisms
2. **Provider Resilience**: Multi-provider fallback ensures 99.9% availability
3. **Audio Quality**: Advanced post-processing creates human-like audio characteristics
4. **Consistency**: Fixed AudioAgent ensures same persona across all interactions
5. **Optimization**: Speed enhancement without quality loss

### Enhancement Roadmap

**Phase 1 (Current)**:
- ✅ Multi-provider TTS with fallback
- ✅ Basic acceleration and format conversion
- ✅ AudioAgent concept design

**Phase 2 (Planned)**:
- 🔄 Knowledge blocks integration for speech mannerisms
- 🔄 Enhanced post-processing (EQ, compression, tempo)
- 🔄 Message pre-processing pipeline

**Phase 3 (Future)**:
- 🔮 Background noise and ambience
- 🔮 Real-time audio streaming
- 🔮 Voice cloning and personalization
- 🔮 Emotional tone adaptation

## File Structure and Responsibilities

### Core Files

```
lexter_copilot/services/audio_generation/
├── main.py                    # Main entry point and fallback orchestration
├── audio_utils.py            # Centralized audio processing utilities
├── eleven_labs_audio.py      # ElevenLabs TTS provider
├── gemini_audio.py           # Gemini TTS provider
├── openai_audio.py           # OpenAI TTS provider
└── constants.py              # Shared constants and sample data
```

### Component Architecture

```mermaid
graph TB
    subgraph "Application Layer"
        A[User Application]
    end

    subgraph "Orchestration Layer"
        B[main.py]
        C[Fallback Chain Logic]
        D[Feature Flag Handler]
    end

    subgraph "Provider Layer"
        E[eleven_labs_audio.py]
        F[gemini_audio.py]
        G[openai_audio.py]
    end

    subgraph "Processing Layer"
        H[audio_utils.py]
        I[Format Converter]
        J[Acceleration Processor]
        K[Quality Standardizer]
    end

    subgraph "External APIs"
        L[ElevenLabs API]
        M[Gemini API]
        N[OpenAI API]
    end

    subgraph "Monitoring & Config"
        O[Slack Alerts]
        P[constants.py]
        Q[Feature Flags]
    end

    A --> B
    B --> C
    B --> D
    C --> E
    C --> F
    C --> G

    E --> L
    F --> M
    G --> N

    E --> H
    F --> H
    G --> H

    H --> I
    H --> J
    H --> K

    B --> O
    E --> O
    F --> O
    G --> O

    B --> P
    B --> Q
```

### File Responsibilities

#### 1. `main.py` - Orchestration Layer
- **Primary Function**: `generate_audio_with_fallback()`
- **Responsibilities**:
  - Coordinates fallback chain between providers
  - Handles feature flags for provider selection
  - Error handling and alerting
  - Returns standardized audio file paths

#### 2. `audio_utils.py` - Processing Layer
- **Primary Function**: `process_audio_with_acceleration()`
- **Responsibilities**:
  - Centralized audio format conversions
  - Acceleration processing (speed adjustment)
  - Quality standardization (OGG format output)
  - Error handling for audio processing
  - Slack alerting for failures

#### 3. Provider Files - Integration Layer
- **`eleven_labs_audio.py`**: ElevenLabs API integration
- **`gemini_audio.py`**: Gemini TTS API integration
- **`openai_audio.py`**: OpenAI TTS API integration
- **Common Responsibilities**:
  - API-specific request handling
  - Provider-specific error handling
  - Debug mode support
  - Consistent output format via `audio_utils`

#### 4. `constants.py` - Configuration Layer
- **Responsibilities**:
  - Sample text data for testing
  - Voice instructions templates
  - Shared configuration values

## System Architecture Flow

```mermaid
graph TB
    A[User Request] --> B[main.py]
    B --> C{Feature Flag<br/>Gemini Enabled?}

    C -->|Yes| D[Primary Chain:<br/>OpenAI → ElevenLabs → Gemini Pro → Gemini Flash]
    C -->|No| E[Fallback Chain:<br/>ElevenLabs → OpenAI]

    D --> F[Try OpenAI Provider]
    D --> G[Try ElevenLabs Provider]
    D --> H[Try Gemini Pro Provider]
    D --> I[Try Gemini Flash Provider]

    E --> G
    E --> F

    F --> J[openai_audio.py]
    G --> K[eleven_labs_audio.py]
    H --> L[gemini_audio.py]
    I --> L

    J --> M["OpenAI API<br/>MP3 Format"]
    K --> N["ElevenLabs API<br/>MP3 Format"]
    L --> O["Gemini API<br/>Raw Audio Format"]

    M --> P[audio_utils.py]
    N --> P
    O --> P

    P --> Q["Audio Processing Function"]
    Q --> R{Acceleration<br/>Needed?}

    R -->|Yes| S[Convert to WAV]
    R -->|No| T[Convert to OGG]

    S --> U[Apply Speed Adjustment]
    U --> V[Convert to OGG]
    T --> V
    V --> W[Standardized OGG Output]

    W --> X[Temporary File]
    X --> Y[Return Path to User]

    P --> Z[Error Handling]
    Z --> AA[Slack Alert]
    Z --> BB[Try Next Provider]
```

## Provider Integration Details

### ElevenLabs Provider
- **Input Format**: Text + Voice ID + Model
- **Output Format**: MP3 → Processed to OGG
- **Features**: Custom voices, multiple models, debug mode
- **Acceleration**: Supported via centralized processing

### Gemini Provider
- **Input Format**: Text + Instructions + Voice + Model
- **Output Format**: Raw Audio → Processed to OGG
- **Features**: Instruction-based voice styling, multiple models
- **Acceleration**: Supported via centralized processing

### OpenAI Provider
- **Input Format**: Text + Instructions + Voice + Model
- **Output Format**: MP3 → Processed to OGG
- **Features**: Voice instructions, streaming support
- **Acceleration**: Supported via centralized processing

## Audio Processing Pipeline

### 1. Raw Audio Input
Each provider returns audio in their native format:
- **ElevenLabs**: MP3 encoded audio
- **Gemini**: Raw PCM audio data (24kHz, 16-bit, mono)
- **OpenAI**: MP3 encoded audio (default)

### 2. Centralized Processing
All audio goes through `audio_utils.process_audio_with_acceleration()`:

```python
def process_audio_with_acceleration(
    audio_data: bytes,
    input_format: str,
    accelerate_ratio: Optional[float] = None
) -> bytes:
    """
    Main processing function that:
    1. Converts input format to WAV (if acceleration needed)
    2. Applies speed adjustment while preserving pitch
    3. Converts final output to OGG format
    4. Returns standardized OGG bytes
    """
```

### 3. Quality Standards
- **Output Format**: OGG with libvorbis codec
- **Bitrate**: 256k VBR (Variable Bit Rate)
- **Quality Level**: 8 (highest VBR quality)
- **Sample Rate**: 44.1kHz
- **Acceleration**: Uses pitch-preserving speedup

## Usage Examples

### Basic Usage
```python
from lexter_copilot.services.audio_generation.main import generate_audio_with_fallback

# Generate audio with default settings
audio_path = generate_audio_with_fallback(
    message_str="Hello, this is a test message.",
    instructions="You are a helpful assistant.",
    accelerate_ratio=1.1  # 10% faster
)
```

### Provider-Specific Usage
```python
# ElevenLabs
from lexter_copilot.services.audio_generation.eleven_labs_audio import generate_audio_eleven_labs

audio_bytes = generate_audio_eleven_labs(
    message_str="Hello world",
    voice_id=ElevenLabsVoice.CASUAL_AGENT_FEMALE,
    accelerate_ratio=1.2
)

# Gemini
from lexter_copilot.services.audio_generation.gemini_audio import generate_audio_gemini

audio_bytes = generate_audio_gemini(
    message_str="Hello world",
    voice_name=GeminiVoice.KORE,
    instructions="Speak in a friendly tone"
)

# OpenAI
from lexter_copilot.services.audio_generation.openai_audio import generate_openai_audio

audio_bytes = generate_openai_audio(
    input_text="Hello world",
    voice=OpenAIVoice.NOVA,
    instructions="You are a helpful assistant"
)
```

## Error Handling and Monitoring

### Fallback Strategy
1. **Primary Provider**: Attempts first provider in chain
2. **Fallback Providers**: If primary fails, tries next in sequence
3. **Final Fallback**: If all providers fail, raises exception
4. **Alerting**: Slack notifications for all failures

### Error Types
- **API Errors**: Network issues, authentication problems
- **Audio Processing Errors**: Format conversion failures
- **Acceleration Errors**: Speed adjustment failures

## Configuration

### Feature Flags
- `GEMINI_AUDIO_GENERATION`: Enables/disables Gemini providers in fallback chain

### Provider Priority
```python
# When Gemini enabled:
chain = [OpenAI, ElevenLabs, Gemini Pro, Gemini Flash]

# When Gemini disabled:
chain = [ElevenLabs, OpenAI]
```

## Testing

### Unit Tests
Each provider can be tested independently:
```bash
# Test individual providers
python -m lexter_copilot.services.audio_generation.eleven_labs_audio
python -m lexter_copilot.services.audio_generation.gemini_audio
python -m lexter_copilot.services.audio_generation.openai_audio

# Test main function
python -m lexter_copilot.services.audio_generation.main
```

### Debug Mode
Enable debug mode to save audio files for analysis:
```python
audio_bytes = generate_audio_eleven_labs(
    message_str="Test message",
    debug_mode=True  # Saves files to data/ directory
)
```

## Performance Characteristics

### Typical Processing Times
- **OpenAI**: ~2-3 seconds for short messages
- **ElevenLabs**: ~10-15 seconds for short messages
- **Gemini**: ~5-8 seconds for short messages

### Output Quality
- **File Size**: ~30-50KB for short messages (with acceleration)
- **Quality**: High fidelity with 256k VBR OGG encoding
- **Acceleration**: Minimal quality loss with pitch preservation

## Future Improvements

1. **Caching**: Implement audio caching for repeated requests
2. **Streaming**: Support for real-time audio streaming
3. **Voice Cloning**: Integration with voice cloning services
4. **Quality Metrics**: Automatic quality assessment
5. **Batch Processing**: Support for bulk audio generation
6. **Format Options**: Support for additional output formats
