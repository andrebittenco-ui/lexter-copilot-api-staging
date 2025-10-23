"""Legal context classification service."""
import json
from enum import Enum
from textwrap import dedent

from langchain_core.tools import tool

from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.llm_invoke import invoke_llm


class LegalExperienceLevel(Enum):
    """Level of legal knowledge and experience."""

    EXPERIENCED = "experienced"  # Has been through legal processes before
    BASIC = "basic"  # Some understanding but limited experience
    NOVICE = "novice"  # Little to no legal knowledge/experience


class UrgencyLevel(Enum):
    """How urgent the applicant's legal situation is."""

    CRITICAL = "critical"  # Immediate action needed (deadlines, severe impact)
    MODERATE = "moderate"  # Important but not time-critical
    LOW = "low"  # Can wait, not pressing


class ConfidenceLevel(Enum):
    """How confident the applicant seems about their case."""

    CONFIDENT = "confident"  # Believes they have a strong case
    UNCERTAIN = "uncertain"  # Not sure about their rights/chances
    ANXIOUS = "anxious"  # Worried, stressed about the situation


class ProcessReadiness(Enum):
    """How ready the applicant is to start legal proceedings."""

    READY = "ready"  # Has documents, understands process, wants to proceed
    PREPARING = "preparing"  # Gathering info/docs, learning about options
    EXPLORING = "exploring"  # Just starting to understand their situation


class ExpectationLevel(Enum):
    """What the applicant expects from the legal process."""

    REALISTIC = "realistic"  # Understands timeframes, costs, likely outcomes
    OPTIMISTIC = "optimistic"  # Expects quick/easy resolution, high compensation
    PESSIMISTIC = "pessimistic"  # Doubts success, worried about costs/time


class LegalContextResult(BaseModel_, extra="allow"):
    """Result of legal context classification."""

    legal_experience: LegalExperienceLevel
    urgency_level: UrgencyLevel
    confidence_level: ConfidenceLevel
    process_readiness: ProcessReadiness
    expectation_level: ExpectationLevel
    reasoning: str  # Brief explanation of the classification


@tool(args_schema=LegalContextResult)
def submit_legal_context_classification(
    legal_experience: LegalExperienceLevel,
    urgency_level: UrgencyLevel,
    confidence_level: ConfidenceLevel,
    process_readiness: ProcessReadiness,
    expectation_level: ExpectationLevel,
    reasoning: str,
    **kwargs,
) -> LegalContextResult:
    """Submit legal context classification result."""
    return LegalContextResult(
        legal_experience=legal_experience,
        urgency_level=urgency_level,
        confidence_level=confidence_level,
        process_readiness=process_readiness,
        expectation_level=expectation_level,
        reasoning=reasoning,
    )


agent = SubAgent(
    name="legal_context_classifier",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=4096,
    temperature=0.1,
    tools=[submit_legal_context_classification],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em análise do contexto jurídico de requerentes.

                Analise o histórico da conversa e classifique o contexto jurídico em 5 dimensões:

                **EXPERIÊNCIA JURÍDICA:**
                - EXPERIENCED: Já passou por processos legais, usa termos jurídicos, conhece direitos
                - BASIC: Algum conhecimento mas experiência limitada, entende conceitos básicos
                - NOVICE: Pouco ou nenhum conhecimento jurídico, precisa de explicações simples

                **NÍVEL DE URGÊNCIA:**
                - CRITICAL: Situação crítica, prazos apertados, impacto severo na vida
                - MODERATE: Importante mas não emergencial, pode aguardar um pouco
                - LOW: Situação pode esperar, não há pressa

                **NÍVEL DE CONFIANÇA:**
                - CONFIDENT: Acredita ter um caso forte, seguro dos seus direitos
                - UNCERTAIN: Não tem certeza sobre direitos/chances de sucesso
                - ANXIOUS: Preocupado, estressado, inseguro sobre a situação

                **PRONTIDÃO PARA O PROCESSO:**
                - READY: Tem documentos, entende processo, quer prosseguir
                - PREPARING: Coletando infos/docs, aprendendo sobre opções
                - EXPLORING: Começando a entender sua situação

                **NÍVEL DE EXPECTATIVAS:**
                - REALISTIC: Entende prazos, custos, resultados prováveis
                - OPTIMISTIC: Espera resolução rápida/fácil, alta compensação
                - PESSIMISTIC: Duvida do sucesso, preocupado com custos/tempo

                Baseie-se em: conhecimento demonstrado, urgência expressa, confiança nas falas,
                documentos mencionados, expectativas sobre prazos e resultados.
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise o histórico da conversa e classifique o contexto jurídico do requerente:

                {{/memory/LAAS_MESSAGES?last_n_messages=10}}

                Classifique nas 5 dimensões jurídicas e forneça um raciocínio conciso explicando suas escolhas.
                """
            ).strip(),
        },
    ],
)


def classify_legal_context(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> LegalContextResult:
    """
    Classifica o contexto jurídico do requerente com base no histórico da conversa.

    Analisa 5 dimensões jurídicas:
    - Experiência jurídica (experienced/basic/novice)
    - Nível de urgência (critical/moderate/low)
    - Nível de confiança (confident/uncertain/anxious)
    - Prontidão para processo (ready/preparing/exploring)
    - Nível de expectativas (realistic/optimistic/pessimistic)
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
        return LegalContextResult.model_validate(json_args)
    else:
        raise ValueError("Expected tool call response from legal context classifier agent")


if __name__ == "__main__":
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece

    claim_id = "68815eecccad8334e9757a70"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    laas_messages_memory = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id)
    memory = AgentMemory(pieces={MemoryKey.LAAS_MESSAGES: laas_messages_memory})

    header_args = HeaderArgs(
        claim_id=claim_id,
        partner_id=partner_id,
    )

    result = classify_legal_context(memory=memory, header_args=header_args)
    print(result.model_dump_json(indent=2))
