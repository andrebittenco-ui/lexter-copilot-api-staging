from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Union

from lexter_copilot.audio_utils import process_audio_with_acceleration
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import eleven_labs_client
from lexter_copilot.external_services.feature_flags import USE_AUDIO_ACCELERATION
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool

DEBUG_DATA_DIR = Path("data/eleven_labs_audio")


class ElevenLabsModel(Enum):
    ELEVEN_MULTILINGUAL_V2 = "eleven_multilingual_v2"
    ELEVEN_TURBO_V2_5 = "eleven_turbo_v2_5"
    ELEVEN_TURBO_V2 = "eleven_turbo_v2"
    ELEVEN_MONOLINGUAL_V1 = "eleven_monolingual_v1"


class ElevenLabsVoice(Enum):
    # Custom voices
    CASUAL_AGENT_FEMALE = "XkdANKsqI6itArkSXYqy"

    # Popular English voices
    RACHEL = "21m00Tcm4TlvDq8ikWAM"  # Female, Calm
    DREW = "29vD33N1CtxCmqQRPOHJ"  # Male, Well-rounded
    CLYDE = "2EiwWnXFnvU5JabPnv8n"  # Male, War veteran
    PAUL = "5Q0t7uMcjvnagumLfvZi"  # Male, Authoritative
    DOMI = "AZnzlk1XvdvUeBnXmlld"  # Female, Strong
    DAVE = "CYw3kZ02Hs0563khs1Fj"  # Male, Conversational
    DANIEL = "onwK4e9ZLuTAKqWW03F9"  # Male, Authoritative
    BILL = "pqHfZKP75CvOlQylNhV4"  # Male, Conversational
    JESSIE = "t0jbNlBVZ17f02VDIeMI"  # Male, Excited
    SAM = "yoZ06aMxZJJ28mfd3POQ"  # Male, Friendly

    # Other popular voices
    ANTONI = "ErXwobaYiN019PkySvjV"  # Male, Well-rounded
    ARNOLD = "VR6AewLTigWG4xSOukaG"  # Male, Crisp
    JOSH = "TxGEqnHWrfWFTfGW9XjX"  # Male, Conversational
    BELLA = "EXAVITQu4vr4xnSDxMaL"  # Female, Warm
    ELLI = "MF3mGyEYCl7XYWbV9V6O"  # Female, Conversational
    GIGI = "jBpfuIE2acCO8z3wKNLl"  # Female, Friendly
    FREYA = "jsCqWAovK2LkecY7zXl4"  # Female, Warm
    GRACE = "oWAxZDx7w5VEj9dCyTzz"  # Female, Conversational
    MATILDA = "XrExE9yKIg1WjnnlVkGX"  # Female, Friendly


class ElevenLabsOutputFormat(Enum):
    MP3_44100_128 = "mp3_44100_128"
    MP3_44100_192 = "mp3_44100_192"
    PCM_16000 = "pcm_16000"
    PCM_22050 = "pcm_22050"
    PCM_24000 = "pcm_24000"
    PCM_44100 = "pcm_44100"
    ULAW_8000 = "ulaw_8000"


def _make_eleven_labs_request(
    message_str: str,
    voice_id: Union[str, ElevenLabsVoice],
    model: ElevenLabsModel,
    output_format: ElevenLabsOutputFormat = ElevenLabsOutputFormat.MP3_44100_128,
):
    """Make the request to ElevenLabs API for audio generation."""
    voice_id_str = voice_id.value if isinstance(voice_id, ElevenLabsVoice) else voice_id

    return eleven_labs_client.text_to_speech.convert(
        text=message_str,
        voice_id=voice_id_str,
        model_id=model.value,
        output_format=output_format.value,
    )


def _validate_and_extract_audio_data(audio_generator) -> bytes:
    """Validate response and extract audio data from generator."""
    try:
        # Collect all audio bytes from the generator
        audio_bytes = b""
        for chunk in audio_generator:
            audio_bytes += chunk

        if not audio_bytes:
            raise Exception("No audio data received from ElevenLabs API")

        return audio_bytes
    except Exception as e:
        raise Exception(f"Error processing audio data: {str(e)}")


def _prepare_debug_directory() -> Path:
    """Create and return the debug data directory."""
    DEBUG_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DEBUG_DATA_DIR


def _generate_debug_filename(
    voice_id: Union[str, ElevenLabsVoice],
    model: ElevenLabsModel,
    file_type: str,
    accelerate_ratio: Optional[float] = None,
) -> str:
    """Generate a debug filename with timestamp and audio parameters."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    voice_filename = voice_id.name if isinstance(voice_id, ElevenLabsVoice) else voice_id

    base_name = f"{voice_filename}_{model.value}_{timestamp}"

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
    voice_id: Union[str, ElevenLabsVoice],
    model: ElevenLabsModel,
    accelerate_ratio: Optional[float] = None,
    is_accelerated: bool = False,
    is_original_mp3: bool = False,
) -> None:
    """Handle debug mode file saving."""
    if is_original_mp3:
        # Save original MP3 file (before conversion)
        original_filename = _generate_debug_filename(voice_id, model, "mp3")
        _save_debug_file(audio_bytes, original_filename)
    elif not is_accelerated:
        # Save converted WAV file (after conversion, no acceleration)
        wav_filename = _generate_debug_filename(voice_id, model, "wav")
        _save_debug_file(audio_bytes, wav_filename)
    else:
        # Save accelerated file (WAV format after acceleration)
        accelerated_filename = _generate_debug_filename(voice_id, model, "wav", accelerate_ratio)
        _save_debug_file(audio_bytes, accelerated_filename)


def generate_audio_eleven_labs(
    message_str: str,
    voice_id: Union[str, ElevenLabsVoice],
    model: ElevenLabsModel,
    output_format: ElevenLabsOutputFormat = ElevenLabsOutputFormat.MP3_44100_128,
    accelerate_ratio: Optional[float] = 1.1,
    debug_mode: bool = False,
) -> bytes:
    """Generate audio using ElevenLabs TTS API.

    Args:
        message_str: Text to convert to audio.
        voice_id: Voice ID to use.
        model: Model to use.
        output_format: Output format for the audio.
        accelerate_ratio: Speed multiplier for audio acceleration (e.g., 1.25 for 25% faster).
        debug_mode: Whether to save the audio files to the data directory.

    Returns:
        Audio file bytes in WAV format.
    """
    try:
        voice_display = voice_id.value if isinstance(voice_id, ElevenLabsVoice) else voice_id
        logger.info(f"Generating audio with ElevenLabs for message length {len(message_str)} chars using voice {voice_display}")

        audio_generator = _make_eleven_labs_request(message_str, voice_id, model, output_format)
        logger.info("Received response from ElevenLabs API")

        audio_data = _validate_and_extract_audio_data(audio_generator)
        logger.info(f"Extracted {len(audio_data)} bytes of audio data")

        # Save original MP3 audio in debug mode
        if debug_mode:
            _handle_debug_mode(audio_data, voice_id, model, is_original_mp3=True)

        # Use centralized audio processing for consistent output format
        if get_feature_flag_bool(USE_AUDIO_ACCELERATION):
            processed_audio = process_audio_with_acceleration(audio_data=audio_data, input_format="mp3", accelerate_ratio=accelerate_ratio)
        else:
            processed_audio = audio_data

        # Save processed audio in debug mode
        if debug_mode:
            is_accelerated = bool(accelerate_ratio and accelerate_ratio != 1.0)
            _handle_debug_mode(processed_audio, voice_id, model, accelerate_ratio, is_accelerated=is_accelerated)

        logger.info(f"Successfully generated {len(processed_audio)} bytes of audio")
        return processed_audio

    except Exception as e:
        logger.error(f"Error generating ElevenLabs audio: {str(e)}")
        raise Exception(f"Erro na geração de áudio ElevenLabs: {str(e)}")


if __name__ == "__main__":
    from pathlib import Path

    from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import laas_client, laas_documents_pipeline_client
    from lexter_copilot.external_services.laas_core.schemas import conversations as conv_schemas
    from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
    from lexter_copilot.services.audio_generation.constants import SAMPLES

    claim_id = "684307550dfad8c3d22f4414"  # Test claim ID
    agent_name = "TestAgent"
    message_str = SAMPLES["pedido_docs_ssml"]

    # Generate audio
    wav_audio_bytes = generate_audio_eleven_labs(
        message_str=message_str,
        voice_id=ElevenLabsVoice.CASUAL_AGENT_FEMALE,
        model=ElevenLabsModel.ELEVEN_TURBO_V2_5,
        output_format=ElevenLabsOutputFormat.MP3_44100_128,
        accelerate_ratio=1.1,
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
        body="ElevenLabs",
        type=conv_schemas.MessageType.AUDIO,
        document_id=audio_doc["document_id"],
        agent_name=agent_name,
    )

    document = laas_documents_pipeline_client.get_document(audio_doc["document_id"])
    logger.info(f"Document: {document}")
