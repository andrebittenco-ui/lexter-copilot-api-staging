from inspect import signature

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.concierge.v1 import constants
from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import send_laas_message_with_audio_support
from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import tools as shared_tools
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, ClaimStage, get_stage_description
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import AgentTransferResult, NoFurtherActionResult, SubAgent, ToolResult, ToolResultType
from lexter_copilot.services.claim_configs.schemas import ClaimConfig
from lexter_copilot.simple_utils import flatten_multiline_text

#
# AGENT TRANSFER TOOLS
# Tools for transferring the conversation to different agents
#


@tool
def transfer_to_specialized_triage_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de triagem especializado."""
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.SPECIALIZED_TRIAGE_AGENT),
    )


#
# ESCALATION TOOLS
# Tools for escalating the conversation to a human lawyer
#


class DisqualifyAndEscalateInput(BaseModel, extra="allow"):
    """Input schema for disqualifying and escalating."""

    message: str = Field(description="Mensagem que será enviada para o cliente")
    summary: str = Field(description="Resumo que será enviado para o advogado")


@tool(args_schema=DisqualifyAndEscalateInput)
def disqualify_and_escalate(
    message: str,
    summary: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando a pessoa não tiver os requisitos."""
    logger.info("Processing disqualification and escalation...")
    logger.info("\n=== Disqualification Report ===")
    logger.info(f"Summary: {summary}")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Partner ID: {claim.partner_id}")
    logger.info("===============================\n")

    # Abandon the claim
    laas_client.abandon_claim(claim_id=claim.id, reason="DESQUALIFICADO")
    logger.info(f"Claim {claim.id} abandoned successfully due to disqualification")

    # Send final message to client
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str=message,
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Final message sent to client for claim {claim.id}")

    # Send Slack notification if claim is not in screening stage
    if claim.stage != ClaimStage.SCREENING:
        stage_description = get_stage_description(claim.stage)
        alert_res = send_claim_slack_alert(
            title="⚠️ Claim desqualificado ⚠️",
            fields=[
                SlackField(title="Motivo", value="Aplicante não atende aos requisitos"),
                SlackField(title="Aplicante", value=claim.requester.name),
                SlackField(title="Etapa atual", value=stage_description),
                SlackField(title="Resumo", value=flatten_multiline_text(summary)),
            ],
            claim=claim,
            request_id=header_args.request_id,
            agent_name=current_agent.name,
            channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
            color_name="yellow",
        )
        logger.info(f"Slack notification sent: {alert_res}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(
            message=f"Claim {claim.id} desqualificado. Aplicante não atende aos requisitos. Mensagem final enviada ao aplicante e notificação enviada ao Slack."
        ),
    )


class DisqualifyCuzOptOutInput(BaseModel, extra="allow"):
    """Input schema for disqualifying because the applicant opted out."""

    message: str = Field(description="Mensagem que será enviada para o cliente")
    summary: str = Field(description="Resumo que será enviado para o advogado")


@tool(args_schema=DisqualifyCuzOptOutInput)
def disqualify_cuz_opt_out(
    message: str,
    summary: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    laas_messages_mem: LaasMessagesMemoryPiece,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando a pessoa decidir SAIR do atendimento."""

    last_user_message_str = laas_messages_mem.last_user_message.content if laas_messages_mem.last_user_message else ""

    logger.info("Processing opt-out...")
    logger.info("\n=== Opt-out Report ===")
    logger.info(f"Summary: {summary}")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Partner ID: {claim.partner_id}")
    logger.info("======================\n")

    # Abandon the claim
    laas_client.abandon_claim(claim_id=claim.id, reason="OPT_OUT")
    logger.info(f"Claim {claim.id} abandoned successfully due to opt-out")

    # Send Slack notification if claim is not in screening stage
    if claim.stage != ClaimStage.SCREENING:
        stage_description = get_stage_description(claim.stage)
        alert_res = send_claim_slack_alert(
            title="🚪 Claim abandonado por opt-out 🚪",
            fields=[
                SlackField(title="Motivo", value="Aplicante decidiu sair do atendimento"),
                SlackField(title="Aplicante", value=claim.requester.name),
                SlackField(title="Etapa atual", value=stage_description),
                SlackField(title="Última mensagem do cliente", value=flatten_multiline_text(last_user_message_str)),
            ],
            claim=claim,
            request_id=header_args.request_id,
            agent_name=current_agent.name,
            channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
            color_name="yellow",
        )
        logger.info(f"Slack notification sent: {alert_res}")

    # Enviar mensagem final ao aplicante
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str=message,
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Final message sent to applicant for claim {claim.id}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(
            message=f"Claim {claim.id} abandonado por opt-out. Mensagem final enviada ao aplicante e notificação enviada ao Slack."
        ),
    )


#
# CLIENT STATUS TOOLS
# Tools for handling client status updates
#


class WaitingResponseInput(BaseModel, extra="allow"):
    """Input schema for waiting response."""

    message: str = Field(description="Mensagem de follow-up que será enviada para o cliente, incluindo orientação para retornar quando puder")


@tool(args_schema=WaitingResponseInput)
def waiting_response_brb(
    message: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando a pessoa falar que responde depois."""
    # Adicionar logs informativos no início da função
    logger.info("Processing waiting_response_brb - client will respond later")
    logger.info("\n=== Waiting Response BRB ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Message: {message}")
    logger.info("===========================\n")

    # Enviar mensagem final ao cliente usando send_laas_message_with_audio_support()
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str=message,
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Follow-up message sent to client for claim {claim.id}")

    # TODO: Criar uma task no serviço a ser criado de tasks que permitirá entrar em contato com FUP depois de um certo tempo

    # Retornar ToolResultType.NO_FURTHER_ACTION com NoFurtherActionResult
    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message="Mensagem de follow-up enviada para o cliente. Cliente irá responder depois."),
    )


class SendResponseInput(BaseModel, extra="allow"):
    """Input schema for sending response to client."""

    message: str = Field(description="Mensagem que será enviada para o cliente")


@tool(args_schema=SendResponseInput)
def send_response(
    message: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Use isso para enviar uma resposta ao cliente."""
    logger.info("Processing send_response")
    logger.info("\n=== Send Response ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Message: {message}")
    logger.info("====================\n")

    # Enviar mensagem ao cliente usando send_laas_message_with_audio_support()
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str=message,
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Response message sent to client for claim {claim.id}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message="Resposta enviada para o cliente."),
    )


class CompleteSpecializedTriageInput(BaseModel, extra="allow"):
    """Input schema for completing specialized triage."""

    message: str = Field(description="Mensagem que será enviada para o cliente")


@tool(args_schema=CompleteSpecializedTriageInput)
def complete_specialized_triage(
    message: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Use isso quando a triagem especializada estiver completa e pronta para seguir para o comercial."""
    logger.info("Completing specialized triage process")
    logger.info("\n=== Specialized Triage Complete ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Partner ID: {claim.partner_id}")
    logger.info("===================================\n")

    # Send response to client
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str=message,
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Response message sent to client for claim {claim.id}")

    # Update claim stage to COMMERCIAL_CLOSURE
    laas_client.update_claim_stage(
        claim_id=claim.id,
        stage=ClaimStage.COMMERCIAL_CLOSURE,
    )
    logger.info(f"Updated claim {claim.id} stage to COMMERCIAL_CLOSURE")

    # Send Slack notification
    stage_description = get_stage_description(ClaimStage.COMMERCIAL_CLOSURE)
    alert_res = send_claim_slack_alert(
        title="✅ Triagem especializada concluída ✅",
        fields=[
            SlackField(title="Aplicante", value=claim.requester.name),
            SlackField(title="Nova etapa", value=stage_description),
            SlackField(title="Status", value="Triagem especializada finalizada com sucesso"),
        ],
        claim=claim,
        request_id=header_args.request_id,
        agent_name=current_agent.name,
        channel=cfg.external_services.ALERTAS_CONCIERGE_SLACK_CHANNEL_NAME,
        color_name="green",
    )
    logger.info(f"Slack notification sent: {alert_res}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(
            message=f"Triagem especializada concluída para claim {claim.id}. Stage atualizado para COMMERCIAL_CLOSURE e notificação enviada ao Slack."
        ),
    )


# Tool registry configuration
ALL_TOOLS = [
    transfer_to_specialized_triage_agent,
    disqualify_and_escalate,
    disqualify_cuz_opt_out,
    waiting_response_brb,
    send_response,
    complete_specialized_triage,
] + shared_tools.ALL_TOOLS

# Create tool lookup maps
TOOLS_MAP = {t.name: t for t in ALL_TOOLS}
NO_ARGS_TOOL_NAMES = [t.name for t in ALL_TOOLS if len(signature(t.func).parameters) == 0]
