"""
Chirp3 Service - Functional text-to-speech service using Google Cloud Chirp 3 HD voices

This service provides a functional interface for generating high-quality speech audio
using Chirp 3 HD voices with intelligent pause control and audio synthesis.

Features:
- Automatic pause tag conversion ([pause], [pause short], [pause long])
- Natural punctuation mapping for better TTS compatibility
- Support for custom pronunciations
- Audio acceleration and format processing
- Debug mode with file saving
"""

import re
from datetime import datetime
from typing import List, Optional, Union

from google.cloud import texttospeech

from lexter_copilot.audio_utils import process_audio_with_acceleration
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import TMP_DIR
from lexter_copilot.external_services.clients import get_google_service_account_credentials
from lexter_copilot.external_services.feature_flags import USE_AUDIO_ACCELERATION
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.services.chirp3.schemas import Chirp3PauseTags, Chirp3Voice

DEBUG_DATA_DIR = TMP_DIR / "chirp3_debug"
chirp3_client = texttospeech.TextToSpeechClient(credentials=get_google_service_account_credentials())


def _split_text_for_tts(text: str, max_bytes: int = 1500) -> List[str]:
    """Split text into chunks that don't exceed the TTS API byte limit."""

    def get_byte_length(s: str) -> int:
        return len(s.encode("utf-8"))

    if get_byte_length(text) <= max_bytes:
        return [text]

    chunks = []
    sentences = re.split(r"(?<=[.!?])\s+", text)

    for sentence in sentences:
        if get_byte_length(sentence) > max_bytes:
            sub_parts = re.split(r"(?<=[,;:])\s+", sentence)
            for part in sub_parts:
                if get_byte_length(part) > max_bytes:
                    words = part.split()
                    current_chunk = ""
                    for word in words:
                        test_chunk = current_chunk + (" " if current_chunk else "") + word
                        if get_byte_length(test_chunk) > max_bytes:
                            if current_chunk:
                                chunks.append(current_chunk.strip())
                                current_chunk = word
                            else:
                                for i in range(0, len(word), max_bytes // 4):
                                    chunk_part = word[i : i + max_bytes // 4]
                                    if chunk_part:
                                        chunks.append(chunk_part)
                                current_chunk = ""
                        else:
                            current_chunk = test_chunk
                    if current_chunk:
                        chunks.append(current_chunk.strip())
                else:
                    chunks.append(part.strip())
        else:
            chunks.append(sentence.strip())

    final_chunks = [chunk for chunk in chunks if chunk.strip()]
    if len(final_chunks) > 1:
        logger.info(f"Split text into {len(final_chunks)} chunks for TTS processing")

    return final_chunks


def _convert_pause_tags_to_punctuation(message: str) -> str:
    """Convert Chirp3 pause tags to natural punctuation for better synthesis, removing leading/trailing punctuation."""
    processed_message = message.strip()

    # [pause long] -> longer pause (ellipsis + comma)
    processed_message = re.sub(r"\[pause long\]", "... ,", processed_message, flags=re.IGNORECASE)

    # [pause short] -> short pause (comma)
    processed_message = re.sub(r"\[pause short\]", ",", processed_message, flags=re.IGNORECASE)

    # [pause] -> medium pause (ellipsis)
    processed_message = re.sub(r"\[pause\]", "...", processed_message, flags=re.IGNORECASE)

    # Remove leading/trailing periods and commas
    processed_message = re.sub(r"^[\.,\s]+", "", processed_message)
    processed_message = re.sub(r"[\.,\s]+$", "", processed_message)

    return processed_message


def _prepare_synthesis_input(message: str, use_markup: bool, custom_pronunciations: Optional[dict] = None) -> texttospeech.SynthesisInput:
    """Prepare synthesis input with appropriate markup or custom pronunciations."""
    # Check for official Chirp3 pause tags using enum
    has_pause_tags = Chirp3PauseTags.is_pause_tag_present(message)

    if has_pause_tags:
        logger.info(f"Detected Chirp3 pause tags: {[tag for tag in Chirp3PauseTags.get_all_tags() if tag.lower() in message.lower()]}")
        # Convert pause tags to natural punctuation for better Chirp3 compatibility
        processed_message = _convert_pause_tags_to_punctuation(message)
        logger.info(f"Converted pause tags to punctuation: '{message}' -> '{processed_message}'")
    else:
        processed_message = message

    if custom_pronunciations:
        logger.info("Using text input with custom pronunciations")
        pronunciations = []
        for phrase, pronunciation in custom_pronunciations.items():
            pronunciations.append(
                texttospeech.CustomPronunciationParams(
                    phrase=phrase,
                    phonetic_encoding=texttospeech.CustomPronunciationParams.PhoneticEncoding.PHONETIC_ENCODING_IPA,
                    pronunciation=pronunciation,
                )
            )
        return texttospeech.SynthesisInput(text=processed_message, custom_pronunciations=pronunciations)
    else:
        # Always use text field with processed message
        logger.info("Using text input with natural punctuation for pauses")
        return texttospeech.SynthesisInput(text=processed_message)


def _synthesize_speech_chunks(
    text: str,
    voice: Union[Chirp3Voice, str],
    speaking_rate: float,
    use_markup: bool,
    custom_pronunciations: Optional[dict],
) -> bytes:
    """Synthesize speech from text chunks."""
    voice_str = voice.value if isinstance(voice, Chirp3Voice) else voice
    text_chunks = _split_text_for_tts(text)

    voice_params = texttospeech.VoiceSelectionParams(language_code="pt-BR", name=voice_str)
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.LINEAR16,
        sample_rate_hertz=24000,
        speaking_rate=speaking_rate,
    )

    all_audio_content = b""

    for i, chunk in enumerate(text_chunks):
        logger.info(f"Processing chunk {i+1}/{len(text_chunks)}")

        synthesis_input = _prepare_synthesis_input(chunk, use_markup, custom_pronunciations)
        request = texttospeech.SynthesizeSpeechRequest(input=synthesis_input, voice=voice_params, audio_config=audio_config)

        logger.info(f"Calling Chirp 3 HD voices API for chunk {i+1}")
        response = chirp3_client.synthesize_speech(request=request)

        if not response.audio_content:
            raise Exception(f"No audio content received from Chirp 3 for chunk {i+1}")

        all_audio_content += response.audio_content

    logger.info(f"Combined all chunks: total {len(all_audio_content)} bytes")
    return all_audio_content


def _generate_debug_filename(
    voice: Union[Chirp3Voice, str],
    speaking_rate: float,
    accelerate_ratio: Optional[float] = None,
    is_accelerated: bool = False,
    is_original_raw: bool = False,
) -> str:
    """Generate a debug filename with timestamp and audio parameters."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    voice_filename = voice.value if isinstance(voice, Chirp3Voice) else voice

    base_name = f"chirp3_audio_{voice_filename}_rate_{speaking_rate}_{timestamp}"

    if is_original_raw:
        return f"{base_name}_original.raw"
    elif is_accelerated and accelerate_ratio:
        return f"{base_name}_accelerated_{accelerate_ratio}.wav"
    else:
        return f"{base_name}_original.wav"


def _save_debug_file(audio_bytes: bytes, filename: str) -> None:
    """Save audio data to debug file."""
    DEBUG_DATA_DIR.mkdir(parents=True, exist_ok=True)
    file_path = DEBUG_DATA_DIR / filename

    with open(file_path, "wb") as f:
        f.write(audio_bytes)

    logger.info(f"Debug file saved: {file_path}")


def generate_audio_chirp3(
    message: str,
    voice: Union[Chirp3Voice, str] = Chirp3Voice.LEDA,
    speaking_rate: float = 1.1,
    accelerate_ratio: Optional[float] = None,
    use_markup: bool = True,
    custom_pronunciations: Optional[dict] = None,
    debug_mode: bool = False,
) -> bytes:
    """
    Generate audio with Chirp3 using direct text synthesis.

    Args:
        message: Text to synthesize (can include pause tags [pause], [pause short], [pause long])
        voice: Chirp 3 voice to use
        speaking_rate: Speech speed (0.25x - 2.0x)
        accelerate_ratio: Additional speed acceleration after synthesis
        use_markup: Whether to process pause tags ([pause], [pause short], [pause long])
        custom_pronunciations: Dict of custom pronunciations
        debug_mode: Enable debug file saving

    Returns:
        Audio bytes in WAV format

    Raises:
        Exception: If synthesis fails
    """
    try:
        voice_str = voice.value if isinstance(voice, Chirp3Voice) else voice
        logger.info(f"Generating Chirp3 audio - Voice: {voice_str}")

        # Generate audio directly with the message (no transformation for now)
        audio_bytes = _synthesize_speech_chunks(
            text=message,
            voice=voice,
            speaking_rate=speaking_rate,
            use_markup=use_markup,
            custom_pronunciations=custom_pronunciations,
        )

        # Save original raw audio in debug mode
        if debug_mode:
            filename = _generate_debug_filename(voice, speaking_rate, is_original_raw=True)
            _save_debug_file(audio_bytes, filename)

        # Use centralized audio processing for consistent output format
        if get_feature_flag_bool(USE_AUDIO_ACCELERATION):
            processed_audio = process_audio_with_acceleration(audio_data=audio_bytes, input_format="raw", accelerate_ratio=accelerate_ratio)
        else:
            processed_audio = audio_bytes

        # Save processed audio in debug mode
        if debug_mode:
            is_accelerated = bool(accelerate_ratio and accelerate_ratio != 1.0)
            filename = _generate_debug_filename(voice, speaking_rate, accelerate_ratio, is_accelerated=is_accelerated)
            _save_debug_file(processed_audio, filename)

        logger.info("Chirp3 audio generation completed successfully")
        return processed_audio

    except Exception as e:
        logger.error(f"Error in Chirp3 audio generation: {e}")
        raise


if __name__ == "__main__":
    # Exemplo usando o texto do JSON fornecido
    message = (
        "Olá, Lucas [pause short] tudo certo? [pause short] Para darmos início, preciso saber: "
        "quantos anos você tem? [pause short] Se preferir, pode me informar sua data de nascimento "
        "[pause long] Ficou alguma dúvida ou gostaria de acrescentar alguma informação?"
    )
    voice = Chirp3Voice.LEDA
    speaking_rate = 1.1
    use_markup = True
    debug_mode = True

    audio_bytes = generate_audio_chirp3(
        message=message,
        voice=voice,
        speaking_rate=speaking_rate,
        use_markup=use_markup,
        debug_mode=debug_mode,
    )

    # Salva o áudio gerado para teste
    with open(TMP_DIR / "test_audio_json_example.wav", "wb") as f:
        f.write(audio_bytes)

    print(f"Áudio gerado a partir do exemplo do JSON: {len(audio_bytes)} bytes")
