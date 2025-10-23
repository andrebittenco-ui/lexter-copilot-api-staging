"""
Shared tools for agents that don't belong to a specific crew.
"""

from langchain_core.tools import tool

from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import send_laas_message_with_audio_support
from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import constants
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, get_stage_description
from lexter_copilot.external_services.sns_alerts import publish_alert, sns_client
from lexter_copilot.schemas.whatsapp import AgentTransferResult, NoFurtherActionResult, SimpleResponseResult, SubAgent, ToolResult, ToolResultType
from lexter_copilot.services.claim_configs.schemas import ClaimConfig

#
# MEMORY MANAGEMENT TOOLS
# Tools for managing conversation memory
#


@tool
def create_reliability_memory(add_memory: str, **kwargs) -> ToolResult:
    """Use isso para transferir para etapa de tomada de decisão se vai ter memória ou não, de desconfiança do cliente.
    Args:
        'add_memory': Pode receber sim ou não.
    """
    logger.info("Getting response if memory is needed")

    if "sim" in add_memory.lower():
        return ToolResult(
            type=ToolResultType.AGENT_TRANSFER,
            content=AgentTransferResult(agent_name=constants.CREATE_RELIABILITY_MEMORY),
        )
    elif "não" in add_memory.lower():
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Não precisa criar memória"),
        )
    else:
        logger.warning(f"Add Memory Reliability Agent had a strange output: {add_memory}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Não precisa criar memória"),
        )


@tool
def create_conflict_resolution(add_memory: str, **kwargs) -> ToolResult:
    """Use isso para transferir para etapa de tomada de decisão se vai ter memória ou não.
    Args:
        'add_memory': Pode receber sim ou não.
    """
    logger.info("Getting response if memory is needed")

    # Extract claim from kwargs
    kwargs_dict = kwargs.get("kwargs", {})
    claim: Claim = kwargs_dict.get("claim")

    if "sim" in add_memory.lower():
        logger.info("Sending Slack notification")

        stage_description = get_stage_description(claim.stage)
        alert_res = publish_alert(
            sns_client=sns_client,
            msg_dict=f"""> :warning: [ATENÇÃO] Cliente atritado
> • Lia está tentando reverter com o agente de resolução de conflito
> • Etapa atual: {stage_description}
> :link: <{urls.claim(claim.id)}|Abrir Chat> | Cliente: {claim.id}""",
            channel_name=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
        )
        logger.info(f"Alert response: {alert_res}")

        return ToolResult(
            type=ToolResultType.AGENT_TRANSFER,
            content=AgentTransferResult(agent_name=constants.CREATE_CONFLICT_RESOLUTION_MEMORY),
        )
    elif "não" in add_memory.lower():
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Não precisa criar memória"),
        )
    else:
        logger.warning(f"Add Conflict Resolution Memory Agent had a strange output: {add_memory}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Não precisa criar memória"),
        )


@tool
def reactivate_claim(should_reactivate: str, closing_message: str = "", **kwargs) -> ToolResult:
    """Use this tool to reactivate an abandoned claim if the user shows interest in continuing with their case.
    Args:
        should_reactivate: Can receive "sim" or "não" indicating if the claim should be reactivated.
        closing_message: Custom message to send to the user when should_reactivate is "não" (optional).
    """
    logger.info(f"Processing claim reactivation decision: {should_reactivate}")

    # Extract claim from kwargs
    kwargs_dict = kwargs.get("kwargs", {})
    claim: Claim = kwargs_dict.get("claim")
    claim_config: ClaimConfig = kwargs_dict.get("claim_config")

    if "sim" in should_reactivate.lower():
        logger.info(f"Reactivating claim {claim.id}")

        if claim.abandonment and claim.abandonment.previous_stage:
            # Reactivate to the previous stage
            try:
                reactivated_claim = laas_client.update_claim_stage(claim_id=claim.id, stage=claim.abandonment.previous_stage)
                logger.info(f"Claim {claim.id} reactivated to stage: {reactivated_claim.stage}")

                # Update the claim in memory so the agent can continue with the updated claim
                memory = kwargs_dict.get("memory")
                if memory and hasattr(memory, "pieces") and "CLAIM" in memory.pieces:
                    memory.pieces["CLAIM"]._claim = reactivated_claim
                    logger.info("Updated claim memory with reactivated claim")

                # Send alert about reactivation
                stage_description = get_stage_description(reactivated_claim.stage)
                alert_res = publish_alert(
                    sns_client=sns_client,
                    msg_dict=f"""> :arrows_counterclockwise: [REATIVAÇÃO] Claim reativado
> • Cliente demonstrou interesse em continuar com o caso
> • Etapa atual: `{stage_description}`
> • Agente atual: `{claim_config.current_agent_name}`
> :link: <{urls.claim(claim.id)}|Abrir Chat> | Cliente: {claim.id}""",
                    channel_name=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
                )
                logger.info(f"Reactivation alert response: {alert_res}")

                if not claim_config.current_agent_name:
                    raise ValueError("Claim config does not have a current agent name")

                return ToolResult(
                    type=ToolResultType.AGENT_TRANSFER,
                    content=AgentTransferResult(agent_name=claim_config.current_agent_name),
                )
            except Exception as e:
                logger.error(f"Error reactivating claim {claim.id}: {e}")
                raise e
        else:
            logger.warning(f"Claim {claim.id} does not have previous stage information for reactivation")
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message="Entendi seu interesse. Vou encaminhar seu caso para nossa equipe avaliar."),
            )
    elif "não" in should_reactivate.lower():
        logger.info(f"User does not want to reactivate claim {claim.id}")

        # Use custom closing message if provided, otherwise use default
        final_message = closing_message.strip() if closing_message.strip() else "Entendo. Caso mude de ideia, estaremos aqui para ajudar."

        # Extract current_agent and header_args from kwargs
        current_agent: SubAgent = kwargs_dict.get("current_agent")
        header_args = kwargs_dict.get("header_args")

        # Send final message to client
        send_laas_message_with_audio_support(
            claim_id=claim.id,
            message_str=final_message,
            agent_name=current_agent.name,
            prefers_audio=claim_config.prefers_audio,
            langfuse_trace_id=header_args.request_id if header_args else None,
            header_args=header_args,
        )
        logger.info(f"Final message sent to client for claim {claim.id}")

        return ToolResult(
            type=ToolResultType.NO_FURTHER_ACTION,
            content=NoFurtherActionResult(message=final_message),
        )
    else:
        raise ValueError(f"Unclear reactivation decision: {should_reactivate}")


ALL_TOOLS = [
    create_reliability_memory,
    create_conflict_resolution,
    reactivate_claim,
]
