"""
Lógica principal do serviço de atualização de informações do aplicante.
"""
import json
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.pieces import (
    ClaimCfgMemoryPiece,
    ClaimMemoryPiece,
    CurrentDateMemoryPiece,
    LaasMessagesMemoryPiece,
    RequesterInfoMemoryPiece,
)
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import ToolResult
from lexter_copilot.services.applicant_info.agents import applicant_info_agent
from lexter_copilot.services.applicant_info.tools import update_applicant_info
from lexter_copilot.services.llm_invoke import invoke_llm
from lexter_copilot.services.partner_configs.crud import get_partner_config


def execute_applicant_info_update(
    claim_id: str,
    partner_id: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> Optional[ToolResult]:
    """
    Executa o processo de atualização de informações do aplicante usando um agente LLM.

    Esta função inicializa um agente especializado na coleta e atualização de dados
    pessoais do requerente. O agente é configurado com uma tool obrigatória que
    deve ser usada para salvar as informações coletadas no sistema LAAS.

    Args:
        claim_id: ID do claim para atualização das informações do aplicante
        partner_id: ID do parceiro (opcional, será extraído do claim se não fornecido)
        header_args: Header arguments for tracing and metadata (optional)

    Returns:
        ToolResult com o resultado da atualização das informações, ou None se nenhuma ação foi necessária
    """
    header_args = header_args or HeaderArgs()
    try:
        logger.info(f"Starting applicant info update process for claim {claim_id}")

        if not partner_id:
            claim = laas_client.get_claim(claim_id)
            partner_id = claim.partner_id

        # Carregar configuração do parceiro
        partner_config = get_partner_config(partner_id)

        # Preparar parâmetros comuns para memory pieces
        common_params = {
            "partner_id": partner_id,
            "claim_id": claim_id,
            "header_args": header_args,
        }

        # Criar memory pieces na ordem correta
        claim_mem = ClaimMemoryPiece(**common_params)
        laas_messages_mem = LaasMessagesMemoryPiece(**common_params)
        current_date_mem = CurrentDateMemoryPiece(**common_params)
        requester_info_mem = RequesterInfoMemoryPiece(**common_params)

        # ClaimCfgMemoryPiece requer claim_mem, laas_messages_mem e partner_config
        claim_cfg_mem = ClaimCfgMemoryPiece(
            **common_params,
            claim_mem=claim_mem,
            laas_messages_mem=laas_messages_mem,
            partner_config=partner_config,
        )

        # Criar AgentMemory com todas as pieces
        memory = AgentMemory(
            pieces={
                mem.key: mem
                for mem in [
                    claim_mem,
                    claim_cfg_mem,
                    current_date_mem,
                    laas_messages_mem,
                    requester_info_mem,
                ]
            }
        )

        logger.info(f"Memory initialized for applicant info update: {claim_id}")

        # Invocar o agente com memory carregada
        response = invoke_llm(
            agent=applicant_info_agent,
            messages=[],  # Prompt completo já está no agent
            current_agent_name=applicant_info_agent.name,
            current_agent_version=applicant_info_agent.version,
            feature_flags=[],
            header_args=header_args,
            request_id=header_args.request_id,
            skill_name="laas_whatsapp_chat",
            skill_version="1.0.0",
            memory=memory,
        )

        # Processar tool calls se existirem
        tool_calls = response.additional_kwargs.get("tool_calls")
        if tool_calls:
            logger.info(f"Found {len(tool_calls)} tool calls in response")

            # Extract operation results from the first tool call
            tool_call = tool_calls[0]
            function_call = tool_call["function"]

            if function_call["name"] == "update_applicant_info":
                # Get claim from memory
                claim_mem = memory.get_piece(MemoryKey.CLAIM)
                assert isinstance(claim_mem, ClaimMemoryPiece)

                # Parse tool arguments and add claim
                llm_args = json.loads(function_call["arguments"])
                llm_args["claim"] = claim_mem.claim

                # Execute the tool

                tool_result: ToolResult = update_applicant_info.invoke(llm_args)

                logger.info(f"update_applicant_info executed successfully: {tool_result.type}")
                return tool_result
            else:
                logger.warning(f"Unknown tool call: {function_call['name']}")
        else:
            # The line `logger.info("No tool calls found in agent response")` is logging an
            # informational message indicating that no tool calls were found in the response from the
            # agent during the execution of the `execute_applicant_info_update` function. This log
            # message is helpful for tracking the flow of the program and providing insights into the
            # behavior of the application when no tool calls are detected in the agent response.
            logger.info("No tool calls found in agent response")

        logger.info(f"Applicant info update completed for claim {claim_id}: No tool result")
        return None

    except Exception as e:
        logger.error(f"Failed to execute applicant info update for claim {claim_id}: {e}")
        raise


if __name__ == "__main__":
    claim_id = "6849a59274ee334b8f74219d"
    partner_id = None
    header_args = None
    result = execute_applicant_info_update(claim_id, partner_id, header_args)
    print(result)
