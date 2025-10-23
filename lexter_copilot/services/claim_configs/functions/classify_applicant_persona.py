"""Applicant persona classification service."""
import json
from enum import Enum
from textwrap import dedent

from langchain_core.tools import tool

from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.llm_invoke import invoke_llm


class AgeProfile(Enum):
    """Estimated age range of the applicant."""

    YOUNG_ADULT = "young_adult"  # 18-35 anos, geralmente tech-savvy
    MIDDLE_AGED = "middle_aged"  # 36-60 anos, varia familiaridade tech
    SENIOR = "senior"  # 60+ anos, menor familiaridade tech


class EducationLevel(Enum):
    """Estimated education level based on language and understanding."""

    BASIC = "basic"  # Ensino fundamental, linguagem simples
    INTERMEDIATE = "intermediate"  # Ensino médio, entende conceitos básicos
    ADVANCED = "advanced"  # Superior, usa termos técnicos


class TechnologyComfort(Enum):
    """How comfortable the person seems with technology/WhatsApp."""

    NATURAL = "natural"  # Usa naturalmente, emojis, áudios, respostas rápidas
    FUNCTIONAL = "functional"  # Usa básico, textos simples, demora mais
    STRUGGLING = "struggling"  # Dificuldade evidente, mensagens confusas/incompletas


class RepresentativeStatus(Enum):
    """Who is actually talking in the conversation."""

    SELF_APPLICANT = "self_applicant"  # O próprio requerente
    FAMILY_HELPER = "family_helper"  # Filho/filha ajudando pai/mãe
    CAREGIVER = "caregiver"  # Cuidador de pessoa com deficiência
    PROFESSIONAL_REP = "professional_rep"  # Advogado ou representante profissional


class SocioeconomicContext(Enum):
    """Estimated socioeconomic context based on benefit type and language."""

    LOW_INCOME = "low_income"  # BPC, auxílios básicos, linguagem simples
    MIDDLE_CLASS = "middle_class"  # Planos de saúde, trabalhistas, consumidor
    UPPER_MIDDLE = "upper_middle"  # Imobiliário, disputas aéreas, linguagem técnica


class ApplicantPersonaResult(BaseModel_, extra="allow"):
    """Result of applicant persona classification."""

    age_profile: AgeProfile
    education_level: EducationLevel
    technology_comfort: TechnologyComfort
    representative_status: RepresentativeStatus
    socioeconomic_context: SocioeconomicContext
    reasoning: str  # Brief explanation of the classification


@tool(args_schema=ApplicantPersonaResult)
def submit_applicant_persona_classification(
    age_profile: AgeProfile,
    education_level: EducationLevel,
    technology_comfort: TechnologyComfort,
    representative_status: RepresentativeStatus,
    socioeconomic_context: SocioeconomicContext,
    reasoning: str,
    **kwargs,
) -> ApplicantPersonaResult:
    """Submit applicant persona classification result."""
    return ApplicantPersonaResult(
        age_profile=age_profile,
        education_level=education_level,
        technology_comfort=technology_comfort,
        representative_status=representative_status,
        socioeconomic_context=socioeconomic_context,
        reasoning=reasoning,
    )


agent = SubAgent(
    name="applicant_persona_classifier",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=4096,
    temperature=0.1,
    tools=[submit_applicant_persona_classification],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em análise de perfil de requerentes jurídicos.

                Analise o histórico da conversa e classifique o perfil do requerente em 5 dimensões:

                **FAIXA ETÁRIA:**
                - YOUNG_ADULT: 18-35 anos, geralmente tech-savvy, linguagem informal
                - MIDDLE_AGED: 36-60 anos, varia familiaridade tech, equilibrado
                - SENIOR: 60+ anos, menor familiaridade tech, mais formal

                **NÍVEL DE EDUCAÇÃO:**
                - BASIC: Ensino fundamental, linguagem simples, gramática básica
                - INTERMEDIATE: Ensino médio, entende conceitos básicos, linguagem clara
                - ADVANCED: Superior, usa termos técnicos, linguagem elaborada

                **CONFORTO COM TECNOLOGIA:**
                - NATURAL: Usa naturalmente, emojis, áudios, respostas rápidas
                - FUNCTIONAL: Usa básico, textos simples, pode demorar para responder
                - STRUGGLING: Dificuldade evidente, mensagens confusas ou incompletas

                **STATUS DE REPRESENTAÇÃO:**
                - SELF_APPLICANT: O próprio requerente falando diretamente
                - FAMILY_HELPER: Filho/filha ajudando pai/mãe idoso
                - CAREGIVER: Cuidador de pessoa com deficiência ou incapacitada
                - PROFESSIONAL_REP: Advogado ou representante profissional

                **CONTEXTO SOCIOECONÔMICO:**
                - LOW_INCOME: BPC, auxílios básicos, linguagem simples, necessidades urgentes
                - MIDDLE_CLASS: Planos saúde, trabalhistas, consumidor, equilibrado
                - UPPER_MIDDLE: Imobiliário, disputas aéreas, linguagem técnica

                Baseie-se em: tipo de benefício mencionado, vocabulário usado, forma de escrever,
                velocidade de resposta, uso de emojis/áudios, e indicações diretas de terceiros.
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise o histórico da conversa e classifique o perfil do requerente:

                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Classifique nas 5 dimensões considerando o tipo de benefício discutido e o padrão de comunicação.
                Forneça um raciocínio conciso explicando suas escolhas.
                """
            ).strip(),
        },
    ],
)


def classify_applicant_persona(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> ApplicantPersonaResult:
    """
    Classifica o perfil do requerente com base no histórico da conversa.

    Analisa 5 dimensões:
    - Faixa etária (young_adult/middle_aged/senior)
    - Nível de educação (basic/intermediate/advanced)
    - Conforto com tecnologia (natural/functional/struggling)
    - Status de representação (self_applicant/family_helper/caregiver/professional_rep)
    - Contexto socioeconômico (low_income/middle_class/upper_middle)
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
        return ApplicantPersonaResult.model_validate(json_args)
    else:
        raise ValueError("Expected tool call response from applicant persona classifier agent")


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

    result = classify_applicant_persona(memory=memory, header_args=header_args)
    print(result.model_dump_json(indent=2))
