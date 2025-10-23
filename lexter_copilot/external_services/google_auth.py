import json
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas.base import HeaderArgs


def analyze_audio_preference(recent_laas_messages_str: str, header_args: HeaderArgs = HeaderArgs()) -> Optional[bool]:
    """
    Analyzes recent LaaS messages to determine if user wants to enable or disable audio.

    Args:
        recent_laas_messages_str: String containing the history of the last 10 messages

    Returns:
        bool: True if audio should be enabled, False if it should be disabled
    """

    system_message = """
        Você é um assistente que analisa o histórico de mensagens de um usuário para determinar se ele quer ATIVAR, DESATIVAR ou NÃO EXPRESSOU preferência por mensagens de áudio.

        A entrada contém o histórico das últimas 10 mensagens do usuário. Analise todas as mensagens, mas dê mais peso às mais recentes, pois refletem melhor a intenção atual.

        REGRAS:
        Retorne apenas UM dos seguintes:
        - {"audio": true}  → se o usuário quer ativar áudio
        - {"audio": false} → se quer desativar áudio
        - {"audio": null}  → se não expressou preferência

        Ativar (audio: true) se:
        - Diz "quero áudio", "mande por voz", "prefiro ouvir", etc.
        - Está dirigindo, ocupado, sem tempo, ou com dificuldade de ler
        - Faz outra atividade enquanto conversa

        Desativar (audio: false) se:
        - Diz "prefiro texto", "sem áudio", "mande por texto"
        - Está em reunião, sem fones, em ambiente barulhento
        - Menciona querer consultar depois (texto é mais fácil)

        Caso nenhuma regra se aplique, retorne {"audio": null}.

        Exemplos:
        "mande por áudio" → {"audio": true}
        "estou em reunião, me mande por texto" → {"audio": false}
        "qual o andamento do processo?" → {"audio": null}

        Determine se o usuário está tentando ativar áudio, desativar áudio, ou não expressa preferência.
        Considere todas as mensagens, mas dê mais peso às mais recentes.

        Analise cuidadosamente o histórico de mensagens do usuário abaixo:
    """

    user_prompt = f"""
        {recent_laas_messages_str}
    """

    messages = [
        llm_schemas.Message(role="system", content=system_message),
        llm_schemas.Message(role="user", content=user_prompt),
    ]

    try:
        response = try_call_load_balancer_proxy(
            filtered_messages=messages,
            base_agent=None,
            params=llm_schemas.ChatParameters.model_validate(
                {
                    "deploymentName": "gpt-4.1",
                    "temperature": 0,
                    "timeout": 30,
                    "response_format": {"type": "json_object"},
                }
            ),
            header_args=header_args,
            action="analyze_audio_preference",
            external_id="audio_preference_analysis",
            base_metadata_dict={
                "tags": ["audio_preference"],
                "trace_id": header_args.request_id,
                "session_id": header_args.session_id,
            },
        )

        if response and response.chat_completion and response.chat_completion.choices:
            content = response.chat_completion.choices[0].message.content
            if content:
                result = json.loads(content)
                return result.get("audio", False)

        return None

    except Exception as e:
        logger.error(f"Error analyzing audio preference: {e}")
        return None
