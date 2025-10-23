"""
Tool para geração de áudio usando Chirp3.
"""

from typing import Any

from langchain_core.tools import tool

from lexter_copilot.core.app_logger import logger
from lexter_copilot.services.chirp3.schemas import AudioGenerationResult, Chirp3Voice, GenerateAudioInput
from lexter_copilot.services.chirp3.service import generate_audio_chirp3


@tool(args_schema=GenerateAudioInput)
def generate_audio_tool(
    text: str,
    **kwargs: Any,
) -> AudioGenerationResult:
    """
    Gera áudio a partir de texto otimizado usando Chirp3.
    Converte o texto fornecido em áudio de alta qualidade usando as vozes Chirp3 HD do Google Cloud.
    """
    logger.info(f"Iniciando geração de áudio para texto: {text[:50]}...")

    try:
        # Configurações padrão para a geração de áudio
        audio_bytes = generate_audio_chirp3(
            message=text,
            voice=Chirp3Voice.LEDA,  # Voz padrão
            speaking_rate=1.1,
            use_markup=True,
            debug_mode=False,
        )

        audio_length = len(audio_bytes)
        logger.info(f"Áudio gerado com sucesso: {audio_length} bytes")

        return AudioGenerationResult(
            success=True,
            message=f"Áudio gerado com sucesso! Tamanho: {audio_length} bytes",
            audio_bytes=audio_bytes,
            audio_bytes_length=audio_length,
        )

    except Exception as e:
        error_msg = f"Erro na geração de áudio: {str(e)}"
        logger.error(error_msg)

        return AudioGenerationResult(
            success=False,
            message="Falha na geração de áudio",
            audio_bytes_length=0,
            error_details=error_msg,
        )
