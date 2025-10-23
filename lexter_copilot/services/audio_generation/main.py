import tempfile
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from lexter_copilot.audio_utils import send_audio_generation_alert, send_complete_audio_generation_failure_alert
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.services.audio_generation.constants import CASUAL_AGENT_INSTRUCTIONS
from lexter_copilot.services.audio_generation.eleven_labs_audio import ElevenLabsModel, ElevenLabsVoice, generate_audio_eleven_labs
from lexter_copilot.services.audio_generation.gemini_audio import GeminiModel, GeminiVoice, generate_audio_gemini
from lexter_copilot.services.audio_generation.openai_audio import OpenAIModel, OpenAIVoice, generate_openai_audio
from lexter_copilot.services.chirp3.logic import generate_audio_from_text

# Default voices for each provider
DEFAULT_ELEVEN_LABS_VOICE = ElevenLabsVoice.CASUAL_AGENT_FEMALE
DEFAULT_ELEVEN_LABS_MODEL = ElevenLabsModel.ELEVEN_TURBO_V2_5
DEFAULT_GEMINI_VOICE = GeminiVoice.KORE
DEFAULT_GEMINI_MODEL = GeminiModel.GEMINI_2_5_FLASH_PREVIEW_TTS
DEFAULT_OPENAI_VOICE = OpenAIVoice.NOVA
DEFAULT_OPENAI_MODEL = OpenAIModel.GPT_4O_MINI_TTS


def _handle_generation_error(error: Exception, provider_name: str, message_preview: str, accelerate_ratio: Optional[float], model_name: str) -> None:
    """Handle audio generation errors with logging and alerting."""
    logger.error(f"{provider_name} audio generation failed: {str(error)}")
    send_audio_generation_alert(
        error_type=provider_name,
        error_message=str(error),
        message_preview=message_preview,
        accelerate_ratio=accelerate_ratio,
        model_attempted=model_name,
    )


def _try_gemini_pro(message_str: str, instructions: Optional[str], accelerate_ratio: Optional[float], message_preview: str) -> Optional[bytes]:
    """Attempt audio generation with Gemini Pro."""
    try:
        logger.info(f"Attempting audio generation with Gemini Pro using voice {DEFAULT_GEMINI_VOICE.value}")
        audio_bytes = generate_audio_gemini(
            message_str=message_str,
            instructions=instructions,
            voice_name=DEFAULT_GEMINI_VOICE,
            model=DEFAULT_GEMINI_MODEL,
            accelerate_ratio=accelerate_ratio,
        )
        logger.info("Successfully generated audio with Gemini Pro")
        return audio_bytes
    except Exception as e:
        _handle_generation_error(e, "Gemini Pro", message_preview, accelerate_ratio, GeminiModel.GEMINI_2_5_PRO_PREVIEW_TTS.value)
        return None


def _try_gemini_flash(message_str: str, instructions: Optional[str], accelerate_ratio: Optional[float], message_preview: str) -> Optional[bytes]:
    """Attempt audio generation with Gemini Flash."""
    try:
        logger.info(f"Attempting audio generation with Gemini Flash using voice {DEFAULT_GEMINI_VOICE.value}")
        audio_bytes = generate_audio_gemini(
            message_str=message_str,
            instructions=instructions,
            voice_name=DEFAULT_GEMINI_VOICE,
            model=GeminiModel.GEMINI_2_5_FLASH_PREVIEW_TTS,
            accelerate_ratio=accelerate_ratio,
        )
        logger.info("Successfully generated audio with Gemini Flash")
        return audio_bytes
    except Exception as e:
        _handle_generation_error(e, "Gemini Flash", message_preview, accelerate_ratio, GeminiModel.GEMINI_2_5_FLASH_PREVIEW_TTS.value)
        return None


def _try_eleven_labs(message_str: str, accelerate_ratio: Optional[float], message_preview: str) -> Optional[bytes]:
    """Attempt audio generation with ElevenLabs."""
    try:
        logger.info(f"Attempting audio generation with ElevenLabs using voice {DEFAULT_ELEVEN_LABS_VOICE.value}")
        audio_bytes = generate_audio_eleven_labs(
            message_str=message_str,
            voice_id=DEFAULT_ELEVEN_LABS_VOICE,
            model=DEFAULT_ELEVEN_LABS_MODEL,
            accelerate_ratio=accelerate_ratio,
        )
        logger.info("Successfully generated audio with ElevenLabs")
        return audio_bytes
    except Exception as e:
        _handle_generation_error(e, "ElevenLabs", message_preview, accelerate_ratio, DEFAULT_ELEVEN_LABS_MODEL.value)
        return None


def _try_openai(message_str: str, instructions: Optional[str], accelerate_ratio: Optional[float], message_preview: str) -> Optional[bytes]:
    """Attempt audio generation with OpenAI."""
    try:
        logger.info(f"Attempting audio generation with OpenAI using voice {DEFAULT_OPENAI_VOICE.value}")
        audio_bytes = generate_openai_audio(
            input_text=message_str,
            instructions=instructions or "",
            voice=DEFAULT_OPENAI_VOICE,
            model=DEFAULT_OPENAI_MODEL,
            accelerate_ratio=accelerate_ratio,
        )
        logger.info("Successfully generated audio with OpenAI")
        return audio_bytes
    except Exception as e:
        _handle_generation_error(e, "OpenAI (Final Fallback)", message_preview, accelerate_ratio, "OpenAI TTS")
        return None


def _try_chirp3(
    message_str: str,
    accelerate_ratio: Optional[float],
    message_preview: str,
    header_args: Optional[HeaderArgs] = None,
) -> Optional[bytes]:
    """Attempt audio generation with Chirp3."""
    try:
        logger.info("Attempting audio generation with Chirp3 using logic service")

        # Generate audio using the Chirp3 logic service
        audio_bytes = generate_audio_from_text(
            input_text=message_str,
            partner_id=None,  # Not available in this context
            claim_id=None,  # Not available in this context
            header_args=header_args,
        )

        if audio_bytes is None:
            logger.error("Chirp3 logic service returned None")
            return None

        logger.info("Successfully generated audio with Chirp3")
        return audio_bytes

    except Exception as e:
        _handle_generation_error(e, "Chirp3", message_preview, accelerate_ratio, "Chirp3 HD")
        return None


def _get_provider_chain(
    message_str: str,
    instructions: Optional[str],
    accelerate_ratio: Optional[float],
    message_preview: str,
    provider: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> List[Tuple[str, Callable[[], Optional[bytes]]]]:
    """Get audio provider chain based on feature flags.

    Args:
        message_str: Text message to convert to audio
        instructions: Style instructions for the voice
        accelerate_ratio: Speed multiplier for audio acceleration
        message_preview: Preview of message for logging
        provider: Optional specific provider to use. If specified, only that provider will be returned.

    Returns:
        List of tuples containing (provider_name, provider_function)
    """
    args = (message_str, instructions, accelerate_ratio, message_preview)

    # If a specific provider is requested, return only that provider
    if provider:
        provider_lower = provider.lower()
        logger.info(f"Using specific provider: {provider}")

        if provider_lower == "chirp3":
            return [("Chirp3", lambda: _try_chirp3(message_str, accelerate_ratio, message_preview, header_args))]
        elif provider_lower == "elevenlabs":
            return [("ElevenLabs", lambda: _try_eleven_labs(message_str, accelerate_ratio, message_preview))]
        elif provider_lower == "gemini_pro":
            return [("Gemini Pro", lambda: _try_gemini_pro(*args))]
        elif provider_lower == "gemini_flash":
            return [("Gemini Flash", lambda: _try_gemini_flash(*args))]
        elif provider_lower == "openai":
            return [("OpenAI", lambda: _try_openai(*args))]
        else:
            raise ValueError(f"Unknown provider: {provider}. Available providers: chirp3, elevenlabs, gemini_pro, gemini_flash, openai")

    # Default behavior: build provider chain based on feature flags
    provider_chain = []

    # Check Chirp3 feature flag
    if get_feature_flag_bool(feature_flags.CHIRP3_AUDIO_GENERATION):
        logger.info("Chirp3 audio generation enabled via feature flag")
        provider_chain.append(("Chirp3", lambda: _try_chirp3(message_str, accelerate_ratio, message_preview, header_args)))

    # Check ElevenLabs feature flag
    if get_feature_flag_bool(feature_flags.ELEVEN_LABS_AUDIO_GENERATION):
        logger.info("ElevenLabs audio generation enabled via feature flag")
        provider_chain.append(("ElevenLabs", lambda: _try_eleven_labs(message_str, accelerate_ratio, message_preview)))

    # Check Gemini feature flag
    if get_feature_flag_bool(feature_flags.GEMINI_AUDIO_GENERATION):
        logger.info("Gemini audio generation enabled via feature flag")
        provider_chain.extend(
            [
                ("Gemini Pro", lambda: _try_gemini_pro(*args)),
                ("Gemini Flash", lambda: _try_gemini_flash(*args)),
            ]
        )

    # Always include OpenAI as final fallback
    provider_chain.append(("OpenAI", lambda: _try_openai(*args)))

    return provider_chain


def generate_audio_with_fallback(
    message_str: str,
    instructions: Optional[str] = None,
    accelerate_ratio: Optional[float] = None,
    provider: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> Path:
    """Generate audio using fallback strategy.

    Args:
        message_str: Text message to convert to audio
        instructions: Style instructions for the voice
        accelerate_ratio: Speed multiplier for audio acceleration (defaults to 1.1)
        provider: Optional specific provider to use (chirp3, elevenlabs, gemini_pro, gemini_flash, openai).
                 If specified, only that provider will be tried. Useful for debugging.

    Returns:
        Path to the generated audio file

    Raises:
        Exception: If all audio generation methods fail
    """
    message_preview = message_str[:100] + "..." if len(message_str) > 100 else message_str

    # Get the provider chain based on feature flags and optional specific provider
    provider_chain = _get_provider_chain(message_str, instructions, accelerate_ratio, message_preview, provider, header_args)

    # Track providers attempted for alerting
    providers_attempted = []
    last_error = None

    # Try each provider in sequence until one succeeds
    for provider_name, provider_func in provider_chain:
        logger.info(f"Trying provider: {provider_name}")
        try:
            audio_bytes = provider_func()
            if audio_bytes is not None:
                # Save audio content to temporary file
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                    temp_file.write(audio_bytes)
                    return Path(temp_file.name)
        except Exception as e:
            # Track the error and provider for alerting
            last_error = str(e)
            providers_attempted.append(provider_name)
            logger.error(f"Error with provider {provider_name}: {e}")

    # If we get here, all providers failed - send complete failure alert
    send_complete_audio_generation_failure_alert(
        message_preview=message_preview,
        accelerate_ratio=accelerate_ratio,
        providers_attempted=providers_attempted,
        last_error=last_error or "Unknown error",
    )

    raise Exception("All audio generation methods failed")


if __name__ == "__main__":
    from lexter_copilot.services.audio_generation.constants import SAMPLE_PEDIDO_DOCS

    header_args = HeaderArgs()
    # Example usage with feature flag context
    print("=== Testing audio generation with fallback strategy ===")
    audio_path = generate_audio_with_fallback(
        message_str=SAMPLE_PEDIDO_DOCS,
        instructions=CASUAL_AGENT_INSTRUCTIONS,
        accelerate_ratio=1.1,
        header_args=header_args,
    )
    print(f"Generated audio (fallback): {audio_path}")

    # Example usage with specific provider for debugging
    print("\n=== Testing audio generation with specific providers ===")

    # Test with Chirp3
    try:
        print("Testing Chirp3 provider...")
        audio_path_chirp3 = generate_audio_with_fallback(
            message_str="Esta é uma mensagem de teste usando especificamente o provider Chirp3.",
            instructions=CASUAL_AGENT_INSTRUCTIONS,
            accelerate_ratio=1.1,
            provider="chirp3",
            header_args=header_args,
        )
        print(f"Generated audio (Chirp3): {audio_path_chirp3}")
    except Exception as e:
        print(f"Chirp3 failed: {e}")

    # Test with OpenAI
    try:
        print("Testing OpenAI provider...")
        audio_path_openai = generate_audio_with_fallback(
            message_str="Esta é uma mensagem de teste usando especificamente o provider OpenAI.",
            instructions=CASUAL_AGENT_INSTRUCTIONS,
            accelerate_ratio=1.1,
            provider="openai",
            header_args=header_args,
        )
        print(f"Generated audio (OpenAI): {audio_path_openai}")
    except Exception as e:
        print(f"OpenAI failed: {e}")

    print("\n=== Audio generation tests completed ===")
