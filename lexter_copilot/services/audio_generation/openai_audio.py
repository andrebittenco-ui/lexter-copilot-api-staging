from enum import Enum
from typing import Literal, Optional

from lexter_copilot.audio_utils import process_audio_with_acceleration
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_documents_pipeline_client, openai_client
from lexter_copilot.external_services.feature_flags import USE_AUDIO_ACCELERATION
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool


class OpenAIModel(Enum):
    GPT_4O_MINI_TTS = "openai/gpt-4o-mini-tts"
    GPT_4O_TTS = "openai/gpt-4o-tts"
    GPT_4O_MINI_TTS_1106 = "openai/gpt-4o-mini-tts-1106"
    GPT_4O_TTS_1106 = "openai/gpt-4o-tts-1106"
    GPT_4O_MINI_TTS_1106_PRO = "openai/gpt-4o-mini-tts-1106-pro"


class OpenAIVoice(Enum):
    NOVA = "nova"
    SHIMMER = "shimmer"
    ONYX = "onyx"
    DIAMOND = "diamond"
    EMERALD = "emerald"


def generate_openai_audio(
    input_text: str,
    instructions: str,
    voice: OpenAIVoice = OpenAIVoice.NOVA,
    model: OpenAIModel = OpenAIModel.GPT_4O_MINI_TTS,
    response_format: Literal["mp3", "opus", "aac", "flac", "wav", "pcm"] = "mp3",
    output_file_path: Optional[str] = None,
    accelerate_ratio: Optional[float] = None,
) -> bytes:
    """Generate audio using OpenAI TTS API.

    Args:
        input_text: Text to convert to audio.
        instructions: Style instructions for the voice.
        voice: Voice to use.
        model: Model to use.
        response_format: Output format for the audio.
        output_file_path: Path to save the audio file (optional).
        accelerate_ratio: Speed multiplier for audio acceleration (e.g., 1.25 for 25% faster).

    Returns:
        Audio file bytes in WAV format.
    """
    with openai_client.audio.speech.with_streaming_response.create(
        model=model.value,
        voice=voice.value,
        input=input_text,
        instructions=instructions,
        response_format=response_format,
    ) as response:
        if output_file_path:
            response.stream_to_file(output_file_path)
            logger.info(f"OpenAI audio saved successfully to: {output_file_path}")
            return b""
        else:
            # Read the entire stream into bytes if no file path is provided
            audio_content = response.read()
            logger.info(f"OpenAI audio generated successfully ({len(audio_content)} bytes)")

            # Use centralized audio processing for consistent output format
            if get_feature_flag_bool(USE_AUDIO_ACCELERATION):
                processed_audio = process_audio_with_acceleration(
                    audio_data=audio_content, input_format=response_format, accelerate_ratio=accelerate_ratio
                )
            else:
                processed_audio = audio_content

            logger.info(f"OpenAI audio processed to {len(processed_audio)} bytes")
            return processed_audio


if __name__ == "__main__":
    from pathlib import Path

    from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import laas_client
    from lexter_copilot.external_services.laas_core.schemas import conversations as conv_schemas
    from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
    from lexter_copilot.services.audio_generation.constants import CASUAL_AGENT_INSTRUCTIONS, SAMPLES

    claim_id = "684307550dfad8c3d22f4414"  # Test claim ID
    agent_name = "TestAgent"
    message_str = SAMPLES["pedido_docs_ssml"]

    # Generate audio
    wav_audio_bytes = generate_openai_audio(
        input_text=message_str,
        instructions=CASUAL_AGENT_INSTRUCTIONS,
        voice=OpenAIVoice.NOVA,
        model=OpenAIModel.GPT_4O_MINI_TTS,
        accelerate_ratio=1.1,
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
        body="OpenAI",
        type=conv_schemas.MessageType.AUDIO,
        document_id=audio_doc["document_id"],
        agent_name=agent_name,
    )

    document = laas_documents_pipeline_client.get_document(audio_doc["document_id"])
    logger.info(f"Document: {document}")
