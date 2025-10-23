import json
import os
from datetime import datetime, timedelta
from inspect import signature
from typing import Union

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.auxilio_maternidade.v1 import constants
from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import send_laas_message_with_audio_support
from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import tools as shared_tools
from lexter_copilot.agents.communication.laas_whatsapp_internal.utils import (
    convert_docx_to_pdf,
    download_s3_file,
    generate_document_files,
    send_docs_signature,
    send_document_notification,
    upload_documents_and_get_urls,
)
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import LAAS_ASSETS_DIR, TMP_DIR
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, ClaimSignableDocumentType, ClaimStage, get_stage_description
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
from lexter_copilot.external_services.sns_alerts import publish_alert, sns_client
from lexter_copilot.logic.autentique import SignerName
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import AgentTransferResult, NoFurtherActionResult, SimpleResponseResult, SubAgent, ToolResult, ToolResultType
from lexter_copilot.services.claim_configs.schemas import ClaimConfig
from lexter_copilot.simple_utils import flatten_multiline_text

#
# AGENT TRANSFER TOOLS
# Tools for transferring the conversation to different agents
#


@tool
def transfer_to_triage_agent(**kwargs) -> ToolResult:
    """Use isso para fazer transferir para o agente de triagem"""
    logger.info("Transfering to TA")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.TRIAGE_AGENT),
    )


@tool
def transfer_to_auxilio_maternidade_triage(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente Auxilio Maternidade Triage."""
    logger.info("Transfering to Auxilio Maternidade Triage")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.AUXILIO_MATERNIDADE_TRIAGE_AGENT),
    )


@tool
def transfer_to_case_summary_lawyer(**kwargs) -> ToolResult:
    """Use isso quando todas as informações estiverem completas para gerar um resumo para o advogado."""
    logger.info("Transfering to Case Summary Lawyer")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.CASE_SUMMARY_LAWYER),
    )


@tool
def transfer_to_contract_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente Contract Agent."""
    logger.info("Transfering to Contract Agent")

    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(
            agent_name=constants.CONTRACT_AGENT,
        ),
    )


#
# ESCALATION TOOLS
# Tools for escalating the conversation to a human lawyer
#


class EscalateToLawyerInput(BaseModel):
    """Input schema for escalating to lawyer."""

    summary: str = Field(description="Explique para o advogado o motivo de escalar para ele")


@tool(args_schema=EscalateToLawyerInput)
def escalate_to_lawyer(
    summary: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando o cliente solicitar falar com advogado, humano ou atendente."""

    # Logs informativos no início da função
    logger.info("Escalating to lawyer - executing final actions")
    logger.info("\n=== Escalation Report ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Summary: {summary}")
    logger.info("=========================\n")

    # Enviar mensagem final ao cliente
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str="Estou encaminhando nossa conversa para o setor jurídico. Alguém vai entrar em contato o mais breve possível.",
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Final message sent to client for claim {claim.id}")

    # Prepare responsible person info
    assignees_users = laas_client.get_users([a.id for a in claim.assignees])
    assignees_str = " | ".join([f"{u.name} ({u.email})" for u in assignees_users])

    # Enviar notificação Slack para o canal de ações necessárias
    stage_description = get_stage_description(claim.stage)
    alert_res = publish_alert(
        sns_client=sns_client,
        msg_dict=f"""> :rotating_light: [AÇÃO] Lia encaminhou para os advogados
> • Resumo: {summary}
> • Etapa atual: {stage_description}
> :bust_in_silhouette: Responsáveis: {assignees_str}
> :link: <{urls.claim(claim.id)}|Abrir Chat>""",
        channel_name=cfg.external_services.LIA_NEED_ACTION_SLACK_CHANNEL_NAME,
    )
    logger.info(f"Slack notification sent: {alert_res}")

    # Retornar NO_FURTHER_ACTION em vez de LAWYER_ACTION
    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message=f"Escalação para advogado processada com sucesso. Resumo: {summary}"),
    )


class DisqualifyAndEscalateInput(BaseModel):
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
        alert_res = publish_alert(
            sns_client=sns_client,
            msg_dict=f"""> :information_source: [AVISO] Claim desqualificado
> • Motivo: Cliente não atende aos requisitos
> • Resumo: {summary}
> • Etapa atual: {stage_description}
> :link: <{urls.claim(claim.id)}|Abrir Chat> | Cliente: {claim.id}""",
            channel_name=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
        )
        logger.info(f"Slack notification sent: {alert_res}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(
            message=f"Claim {claim.id} desqualificado. Cliente não atende aos requisitos. Mensagem final enviada ao cliente e notificação enviada ao Slack."
        ),
    )


class DisqualifyOptOutInput(BaseModel):
    """Input schema for opt-out disqualification."""

    message: str = Field(description="Mensagem que será enviada para o cliente")
    summary: str = Field(description="Resumo que será enviado para o advogado")


@tool(args_schema=DisqualifyOptOutInput)
def disqualify_cuz_opt_out(
    message: str,
    summary: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando a pessoa decidir SAIR do atendimento."""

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
        alert_res = publish_alert(
            sns_client=sns_client,
            msg_dict=f"""> :information_source: [AVISO] Claim abandonado por opt-out
> • Motivo: Cliente decidiu sair do atendimento
> • Resumo: {summary}
> • Etapa atual: {stage_description}
> :link: <{urls.claim(claim.id)}|Abrir Chat> | Cliente: {claim.id}""",
            channel_name=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
        )
        logger.info(f"Slack notification sent: {alert_res}")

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

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(
            message=f"Claim {claim.id} abandonado por opt-out. Mensagem final enviada ao cliente e notificação enviada ao Slack."
        ),
    )


class EscalateAllDocumentsInput(BaseModel):
    """Input schema for escalating when all documents are collected."""

    message: str = Field(description="Mensagem que será enviada para o cliente")
    summary: str = Field(description="Resumo que será enviado para o advogado")


@tool(args_schema=EscalateAllDocumentsInput)
def escalate_all_documents_collected(
    message: str,
    summary: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando o cliente assinar a procuração."""

    logger.info("Escalating final - executing final actions")
    logger.info("\n=== Final Escalation ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Summary: {summary}")
    logger.info(f"Client message: {message}")
    logger.info("====================================\n")

    # Disable AI for the claim
    laas_client.disable_claim_ai(claim_id=claim.id)
    logger.info(f"AI disabled for claim {claim.id}")

    # Enviar mensagem final ao cliente
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str=message,
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Final message sent to client for claim {claim.id}")

    # Prepare responsible person info
    assignees_users = laas_client.get_users([a.id for a in claim.assignees])
    assignees_str = " | ".join([f"{u.name} ({u.email})" for u in assignees_users])

    # Enviar notificação Slack para o canal de ações necessárias
    stage_description = get_stage_description(claim.stage)
    alert_res = publish_alert(
        sns_client=sns_client,
        msg_dict=f"""> :rotating_light: [AÇÃO] Documentos coletados - Análise necessária
> • Resumo: {summary}
> • Etapa atual: {stage_description}
> :bust_in_silhouette: Responsáveis: {assignees_str}
> :link: <{urls.claim(claim.id)}|Abrir Chat>""",
        channel_name=cfg.external_services.LIA_NEED_ACTION_SLACK_CHANNEL_NAME,
    )
    logger.info(f"Slack notification sent: {alert_res}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message="Procuração assinada com sucesso. Resumo: {summary}"),
    )


class MoveToAdmInstructionInput(BaseModel, extra="allow"):
    """Input schema for moving to administrative instruction."""

    client_message: str = Field(description="Mensagem de agradecimento e finalização a ser enviada cliente")


@tool(args_schema=MoveToAdmInstructionInput)
def move_to_adm_instruction(
    client_message: str,
    claim: Claim,
    laas_messages_mem: LaasMessagesMemoryPiece,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Use isso para transferir para o agente Adm Instructions."""

    logger.info("Transfering to Adm Instructions")

    last_user_message_str = laas_messages_mem.last_user_message.content if laas_messages_mem.last_user_message else ""

    # Update the claim stage to "Administrative Case Instruction"
    laas_client.update_claim_stage(
        claim_id=claim.id,
        stage=ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION,
    )
    logger.info(f"Updated claim stage to 'Administrative Case Instruction' for claim {claim.id}")

    # Send Slack notification
    stage_description = get_stage_description(claim.stage)
    alert_res = send_claim_slack_alert(
        title="📝 Cliente transferido para Instrução Administrativa 📝",
        fields=[
            SlackField(title="Aplicante", value=claim.requester.name),
            SlackField(title="Etapa atual", value=stage_description),
            SlackField(title="Última mensagem do cliente", value=flatten_multiline_text(last_user_message_str)),
            SlackField(title="Mensagem enviada ao cliente", value=flatten_multiline_text(client_message)),
        ],
        claim=claim,
        request_id=header_args.request_id,
        agent_name=current_agent.name,
        channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
        color_name="yellow",
    )
    logger.info(f"Slack notification sent: {alert_res}")

    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(
            agent_name=constants.ASK_DOCS_TO_CLIENT_AGENT,
            formatted_message="Transferring to the Administrative Case Instruction agent.",
        ),
    )


#
# CLIENT STATUS TOOLS
# Tools for handling client status updates
#


class WaitingResponseInput(BaseModel):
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


class NotifyAndEscalateInput(BaseModel):
    """Input schema for notify and escalate."""

    message: str = Field(description="Mensagem final para a conversa com o cliente")


@tool(args_schema=NotifyAndEscalateInput)
def notify_and_escalate(
    message: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Use isso para transferir para etapa de tomada de decisão se vai ter memória ou não."""

    # Adicionar logs informativos no início da função
    logger.info("Processing notify_and_escalate - executing final actions")
    logger.info("\n=== Notify and Escalate ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Message: {message}")
    logger.info(f"Partner ID: {claim.partner_id}")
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
    logger.info(f"Final message sent to client for claim {claim.id}")

    # Enviar notificação Slack para o canal de ações necessárias
    stage_description = get_stage_description(claim.stage)
    alert_res = publish_alert(
        sns_client=sns_client,
        msg_dict=f"""> :rotating_light: [AÇÃO] Lia precisa do envolvimento de Ops
> • Última mensagem que ativou a ação: {message}
> • Etapa atual: {stage_description}
> :link: <{urls.claim(claim.id)}|Abrir Chat> | Cliente: {claim.id}""",
        channel_name=cfg.external_services.LIA_NEED_ACTION_SLACK_CHANNEL_NAME,
    )
    logger.info(f"Slack notification sent: {alert_res}")

    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message=f"Notificação enviada com sucesso. Resumo: {message}"),
    )


#
# APPLICANT INFORMATION TOOLS
# Tools for managing applicant information
#


class RegisterApplicantInfoInput(BaseModel):
    """Input schema for registering applicant information."""

    applicant_info: Union[dict, str] = Field(
        description="Dict com informações do usuário incluindo name, phone_number, marital_status, occupation, cpf, email, endereço etc."
    )


@tool(args_schema=RegisterApplicantInfoInput)
def register_applicant_info(
    applicant_info: Union[dict, str],
    claim: Claim,
    **kwargs,
) -> ToolResult:
    """Registra informações do cliente no claim."""

    logger.info("Registering applicant info")

    # Convert string to dict if needed
    if isinstance(applicant_info, str):
        try:
            applicant_info_dict = json.loads(applicant_info)
        except json.JSONDecodeError:
            logger.error(f"Failed to parse applicant_info string: {applicant_info}")
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message="Error: Invalid applicant_info format"),
            )
    else:
        applicant_info_dict = applicant_info

    # Update claim requester information using laas_client
    laas_client.update_claim_requester(
        claim_id=claim.id,
        name=applicant_info_dict.get("name"),
        phone_number=applicant_info_dict.get("phone_number"),
        marital_status=applicant_info_dict.get("marital_status"),
        occupation=applicant_info_dict.get("occupation"),
        cpf=applicant_info_dict.get("cpf"),
        rg=applicant_info_dict.get("rg"),
        email=applicant_info_dict.get("email"),
        street_name=applicant_info_dict.get("street_name"),
        house_number=applicant_info_dict.get("house_number"),
        neighborhood=applicant_info_dict.get("neighborhood"),
        zip_code=applicant_info_dict.get("zip_code"),
        city=applicant_info_dict.get("city"),
        state=applicant_info_dict.get("state"),
    )

    logger.info(f"Successfully updated requester information for claim {claim.id}")
    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(message="Success: Applicant information updated successfully"),
    )


#
# DOCUMENT GENERATION TOOLS
# Tools for generating and handling documents
#


class ApplicantDataInput(BaseModel):
    """Input schema for applicant data."""

    name: str = Field(description="Nome completo do cliente")
    marital_status: str = Field(description="Estado civil do cliente")
    occupation: str = Field(description="Ocupação do cliente")
    cpf: str = Field(description="CPF do cliente")
    rg: str = Field(description="RG do cliente")
    street_name: str = Field(description="Nome da rua")
    house_number: str = Field(description="Número da casa")
    complement: str = Field(default="", description="Complemento do endereço")
    neighborhood: str = Field(description="Bairro")
    zip_code: str = Field(description="CEP")
    city: str = Field(description="Cidade")
    state: str = Field(description="Estado")
    nationality: str = Field(description="Nacionalidade")


class GenerateContractsInput(BaseModel, extra="allow"):
    """Input schema for generating contracts."""

    applicant_data: dict = Field(
        ...,
        description="Dictionary containing user information with keys: name, marital_status, occupation, cpf, rg, street_name, house_number, complement, neighborhood, zip_code, city, state, nationality.",
    )


@tool(args_schema=GenerateContractsInput)
def generate_contracts(applicant_data: dict, claim: Claim, **kwargs) -> ToolResult:
    """Use isso para gerar o contrato de prestação de serviços do cliente.

    Args:
        applicant_data: Dados do cliente
        claim: Objeto do claim
    """
    logger.info("Generating contract")

    if "applicant_data" in applicant_data:
        applicant_data = applicant_data["applicant_data"]

    logger.info(f"Using the following applicant info: {applicant_data}")

    # Define template and output paths
    templates_and_outputs = [
        (
            LAAS_ASSETS_DIR / "documents/contract.docx",
            TMP_DIR / f"{claim.requester.phone}_contract.docx",
        ),
    ]

    # Generate document files from templates
    generated_path = generate_document_files(applicant_data, templates_and_outputs)
    logger.info(f"Generated document path: {generated_path}")

    # Upload documents and get URLs
    document_urls = upload_documents_and_get_urls(claim.partner_id, generated_path)

    # Convert docx to pdf
    logger.info("Converting docx to pdf")
    resp = convert_docx_to_pdf(
        document_urls["contract"]["url"],
        document_urls["contract"]["pdf_upload_url"]["url"],
    )
    logger.info(f"Convert docx to pdf response: {resp.json()}")

    # Download pdf files from S3
    pdf_path = download_s3_file(document_urls["contract"]["pdf_upload_url"]["location"])
    pdf_files = [pdf_path]
    logger.debug(f"Downloaded pdf files: {pdf_files}")

    # Send notification about generated contracts to Slack
    send_document_notification(claim.id, document_urls)

    # Send documents for signature
    result = send_docs_signature(
        claim_id=claim.id,
        requester_phone=claim.requester.phone,
        requester_name=claim.requester.name,
        partner_name=SignerName.DANIELE_CARREIRA,
        document_path=pdf_path,
        document_type=ClaimSignableDocumentType.CONTRACT,
    )

    if result:
        return ToolResult(
            type=ToolResultType.AGENT_TRANSFER,
            content=AgentTransferResult(agent_name=constants.CONTRACT_SIGNATURE_GUIDE_AGENT),
        )
    else:
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Erro ao enviar documentos para assinatura."),
        )


class GenerateProxyInput(BaseModel):
    """Input schema for generating proxy document."""

    applicant_data: dict = Field(
        description="Dictionary containing user information with keys: name, marital_status, occupation, cpf, rg, street_name, house_number, complement, neighborhood, zip_code, city, state, nationality"
    )


@tool(args_schema=GenerateProxyInput)
def generate_proxy(
    applicant_data: dict,
    claim: Claim,
    **kwargs,
) -> ToolResult:
    """Use isso para gerar a procuração do cliente."""

    logger.info("Generating proxy")

    if "applicant_data" in applicant_data:
        applicant_data = applicant_data["applicant_data"]

    logger.info(f"Using the following applicant info: {applicant_data}")

    # Define template and output paths
    templates_and_outputs = [
        (
            LAAS_ASSETS_DIR / "documents/carreira_proxy.docx",
            TMP_DIR / f"{claim.requester.phone}_proxy.docx",
        ),
    ]

    # Generate document files from templates
    generated_path = generate_document_files(applicant_data, templates_and_outputs)
    logger.info(f"Generated document path: {generated_path}")

    # Upload documents and get URLs
    document_urls = upload_documents_and_get_urls(claim.partner_id, generated_path)

    # Convert docx to pdf
    resp = convert_docx_to_pdf(
        document_urls["url"],
        document_urls["pdf_upload_url"]["url"],
    )
    logger.info(f"Convert docx to pdf response: {resp.json()}")

    # Download pdf files from S3
    pdf_path = download_s3_file(document_urls["pdf_upload_url"]["location"])
    logger.debug(f"Downloaded pdf files: {pdf_path}")

    # Send notification about generated documents to Slack
    send_document_notification(claim.id, document_urls)

    # Send documents for signature
    result = send_docs_signature(
        claim_id=claim.id,
        requester_phone=claim.requester.phone,
        requester_name=claim.requester.name,
        partner_name=SignerName.DANIELE_CARREIRA,
        document_path=pdf_path,
        document_type=ClaimSignableDocumentType.PROXY,
    )

    if result:
        return ToolResult(
            type=ToolResultType.AGENT_TRANSFER,
            content=AgentTransferResult(agent_name=constants.PROXY_SIGNATURE_GUIDE_AGENT),
        )
    else:
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Erro ao enviar documentos para assinatura."),
        )


#
# UTILITY TOOLS
# Miscellaneous utility tools
#


class CreateResponseMessageInput(BaseModel):
    """Input schema for creating response message."""

    message: str = Field(description="Texto da mensagem de resposta")


@tool(args_schema=CreateResponseMessageInput)
def create_response_message(message: str, **kwargs) -> ToolResult:
    """Cria uma mensagem de resposta para o assistente."""

    from lexter_copilot.core.database import get_assistant_table
    from lexter_copilot.services.laas_assistant import crud
    from lexter_copilot.services.laas_assistant.schemas import MessageRole

    # Get the thread ID (session_id) from environment variables
    # These are set by the Agent class in __init__.py
    thread_id = os.environ.get("SESSION_ID")
    if not thread_id:
        logger.error("SESSION_ID environment variable not set")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Error: SESSION_ID not available"),
        )

    user_id = "assistant"  # Using "assistant" as the user_id for assistant responses

    # Save the assistant response to the thread
    a_table = get_assistant_table()
    crud.create_thread_message(
        table=a_table,
        thread_id=thread_id,
        role=MessageRole.ASSISTANT,
        user_id=user_id,
        content=message,
    )

    logger.info(f"Created assistant response message in thread {thread_id}")

    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(message=message),
    )


class CompleteCaseSummaryInput(BaseModel, extra="allow"):
    """Input schema for completing case summary."""

    summary: str = Field(description="Resumo completo do caso gerado")


@tool(args_schema=CompleteCaseSummaryInput)
def complete_case_summary(summary: str, claim: Claim, **kwargs) -> ToolResult:
    """Use isso quando o resumo do caso foi gerado com sucesso para finalizar o processo.

    Args:
        'summary': Resumo completo do caso gerado.
    """
    # Decide automaticamente se transfere para negociação ou encaminha diretamente para advogado.
    logger.info("Completing case summary process")

    # Update claim stage to COMMERCIAL_CLOSURE
    laas_client.update_claim_stage(
        claim_id=claim.id,
        stage=ClaimStage.COMMERCIAL_CLOSURE,
    )
    logger.info(f"Updated claim {claim.id} stage to COMMERCIAL_CLOSURE")

    # Transfer to negotiation agent with a client message
    logger.info("Transferring to Negotiation Agent after summary.")

    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.NEGOTIATION_AGENT),
    )


@tool
def date_time_tool(**kwargs) -> ToolResult:
    """Use isso para obter a data e hora atual no Brasil."""
    logger.info("Getting date and time in Brazil timezone")
    # Brazil is UTC-3
    brazil_time = datetime.now() - timedelta(hours=3)
    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(message=brazil_time.strftime("%Y/%m/%d %H:%M:%S")),
    )


# Tool registry configuration
ALL_TOOLS = [
    # Agent transfer tools
    transfer_to_triage_agent,
    transfer_to_auxilio_maternidade_triage,
    transfer_to_case_summary_lawyer,
    transfer_to_contract_agent,
    # Escalation tools
    escalate_to_lawyer,
    disqualify_and_escalate,
    disqualify_cuz_opt_out,
    escalate_all_documents_collected,
    notify_and_escalate,
    # Client status tools
    waiting_response_brb,
    move_to_adm_instruction,
    # Applicant information tools
    register_applicant_info,
    # Document generation tools
    generate_contracts,
    generate_proxy,
    # Utility tools
    date_time_tool,
    create_response_message,
    complete_case_summary,
] + shared_tools.ALL_TOOLS

# Create tool lookup maps
TOOLS_MAP = {t.name: t for t in ALL_TOOLS}
NO_ARGS_TOOL_NAMES = [t.name for t in ALL_TOOLS if len(signature(t).parameters) == 0]
