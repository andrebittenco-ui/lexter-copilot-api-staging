"""
Chirp3 Service - Google Cloud Text-to-Speech with Chirp 3 HD voices

This package provides a complete Chirp3 audio generation service that combines:
- Advanced message transformation for optimal speech synthesis
- High-quality audio generation using Chirp 3 HD voices
- Voice selection and configuration management
"""

from lexter_copilot.services.chirp3.agents import audio_generation_agent
from lexter_copilot.services.chirp3.schemas import Chirp3Voice
from lexter_copilot.services.chirp3.service import generate_audio_chirp3

__all__ = [
    "generate_audio_chirp3",
    "Chirp3Voice",
    "audio_generation_agent",
]
