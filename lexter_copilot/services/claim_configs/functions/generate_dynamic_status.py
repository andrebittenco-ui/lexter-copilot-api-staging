"""Dynamic status generation service for intelligent conversation control."""
import json
from textwrap import dedent

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.llm_invoke import invoke_llm


class DynamicStatusResult(BaseModel, extra="allow"):
    """Result of dynamic status generation."""

    content: str = Field(description="Content of the dynamic status")


@tool(args_schema=DynamicStatusResult)
def submit_dynamic_status(
    content: str,
    **kwargs,
) -> DynamicStatusResult:
    """Submit dynamic status generation result."""
    return DynamicStatusResult(
        content=content,
    )


agent = SubAgent(
    name="dynamic_status_generator",
    version="2.0.0",
    model="gpt-4.1",
    max_tokens=8192,
    temperature=0.3,
    tools=[submit_dynamic_status],
    tool_choice="required",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em atualizar os status dinâmicos de qualificação de etapas e de requisitos mínimos.
                Você receberá o histórico de mensagens entre um assistente e um cliente.
                Não faça perguntas nem peça informações. Apenas extraia e atualize os status.
                Não faça preâmbulo.
                Evite termos técnicos ou palavras reservadas no output final como "quote", "default" ou outros termos de programação.

                Como atualizar status das etapas:
                - Não invente status novos, apenas atualize os existentes.
                - Status possíveis: ✅ (DONE), ⏳ (TO DO), 🔄 (DOING)
                - Inicie todas as etapas com o status ⏳ (TO DO) até possuir informações suficientes para analisar a etapa.
                - Mude o status para ✅ (DONE) caso o objetivo da etapa atual tenha sido cumprido.
                - Garantir que a lista de requisitos mínimos esteja completa e atualizada antes de mudar o status da etapa 'Verificação de requisitos mínimos' para ✅ (DONE).
                - Mude o status para 🔄 (DOING) caso já tenha coletado algumas informações sobre a etapa, e ainda não foi possível chegar a uma conclusão
                - Caso algum item saia do (TO DO), incluir as mensagens mais relevantes enviadas prioritariamente pelo cliente que serviram de base para a mudança de status, logo abaixo, com formato "     - > *'quote'*"
                - Se não houver mensagem relevante para citar, omita a linha de quote completamente

                Como atualizar os status dos requisitos mínimos:
                - Não invente status novos, apenas atualize os existentes.
                - Status possíveis: ✅ (APPROVED), ⏳ (PENDING), 🔄 (ONGOING), 🚫 (NOT APPROVED)
                - Inicie todos os requisitos mínimos com o status ⏳ (PENDING) até possuir informações suficientes para analisar o requisito mínimo.
                - Mude o status no requisito para 🔄 caso já tenha algumas informações sobre o requisito mínimo, e ainda não foi possível chegar a uma conclusão se o cliente cumpre o requisito mínimo em questão.
                - Mude o status no requisito para ✅ apenas se o cliente cumprir/atender o requisito mínimo.
                - Mude o status no requisito para 🚫 caso o requisito mínimo em questão não seja atendido/cumprido.
                - Caso algum item saia do ⏳, incluir as mensagens mais relevantes enviadas pelo cliente que serviram de base para a mudança de status, logo abaixo, com formato "     - > *'quote'*"
                - Se não houver mensagem relevante para citar, omita a linha de quote completamente
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Analise o histórico da conversa e atualize o status dinâmico conforme as diretrizes:

                {{/memory/CLAIM_CFG/benefit_stages}}

                {{/memory/CLAIM_CFG/status}}

                {{/memory/LAAS_MESSAGES?last_n_messages=10}}

                {{/memory/CURRENT_DATE}}

                Gere o status atualizado baseado nas informações coletadas na conversa.
                """
            ).strip(),
        },
    ],
)


def generate_dynamic_status(
    memory: AgentMemory,
    header_args: HeaderArgs,
    **kwargs,
) -> DynamicStatusResult:
    """
    Gera status dinâmico atualizado para uma etapa específica.

    Analisa o histórico da conversa e atualiza os status das etapas e requisitos
    mínimos conforme as diretrizes estabelecidas.

    Args:
        memory: Memória do agente contendo conversas e configurações
        header_args: Argumentos de cabeçalho com informações da requisição
        **kwargs: Argumentos adicionais

    Returns:
        DynamicStatusResult: Status dinâmico atualizado para a etapa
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
        skill_version="2.0.0",
        memory=memory,
        replace_map={},
    )

    tool_calls = response.additional_kwargs.get("tool_calls")
    if tool_calls:
        tool_call = tool_calls[0]
        function_call = tool_call["function"]
        json_args = json.loads(function_call["arguments"])
        result = DynamicStatusResult.model_validate(json_args)

        return result
    else:
        raise ValueError("Expected tool call response from dynamic status generator agent")


if __name__ == "__main__":
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
    from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
    from lexter_copilot.memory.pieces.current_date import CurrentDateMemoryPiece
    from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
    from lexter_copilot.services.partner_configs.crud import get_partner_config

    claim_id = "68815eecccad8334e9757a70"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Initialize memory pieces
    common_params = {
        "partner_id": partner_id,
        "claim_id": claim_id,
    }

    claim_mem = ClaimMemoryPiece.model_validate(common_params)
    laas_messages_mem = LaasMessagesMemoryPiece.model_validate(common_params)
    claim_cfg_mem = ClaimCfgMemoryPiece(
        **common_params, claim_mem=claim_mem, laas_messages_mem=laas_messages_mem, partner_config=get_partner_config(partner_id)
    )
    current_date_mem = CurrentDateMemoryPiece.model_validate(common_params)

    memory = AgentMemory(
        pieces={
            MemoryKey.LAAS_MESSAGES: laas_messages_mem,
            MemoryKey.CLAIM_CFG: claim_cfg_mem,
            MemoryKey.CLAIM: claim_mem,
            MemoryKey.CURRENT_DATE: current_date_mem,
        }
    )

    header_args = HeaderArgs(
        claim_id=claim_id,
        partner_id=partner_id,
    )

    result = generate_dynamic_status(
        memory=memory,
        header_args=header_args,
    )
    if result:
        print(result.model_dump_json(indent=2))
    else:
        print("No result generated")
