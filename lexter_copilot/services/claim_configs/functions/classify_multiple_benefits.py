"""Benefit classification service."""
import json
from textwrap import dedent
from typing import List

from langchain_core.tools import tool

from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.benefits import crud
from lexter_copilot.services.benefits.schemas import BenefitClassificationItem, MultiBenefitClassificationResult
from lexter_copilot.services.llm_invoke import invoke_llm


@tool(args_schema=MultiBenefitClassificationResult)
def submit_multiclass_benefit_classification(
    classifications: List[BenefitClassificationItem],
    context_analysis: str,
    primary_benefit_id: str = None,
    potential_conflicts: List[str] = None,
    **kwargs,
) -> MultiBenefitClassificationResult:
    """Submit multiclass benefit classification result."""
    return MultiBenefitClassificationResult(
        classifications=classifications,
        primary_benefit_id=primary_benefit_id,
        context_analysis=context_analysis,
        potential_conflicts=potential_conflicts or [],
    )


agent = SubAgent(
    name="multiclass_benefit_classifier",
    version="1.0.0",
    model="gpt-4.1",
    max_tokens=8192,
    temperature=0.1,
    tools=[submit_multiclass_benefit_classification],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em classificação de benefícios jurídicos.

                Analise o histórico da conversa e identifique benefícios aplicáveis com alta precisão.

                CRITÉRIOS DE CONFIANÇA:
                - HIGH: Evidências claras e diretas do benefício
                - MEDIUM: Evidências moderadas, contexto favorável

                REGRAS IMPORTANTES:
                - Classifique APENAS benefícios com confiança HIGH ou MEDIUM
                - Se não houver evidências suficientes, retorne lista vazia
                - Melhor não classificar do que classificar incorretamente
                - Ordene por confiança decrescente
                - Máximo 3 benefícios por análise

                BENEFÍCIOS DISPONÍVEIS:
                ```
                {{benefits_list}}
                ```

                FORMATO DE RESPOSTA:
                - Lista de classificações (pode ser vazia se não houver confiança)
                - Benefício primário (apenas se houver classificações - ID do primeiro da lista)
                - Análise contextual concisa
                - Conflitos detectados (se houver)
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise o histórico e classifique benefícios aplicáveis com confiança HIGH ou MEDIUM:

                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Retorne apenas classificações confiáveis. Se não houver evidências suficientes, liste vazia.
                """
            ).strip(),
        },
    ],
)


def _get_benefits_list_json() -> str:
    """Return JSON list of all benefits for prompt context."""
    all_benefits = crud.load_all_benefits()
    benefits_data = [
        {
            "id": benefit.id,
            "name": benefit.name,
            "description": benefit.description,
            "category": benefit.category.value,
        }
        for benefit in all_benefits.values()
    ]
    return json.dumps(benefits_data, indent=2, ensure_ascii=False)


def classify_multiple_benefits(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> MultiBenefitClassificationResult:
    """
    Classifica benefícios com base no histórico da conversa.

    Retorna apenas classificações com confiança HIGH ou MEDIUM.
    Se não houver evidências suficientes, retorna lista vazia.
    """
    benefits_list = _get_benefits_list_json()
    replace_map = {"benefits_list": benefits_list}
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
        replace_map=replace_map,
    )

    tool_calls = response.additional_kwargs.get("tool_calls")
    if tool_calls:
        tool_call = tool_calls[0]
        function_call = tool_call["function"]
        json_args = json.loads(function_call["arguments"])
        return MultiBenefitClassificationResult.model_validate(json_args)
    else:
        raise ValueError("Expected tool call response from multiclass benefit classifier agent")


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

    result = classify_multiple_benefits(memory=memory, header_args=header_args)
    print(result.model_dump_json(indent=2))
