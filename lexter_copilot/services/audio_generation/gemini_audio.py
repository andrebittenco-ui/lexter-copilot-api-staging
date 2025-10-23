from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Union

from google.genai import types
from google.genai.types import GenerateContentConfig

from lexter_copilot.audio_utils import process_audio_with_acceleration
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import google_client
from lexter_copilot.external_services.feature_flags import USE_AUDIO_ACCELERATION
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool

DEBUG_DATA_DIR = Path("data")


class GeminiModel(Enum):
    GEMINI_2_5_PRO_PREVIEW_TTS = "gemini-2.5-pro-preview-tts"
    GEMINI_2_5_FLASH_PREVIEW_TTS = "gemini-2.5-flash-preview-tts"


class GeminiVoice(Enum):
    # Top Male Voices
    CHARON = "Charon"  # Male, Informative - Top Choice
    PUCK = "Puck"  # Male, Upbeat - Top Choice

    # Top Female Voices
    ZEPHYR = "Zephyr"  # Female, Bright - Top Choice
    KORE = "Kore"  # Female, Firm - Top Choice

    # Other Male Voices
    FENRIR = "Fenrir"  # Male, Excitable
    ORUS = "Orus"  # Male, Firm
    IAPETUS = "Iapetus"  # Male, Clear
    ALGENIB = "Algenib"  # Male, Gravelly
    ALNILAM = "Alnilam"  # Male, Firm
    GACRUX = "Gacrux"  # Male, Mature
    ZUBENELGENUBI = "Zubenelgenubi"  # Male, Casual
    SADALTAGER = "Sadaltager"  # Male, Knowledgeable

    # Other Female Voices
    LEDA = "Leda"  # Female, Youthful
    AOEDE = "Aoede"  # Female, Breezy
    CALLIRRHOE = "Callirrhoe"  # Female, Easy-going
    AUTONOE = "Autonoe"  # Female, Bright
    ENCEDUS = "Enceladus"  # Female, Breathy
    UMBRIEL = "Umbriel"  # Female, Easy-going
    ALGIEBA = "Algieba"  # Female, Smooth
    DESPINA = "Despina"  # Female, Smooth
    ERINOME = "Erinome"  # Female, Clear
    RASALGETHI = "Rasalgethi"  # Female, Informative
    LAOMEDEIA = "Laomedeia"  # Female, Upbeat
    ACHERNAR = "Achernar"  # Female, Soft
    SCHEDAR = "Schedar"  # Female, Even
    PULCHERRIMA = "Pulcherrima"  # Female, Forward
    ACHIRD = "Achird"  # Female, Friendly
    VINDEMIATRIX = "Vindemiatrix"  # Female, Gentle
    SADACHBIA = "Sadachbia"  # Female, Lively
    SULAFAT = "Sulafat"  # Female, Warm


def _prepare_prompt(message_str: str, instructions: Optional[str] = None) -> str:
    """Prepare the prompt by combining instructions with the message."""
    if instructions:
        return f"{instructions}\n\n{message_str}"
    return message_str


def _make_gemini_request(
    prompt: str,
    voice_name: Union[str, GeminiVoice],
    model: GeminiModel,
):
    """Make the request to Gemini API for audio generation."""
    return google_client.models.generate_content(
        model=model.value,
        contents=prompt,
        config=GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice_name.value if isinstance(voice_name, GeminiVoice) else voice_name
                    ),
                ),
            ),
        ),
    )


def _validate_and_extract_audio_data(response) -> bytes:
    """Validate response structure and extract audio data."""
    if (
        not response.candidates
        or not response.candidates[0].content
        or not response.candidates[0].content.parts
        or not response.candidates[0].content.parts[0].inline_data
    ):
        raise Exception("Invalid response structure from Gemini API")

    audio_data = response.candidates[0].content.parts[0].inline_data.data
    if not audio_data:
        raise Exception("No audio data received from Gemini API")

    return audio_data


def _prepare_debug_directory() -> Path:
    """Create and return the debug data directory."""
    DEBUG_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DEBUG_DATA_DIR


def _generate_debug_filename(
    voice_name: Union[str, GeminiVoice],
    model: GeminiModel,
    file_type: str,
    accelerate_ratio: Optional[float] = None,
) -> str:
    """Generate a debug filename with timestamp and audio parameters."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    voice_filename = voice_name.value if isinstance(voice_name, GeminiVoice) else voice_name

    base_name = f"gemini_audio_{voice_filename}_{model.value}_{timestamp}"

    if accelerate_ratio and accelerate_ratio != 1.0:
        base_name += f"_accelerated_{accelerate_ratio}"
    else:
        base_name += "_original"

    return f"{base_name}.{file_type}"


def _save_debug_file(audio_data: bytes, filename: str) -> None:
    """Save audio data to debug file."""
    debug_dir = _prepare_debug_directory()
    file_path = debug_dir / filename

    with open(file_path, "wb") as f:
        f.write(audio_data)

    logger.info(f"Debug file saved: {file_path}")


def _handle_debug_mode(
    audio_bytes: bytes,
    voice_name: Union[str, GeminiVoice],
    model: GeminiModel,
    accelerate_ratio: Optional[float] = None,
    is_accelerated: bool = False,
    is_original_raw: bool = False,
) -> None:
    """Handle debug mode file saving."""
    if is_original_raw:
        # Save original raw audio data
        original_filename = _generate_debug_filename(voice_name, model, "raw")
        _save_debug_file(audio_bytes, original_filename)
    elif not is_accelerated:
        # Save converted WAV file (after conversion, no acceleration)
        wav_filename = _generate_debug_filename(voice_name, model, "wav")
        _save_debug_file(audio_bytes, wav_filename)
    else:
        # Save accelerated file (WAV format after acceleration)
        accelerated_filename = _generate_debug_filename(voice_name, model, "wav", accelerate_ratio)
        _save_debug_file(audio_bytes, accelerated_filename)


def generate_audio_gemini(
    message_str: str,
    instructions: Optional[str] = None,
    voice_name: Union[str, GeminiVoice] = GeminiVoice.KORE,
    model: GeminiModel = GeminiModel.GEMINI_2_5_PRO_PREVIEW_TTS,
    accelerate_ratio: Optional[float] = 1.1,
    debug_mode: bool = False,
) -> bytes:
    """Generate audio using Gemini 2.5 Pro TTS API.

    Args:
        message_str: Text to convert to audio.
        instructions: Style instructions for the voice.
        voice_name: Voice name to use.
        model: Model to use.
        accelerate_ratio: Speed multiplier for audio acceleration (e.g., 1.25 for 25% faster).
        debug_mode: Whether to save the audio files to the data directory.

    Returns:
        Audio file bytes in WAV format.
    """
    try:
        logger.info(f"Generating audio with Gemini for message length {len(message_str)} chars using voice {voice_name}")
        prompt = _prepare_prompt(message_str, instructions)
        logger.info(f"Prepared prompt with length {len(prompt)} chars")

        response = _make_gemini_request(prompt, voice_name, model)
        logger.info("Received response from Gemini API")

        audio_data = _validate_and_extract_audio_data(response)
        logger.info(f"Extracted {len(audio_data)} bytes of raw audio data")

        # Save original raw audio in debug mode
        if debug_mode:
            _handle_debug_mode(audio_data, voice_name, model, is_original_raw=True)

        # Use centralized audio processing for consistent output format
        if get_feature_flag_bool(USE_AUDIO_ACCELERATION):
            processed_audio = process_audio_with_acceleration(
                audio_data=audio_data, input_format="raw", accelerate_ratio=accelerate_ratio  # Gemini returns raw audio data
            )
        else:
            processed_audio = audio_data

        # Save processed audio in debug mode
        if debug_mode:
            is_accelerated = bool(accelerate_ratio and accelerate_ratio != 1.0)
            _handle_debug_mode(processed_audio, voice_name, model, accelerate_ratio, is_accelerated=is_accelerated)

        logger.info(f"Successfully generated {len(processed_audio)} bytes of audio")
        return processed_audio

    except Exception as e:
        logger.error(f"Error generating Gemini audio: {str(e)}")
        raise Exception(f"Erro na geração de áudio Gemini: {str(e)}")


if __name__ == "__main__":
    from pathlib import Path

    from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import laas_client, laas_documents_pipeline_client
    from lexter_copilot.external_services.laas_core.schemas import conversations as conv_schemas
    from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
    from lexter_copilot.services.audio_generation.constants import CASUAL_AGENT_INSTRUCTIONS, SAMPLES

    claim_id = "684307550dfad8c3d22f4414"  # Test claim ID
    agent_name = "TestAgent"
    message_str = SAMPLES["pedido_docs_ssml"]

    # Generate audio
    wav_audio_bytes = generate_audio_gemini(
        message_str=message_str,
        instructions=CASUAL_AGENT_INSTRUCTIONS,
        voice_name=GeminiVoice.ZEPHYR,
        model=GeminiModel.GEMINI_2_5_FLASH_PREVIEW_TTS,
        accelerate_ratio=1.15,
        debug_mode=True,
    )

    # Save to temp file
    temp_audio_path = Path("temp_audio.wav")
    with open(temp_audio_path, "wb") as f:
        f.write(wav_audio_bytes)

    audio_doc = laas_documents_pipeline_client.upload_document(
        fpath=temp_audio_path,
        body_in=UploadDocument(
            partner_id=claim_id,
            user_id="audio_agent",
            skip_processing=True,
        ),
    )

    logger.info("Sending audio message")
    laas_client.send_message(
        claim_id=claim_id,
        body="Gemini",
        type=conv_schemas.MessageType.AUDIO,
        document_id=audio_doc["document_id"],
        agent_name=agent_name,
    )

    document = laas_documents_pipeline_client.get_document(audio_doc["document_id"])
    logger.info(f"Document: {document}")
