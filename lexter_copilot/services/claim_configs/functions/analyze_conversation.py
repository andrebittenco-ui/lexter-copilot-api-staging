"""Conversation analysis service for intelligent conversation control."""
import json
from enum import Enum
from textwrap import dedent
from typing import List

from langchain_core.tools import tool
from pydantic import Field

from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.llm_invoke import invoke_llm


class ConversationQuality(str, Enum):
    """Qualidade do engajamento da conversa."""

    HOT = "hot"  # Cliente engajado, respondendo rápido, fazendo perguntas
    WARM = "warm"  # Cliente interessado mas cauteloso
    COLD = "cold"  # Cliente desengajado, respostas curtas, demora


class EngagementLevel(str, Enum):
    """Nível de engajamento categorizado."""

    MUITO_ENGAJADO = "muito_engajado"  # Muitas perguntas, respostas rápidas, linguagem positiva
    BEM_ENGAJADO = "bem_engajado"  # Interesse claro, respostas consistentes
    MODERADAMENTE_ENGAJADO = "moderadamente_engajado"  # Algumas respostas, interesse limitado
    POUCO_ENGAJADO = "pouco_engajado"  # Respostas curtas, demoras
    DESENGAJADO = "desengajado"  # Monossilábico, muito tempo sem responder


class ConversationAnalysisResult(BaseModel_, extra="allow"):
    """Resultado da análise de conversa."""

    # Qualidade da conversa
    conversation_quality: ConversationQuality = Field(description="Qualidade do engajamento")
    engagement_level: EngagementLevel = Field(description="Nível de engajamento categorizado")

    # Análise contextual
    context_analysis: str = Field(description="Análise detalhada do contexto da conversa")
    engagement_indicators: List[str] = Field(default=[], description="Indicadores específicos de engajamento detectados")
    conversation_insights: List[str] = Field(default=[], description="Insights sobre o padrão da conversa")


@tool(args_schema=ConversationAnalysisResult)
def submit_conversation_analysis(
    conversation_quality: ConversationQuality,
    engagement_level: EngagementLevel,
    context_analysis: str,
    engagement_indicators: List[str] = None,
    conversation_insights: List[str] = None,
    **kwargs,
) -> ConversationAnalysisResult:
    """Submit conversation analysis result."""
    return ConversationAnalysisResult(
        conversation_quality=conversation_quality,
        engagement_level=engagement_level,
        context_analysis=context_analysis,
        engagement_indicators=engagement_indicators or [],
        conversation_insights=conversation_insights or [],
    )


agent = SubAgent(
    name="conversation_analyzer",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=8192,
    temperature=0.1,
    tools=[submit_conversation_analysis],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em análise de qualidade e engajamento de conversas jurídicas.

                Analise o histórico da conversa e determine:

                1. QUALIDADE DA CONVERSA:
                - HOT: Cliente engajado, respondendo rapidamente, fazendo perguntas, demonstrando interesse
                - WARM: Cliente interessado mas cauteloso, respostas moderadas, algum engajamento
                - COLD: Cliente desengajado, respostas curtas/tardias, pouco interesse

                2. NÍVEL DE ENGAJAMENTO:
                - MUITO_ENGAJADO: Muitas perguntas, respostas rápidas, linguagem positiva, entusiasmo claro
                - BEM_ENGAJADO: Interesse claro, respostas consistentes, participação ativa
                - MODERADAMENTE_ENGAJADO: Algumas respostas, interesse limitado, participação ocasional
                - POUCO_ENGAJADO: Respostas curtas, demoras nas respostas, pouca iniciativa
                - DESENGAJADO: Monossilábico, muito tempo sem responder, sinais de desinteresse

                INSTRUÇÕES:
                - Base sua análise em padrões reais da conversa
                - Considere tempo de resposta, comprimento das mensagens, perguntas feitas
                - Use categorias bem definidas em vez de scores numéricos
                - Identifique indicadores específicos de engajamento
                - Forneça insights acionáveis sobre o padrão da conversa
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise o histórico da conversa e determine a qualidade e nível de engajamento:

                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Forneça uma análise detalhada com categorias bem definidas e insights acionáveis.
                """
            ).strip(),
        },
    ],
)


def analyze_conversation(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> ConversationAnalysisResult:
    """
    Analisa a qualidade e engajamento da conversa.

    Retorna análise completa incluindo:
    - Qualidade do engajamento (HOT/WARM/COLD)
    - Nível de engajamento categorizado (MUITO_ENGAJADO/BEM_ENGAJADO/MODERADAMENTE_ENGAJADO/POUCO_ENGAJADO/DESENGAJADO)
    - Análise contextual detalhada
    - Indicadores de engajamento
    - Insights sobre padrões da conversa
    """
    response = invoke_llm(
        agent=agent,
        messages=[],
        current_agent_name=agent.name,
        current_agent_version=agent.version,
        feature_flags=[],
        header_args=header_args,
        request_id=header_args.request_id,
        skill_name="laas_whatsapp_chat",
        skill_version="1.0.0",
        memory=memory,
        replace_map={},
    )

    tool_calls = response.additional_kwargs.get("tool_calls")
    if tool_calls:
        tool_call = tool_calls[0]
        function_call = tool_call["function"]
        json_args = json.loads(function_call["arguments"])
        return ConversationAnalysisResult.model_validate(json_args)
    else:
        raise ValueError("Expected tool call response from conversation analyzer agent")


if __name__ == "__main__":
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece

    claim_id = "684307550dfad8c3d22f4414"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    laas_messages_memory = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id)
    memory = AgentMemory(pieces={MemoryKey.LAAS_MESSAGES: laas_messages_memory})

    header_args = HeaderArgs(
        claim_id=claim_id,
        partner_id=partner_id,
    )

    result = analyze_conversation(memory=memory, header_args=header_args)
    print(result.model_dump_json(indent=2))
