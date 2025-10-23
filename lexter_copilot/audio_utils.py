import io
import tempfile
import wave
from pathlib import Path
from typing import Optional

from pydub import AudioSegment
from pydub.effects import normalize

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.simple_utils import flatten_multiline_text

# Audio format constants for Gemini
AUDIO_CHANNELS = 1  # Mono audio (single channel)
AUDIO_SAMPLE_WIDTH = 2  # 16-bit audio (2 bytes per sample)
AUDIO_FRAME_RATE = 24000  # 24kHz sampling rate


def convert_to_ogg_bytes(audio_data: bytes, input_format: str = "mp3") -> bytes:
    """Convert audio data to OGG format and return as bytes.

    Takes audio data from any provider and converts it to OGG format.
    This ensures consistent output format across all providers.

    Args:
        audio_data: Audio data bytes from any provider
        input_format: Format of the input audio (e.g., "mp3", "wav", "opus")

    Returns:
        OGG-formatted audio data as bytes
    """
    # Create temp file for input audio
    with tempfile.NamedTemporaryFile(suffix=f".{input_format}", delete=False) as tmp_input:
        tmp_input.write(audio_data)
        tmp_input_path = tmp_input.name

    try:
        # Load the audio file
        audio = AudioSegment.from_file(tmp_input_path, format=input_format)

        # Export as OGG with high quality settings
        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp_ogg:
            audio.export(
                tmp_ogg.name,
                format="ogg",
                codec="libvorbis",
                bitrate="256k",
                parameters=[
                    "-q:a",
                    "8",  # High VBR quality level
                    "-ar",
                    "44100",  # High sample rate
                ],
            )
            tmp_ogg_path = tmp_ogg.name

        # Read the OGG bytes
        with open(tmp_ogg_path, "rb") as f:
            ogg_bytes = f.read()

        return ogg_bytes
    finally:
        # Clean up temp files
        Path(tmp_input_path).unlink(missing_ok=True)
        if "tmp_ogg_path" in locals():
            Path(tmp_ogg_path).unlink(missing_ok=True)


def convert_to_wav_bytes(audio_data: bytes, input_format: str = "mp3") -> bytes:
    """Convert audio data to WAV format and return as bytes.

    Used when acceleration is needed, as the accelerate_audio function expects WAV format.

    Args:
        audio_data: Audio data bytes from any provider
        input_format: Format of the input audio (e.g., "mp3", "opus", "raw")

    Returns:
        WAV-formatted audio data as bytes
    """
    # Handle raw audio data (from Gemini) differently
    if input_format == "raw":
        return convert_raw_audio_to_wav_bytes(audio_data)

    # Create temp file for input audio
    with tempfile.NamedTemporaryFile(suffix=f".{input_format}", delete=False) as tmp_input:
        tmp_input.write(audio_data)
        tmp_input_path = tmp_input.name

    try:
        # Load the audio file
        audio = AudioSegment.from_file(tmp_input_path, format=input_format)

        # Export as WAV
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_wav:
            audio.export(tmp_wav.name, format="wav")
            tmp_wav_path = tmp_wav.name

        # Read the WAV bytes
        with open(tmp_wav_path, "rb") as f:
            wav_bytes = f.read()

        return wav_bytes
    finally:
        # Clean up temp files
        Path(tmp_input_path).unlink(missing_ok=True)
        if "tmp_wav_path" in locals():
            Path(tmp_wav_path).unlink(missing_ok=True)


def convert_raw_audio_to_wav_bytes(audio_data: bytes) -> bytes:
    """Convert raw audio data to WAV format and return as bytes.

    Specifically for Gemini API raw audio data that needs to be wrapped in WAV format.

    Args:
        audio_data: Raw audio data bytes from Gemini API

    Returns:
        WAV-formatted audio data as bytes
    """
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_wav:
        with wave.open(tmp_wav.name, "wb") as wf:
            wf.setnchannels(AUDIO_CHANNELS)
            wf.setsampwidth(AUDIO_SAMPLE_WIDTH)
            wf.setframerate(AUDIO_FRAME_RATE)
            wf.writeframes(audio_data)
        tmp_wav_path = tmp_wav.name

    try:
        with open(tmp_wav_path, "rb") as f:
            wav_bytes = f.read()
        return wav_bytes
    finally:
        Path(tmp_wav_path).unlink(missing_ok=True)


def process_audio_with_acceleration(audio_data: bytes, input_format: str, accelerate_ratio: Optional[float] = None) -> bytes:
    """Process audio data with optional acceleration and return WAV format.

    This is the main function that all providers should use to ensure consistent
    output format and acceleration handling.

    Args:
        audio_data: Raw audio data from any provider
        input_format: Format of the input audio (e.g., "mp3", "opus", "raw")
        accelerate_ratio: Speed multiplier for audio acceleration (e.g., 1.25 for 25% faster)

    Returns:
        Audio bytes in WAV format (accelerated if ratio provided)
    """
    if accelerate_ratio and accelerate_ratio != 1.0:
        # Convert to WAV for acceleration
        wav_bytes = convert_to_wav_bytes(audio_data, input_format)
        logger.info(f"Converted to WAV format: {len(wav_bytes)} bytes")

        # Apply acceleration (returns WAV format)
        logger.info(f"Applying acceleration with ratio {accelerate_ratio}")
        accelerated_bytes = accelerate_audio(wav_bytes, accelerate_ratio)
        logger.info(f"Audio accelerated to {len(accelerated_bytes)} bytes")

        return accelerated_bytes
    else:
        # No acceleration needed, convert directly to WAV
        wav_bytes = convert_to_wav_bytes(audio_data, input_format)
        logger.info(f"Converted to WAV format: {len(wav_bytes)} bytes")

        return wav_bytes


def accelerate_audio(audio_bytes: bytes, speed_ratio: float = 1.25) -> bytes:
    """Accelerate audio bytes by the given speed ratio while preserving pitch.

    Args:
        audio_bytes: Raw audio bytes (WAV format)
        speed_ratio: Speed multiplier (e.g. 1.25 for 25% faster)

    Returns:
        Accelerated audio bytes in WAV format with preserved pitch
    """
    # Load WAV audio from bytes
    audio = AudioSegment.from_wav(io.BytesIO(audio_bytes))

    # Normalize audio to reduce noise
    audio = normalize(audio)

    # Apply noise reduction filter
    audio = audio.low_pass_filter(3000)
    audio = audio.high_pass_filter(100)

    # Use speedup method to accelerate while preserving pitch
    audio_accelerated = audio.speedup(playback_speed=speed_ratio)

    # Normalize again after speed change
    audio_accelerated = normalize(audio_accelerated)

    # Export to WAV with high quality settings to preserve audio quality
    output_buffer = io.BytesIO()
    audio_accelerated.export(
        output_buffer,
        format="wav",
        parameters=[
            "-ar",
            "44100",  # Higher sample rate
        ],
    )

    return output_buffer.getvalue()


def send_audio_generation_alert(
    error_type: str,
    error_message: str,
    message_preview: str,
    accelerate_ratio: Optional[float],
    model_attempted: Optional[str] = None,
) -> None:
    """Send simple Slack alert for individual audio generation failures.

    Args:
        error_type: Type of error (e.g., "Gemini Pro", "Gemini Flash", "OpenAI")
        error_message: The actual error message
        message_preview: Preview of the message that failed to generate
        accelerate_ratio: Acceleration ratio used (can be None)
        model_attempted: Model that was attempted
    """
    try:
        # Truncate message preview if too long
        if len(message_preview) > 50:
            message_preview = message_preview[:50] + "..."

        # Handle acceleration ratio display
        accel_display = f"{accelerate_ratio}x" if accelerate_ratio is not None else "1x"

        # Simple text message for individual failures
        title = f"⚠️ {error_type} falhou (aceleração: {accel_display})"
        text = f"{title}\nErro: {error_message[:100]}..."

        slack_message = SlackMessage(text=text)
        send_slack_message(slack_message, cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME)

    except Exception as slack_error:
        logger.error(f"Failed to send Slack alert for audio generation error: {slack_error}")


def send_complete_audio_generation_failure_alert(
    message_preview: str,
    accelerate_ratio: Optional[float],
    providers_attempted: list[str],
    last_error: str,
) -> None:
    """Send detailed Slack alert for complete audio generation failure.

    Args:
        message_preview: Preview of the message that failed to generate
        accelerate_ratio: Acceleration ratio used (can be None)
        providers_attempted: List of providers that were attempted
        last_error: The last error message from the final provider
    """
    try:
        # Truncate message preview if too long
        if len(message_preview) > 100:
            message_preview = message_preview[:100] + "..."

        title = "🚨 FALHA COMPLETA na geração de áudio - Todos os provedores falharam"

        # Handle acceleration ratio display
        accel_display = f"{accelerate_ratio}x" if accelerate_ratio is not None else "Padrão"

        providers_list = ", ".join(providers_attempted)

        fields = [
            SlackField(title="Provedores Tentados", value=providers_list, short=False),
            SlackField(title="Aceleração", value=accel_display, short=True),
            SlackField(title="Total de Falhas", value=str(len(providers_attempted)), short=True),
            SlackField(title="Mensagem (Preview)", value=flatten_multiline_text(f"```{message_preview}```"), short=False),
            SlackField(title="Último Erro", value=flatten_multiline_text(f"```{last_error}```"), short=False),
        ]

        attachment = SlackAttachment(
            fallback=title,
            color_name="red",
            fields=fields,
            footer="Sistema de Geração de Áudio - AÇÃO TÉCNICA NECESSÁRIA",
        )

        slack_message = SlackMessage(text=title, attachments=[attachment])
        send_slack_message(slack_message, cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME)

    except Exception as slack_error:
        logger.error(f"Failed to send Slack alert for complete audio generation failure: {slack_error}")


if __name__ == "__main__":
    send_audio_generation_alert(
        error_type="Teste",
        error_message="Teste",
        message_preview="Teste",
        accelerate_ratio=1.0,
    )
