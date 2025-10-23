"""
Schemas and configurations for Chirp3 audio generation service.

This module contains all schemas, enums, and configuration classes for the Chirp3 service,
including voice configurations, tool schemas, and utility functions.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Chirp3Voice(Enum):
    """Available Chirp 3 HD voices optimized for Brazilian Portuguese"""

    # Female voices
    KORE = "pt-BR-Chirp3-HD-Kore"  # Conversational, warm
    ZEPHYR = "pt-BR-Chirp3-HD-Zephyr"  # Friendly, approachable
    LEDA = "pt-BR-Chirp3-HD-Leda"  # Professional, clear
    AOEDE = "pt-BR-Chirp3-HD-Aoede"  # Soft, gentle
    DESPINA = "pt-BR-Chirp3-HD-Despina"  # Energetic, vibrant
    GACRUX = "pt-BR-Chirp3-HD-Gacrux"  # Mature, authoritative

    # Male voices
    CHARON = "pt-BR-Chirp3-HD-Charon"  # Deep, professional
    PUCK = "pt-BR-Chirp3-HD-Puck"  # Casual, friendly
    ENCELADUS = "pt-BR-Chirp3-HD-Enceladus"  # Warm, conversational
    IAPETUS = "pt-BR-Chirp3-HD-Iapetus"  # Authoritative, confident
    FENRIR = "pt-BR-Chirp3-HD-Fenrir"  # Dynamic, engaging
    UMBRIEL = "pt-BR-Chirp3-HD-Umbriel"  # Calm, reassuring


class Chirp3PauseTags(Enum):
    """Official Chirp3 pause control tags for markup input"""

    PAUSE = "[pause]"  # Natural pause
    PAUSE_SHORT = "[pause short]"  # Short pause
    PAUSE_LONG = "[pause long]"  # Long pause

    @classmethod
    def get_all_tags(cls) -> list[str]:
        """Get all pause tags as list of strings"""
        return [tag.value for tag in cls]

    @classmethod
    def is_pause_tag_present(cls, text: str) -> bool:
        """Check if any official pause tag is present in text"""
        return any(tag.value in text.lower() for tag in cls)


# Tool Schemas


class GenerateAudioInput(BaseModel, extra="allow"):
    """Schema for audio generation tool input."""

    text: str = Field(description="Texto otimizado para síntese de voz com elementos naturais e tags de pausa [pause], [pause short], [pause long]")


class AudioGenerationResult(BaseModel):
    """Result of audio generation operation."""

    success: bool = Field(description="Whether the generation was successful")
    message: str = Field(description="Message about the operation result")
    audio_bytes: Optional[bytes] = Field(default=None, description="Generated audio bytes")
    audio_bytes_length: int = Field(default=0, description="Size of generated audio in bytes")
    error_details: str = Field(default="", description="Error details, if any")
