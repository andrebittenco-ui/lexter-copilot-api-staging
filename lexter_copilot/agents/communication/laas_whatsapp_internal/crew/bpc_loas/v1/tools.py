import json
from datetime import datetime, timedelta
from inspect import signature
from typing import Optional, Union

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.bpc_loas.v1 import constants
from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import send_laas_message_with_audio_support
from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import tools as shared_tools
from lexter_copilot.agents.communication.laas_whatsapp_internal.utils import (
    convert_docx_to_pdf,
    download_s3_file,
    generate_document_files,
    merge_pdf_files,
    send_docs_signature,
    send_document_notification,
    upload_documents_and_get_urls,
)
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import LAAS_ASSETS_DIR, TMP_DIR
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, ClaimSignableDocumentType, ClaimStage, get_stage_description
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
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
def transfer_to_legal_area_triage(**kwargs) -> ToolResult:
    """Use isso para transferir para Social Security Triage ou para  Maternity Allowance or Death Benefit Pension Triage."""
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.SOCIAL_SECURITY_TRIAGE_AGENT),
    )


@tool
def transfer_to_social_security_triage(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente Social Security Triage."""
    logger.info("Transfering to Social Security Triage")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.SOCIAL_SECURITY_TRIAGE_AGENT),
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
        content=AgentTransferResult(agent_name=constants.CONTRACT_AGENT),
    )


#
# ESCALATION TOOLS
# Tools for escalating the conversation to a human lawyer
#


class EscalateToLawyerInput(BaseModel, extra="allow"):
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

    # Enviar mensagem final ao aplicante
    send_laas_message_with_audio_support(
        claim_id=claim.id,
        message_str="Estou encaminhando nossa conversa para o setor jurídico. Alguém vai entrar em contato o mais breve possível.",
        agent_name=current_agent.name,
        prefers_audio=claim_config.prefers_audio,
        langfuse_trace_id=header_args.request_id,
        header_args=header_args,
    )
    logger.info(f"Final message sent to client for claim {claim.id}")

    # Enviar notificação Slack para o canal de ações necessárias usando send_slack_alert
    stage_description = get_stage_description(claim.stage)
    alert_res = send_claim_slack_alert(
        title="🚨 Lia encaminhou para os advogados 🚨",
        fields=[
            SlackField(title="Etapa atual", value=stage_description),
            SlackField(title="Aplicante", value=claim.requester.name),
            SlackField(title="Resumo", value=flatten_multiline_text(summary)),
        ],
        claim=claim,
        request_id=header_args.request_id,
        agent_name=current_agent.name,
        channel=cfg.external_services.LIA_NEED_ACTION_SLACK_CHANNEL_NAME,
        color_name="red",
    )
    logger.info(f"Slack notification sent: {alert_res}")

    # Retornar NO_FURTHER_ACTION em vez de LAWYER_ACTION
    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message=f"Escalação para advogado processada com sucesso. Resumo: {summary}"),
    )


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


class EscalateAllDocumentsInput(BaseModel, extra="allow"):
    """Input schema for escalating when all documents are collected."""

    message: str = Field(description="Mensagem que será enviada para o cliente")
    summary: str = Field(description="Resumo que será enviado para o advogado")


@tool(args_schema=EscalateAllDocumentsInput)
def escalate_all_documents_colleted(
    message: str,
    summary: str,
    claim: Claim,
    claim_config: ClaimConfig,
    current_agent: SubAgent,
    header_args: HeaderArgs,
    **kwargs,
) -> ToolResult:
    """Chame isso quando terminar de coletar os documentos ou não for mais possível continuar."""
    # Logs informativos no início da função
    logger.info("Escalating all documents collected - executing final actions")
    logger.info("\n=== Document Collection Complete ===")
    logger.info(f"Claim ID: {claim.id}")
    logger.info(f"Summary: {summary}")
    logger.info(f"Client message: {message}")
    logger.info("====================================\n")

    # Disable AI for the claim
    laas_client.disable_claim_ai(claim_id=claim.id)
    logger.info(f"AI disabled for claim {claim.id}")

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

    # Enviar notificação Slack para o canal de ações necessárias
    stage_description = get_stage_description(claim.stage)
    alert_res = send_claim_slack_alert(
        title="📋 Documentos coletados - Análise necessária 📋",
        fields=[
            SlackField(title="Aplicante", value=claim.requester.name),
            SlackField(title="Etapa atual", value=stage_description),
            SlackField(title="Mensagem enviada ao cliente", value=flatten_multiline_text(message)),
        ],
        claim=claim,
        request_id=header_args.request_id,
        agent_name=current_agent.name,
        channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
        color_name="yellow",
    )
    logger.info(f"Slack notification sent: {alert_res}")

    # Retornar NO_FURTHER_ACTION em vez de LAWYER_ACTION
    return ToolResult(
        type=ToolResultType.NO_FURTHER_ACTION,
        content=NoFurtherActionResult(message=f"Documentos coletados com sucesso. Resumo: {summary}"),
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

    # Enviar notificação Slack para o canal de ações necessárias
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


class NotifyAndEscalateInput(BaseModel, extra="allow"):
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

    # Enviar mensagem final ao aplicante usando send_laas_message_with_audio_support()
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
    alert_res = send_claim_slack_alert(
        title="🔔 Lia precisa do envolvimento de Ops",
        fields=[
            SlackField(title="Última mensagem que ativou a ação", value=flatten_multiline_text(message)),
            SlackField(title="Etapa atual", value=stage_description),
        ],
        claim=claim,
        request_id=header_args.request_id,
        agent_name=current_agent.name,
        channel=cfg.external_services.LIA_NEED_ACTION_SLACK_CHANNEL_NAME,
        color_name="red",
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


class RegisterApplicantInfoInput(BaseModel, extra="allow"):
    """Input schema for registering applicant information."""

    applicant_info: Union[dict, str] = Field(
        ..., description="Dict com informações do usuário incluindo name, phone_number, marital_status, occupation, cpf, email, endereço etc."
    )


@tool(args_schema=RegisterApplicantInfoInput)
def register_applicant_info(
    applicant_info: Union[dict, str],
    claim: Claim,
    **kwargs,
) -> ToolResult:
    """Registra informações do cliente no claim."""
    logger.info("Registering applicant info")

    if isinstance(applicant_info, str):
        applicant_info = json.loads(applicant_info)

    if not isinstance(applicant_info, dict):
        raise ValueError("applicant_info must be a dictionary")

    # Update claim requester information using laas_client
    laas_client.update_claim_requester(
        claim_id=claim.id,
        name=applicant_info.get("name"),
        phone_number=applicant_info.get("phone_number"),
        marital_status=applicant_info.get("marital_status"),
        occupation=applicant_info.get("occupation"),
        cpf=applicant_info.get("cpf"),
        rg=applicant_info.get("rg"),
        email=applicant_info.get("email"),
        street_name=applicant_info.get("street_name"),
        house_number=applicant_info.get("house_number"),
        neighborhood=applicant_info.get("neighborhood"),
        zip_code=applicant_info.get("zip_code"),
        city=applicant_info.get("city"),
        state=applicant_info.get("state"),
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


class ApplicantData(BaseModel):
    """Schema para dados do aplicante necessários para geração de contratos."""

    # Dados pessoais obrigatórios
    name: str = Field(..., description="Nome completo do aplicante")
    phone_number: Optional[str] = Field(None, description="Número do telefone do cliente")

    # Dados pessoais opcionais
    marital_status: Optional[str] = Field(None, description="Estado civil do aplicante")
    occupation: Optional[str] = Field(None, description="Profissão do aplicante")
    nationality: Optional[str] = Field(None, description="Nacionalidade do aplicante")
    email: Optional[str] = Field(None, description="Email do aplicante")

    # Documentos
    cpf: Optional[str] = Field(None, description="CPF do aplicante")
    rg: Optional[str] = Field(None, description="Número do RG/CNH do aplicante")

    # Endereço completo
    street_name: Optional[str] = Field(None, description="Nome da rua")
    house_number: Optional[str] = Field(None, description="Número da casa/apartamento")
    complement: Optional[str] = Field(None, description="Complemento do endereço")
    neighborhood: Optional[str] = Field(None, description="Bairro")
    city: Optional[str] = Field(None, description="Cidade")
    state: Optional[str] = Field(None, description="Estado (sigla)")
    zip_code: Optional[str] = Field(None, description="CEP")


class RegisterApplicantInfoAndGenerateContractsInput(BaseModel, extra="allow"):
    """
    Schema para registro de informações do aplicante e geração de contratos.

    Use esta ferramenta quando coletar todas as informações necessárias
    do aplicante para gerar e enviar os contratos para assinatura.
    """

    applicant_data: ApplicantData = Field(..., description="Dados completos do aplicante para geração dos contratos")


@tool(args_schema=RegisterApplicantInfoAndGenerateContractsInput)
def register_applicant_info_and_generate_contracts(
    applicant_data: ApplicantData,
    claim: Claim,
    **kwargs,
) -> ToolResult:
    """
    Registra informações do aplicante e gera contratos para assinatura.

    Use esta ferramenta quando coletar todas as informações necessárias
    do aplicante para gerar e enviar os contratos para assinatura digital.
    """
    logger.info("Registering applicant info and generating contracts")

    # Update claim requester information using laas_client
    try:
        laas_client.update_claim_requester(
            claim_id=claim.id,
            name=applicant_data.name,
            phone_number=applicant_data.phone_number,
            marital_status=applicant_data.marital_status,
            occupation=applicant_data.occupation,
            cpf=applicant_data.cpf,
            rg=applicant_data.rg,
            email=applicant_data.email,
            street_name=applicant_data.street_name,
            house_number=applicant_data.house_number,
            neighborhood=applicant_data.neighborhood,
            zip_code=applicant_data.zip_code,
            city=applicant_data.city,
            state=applicant_data.state,
        )
        logger.info(f"Successfully updated requester information for claim {claim.id}")
    except Exception as e:
        logger.error(f"Failed to update requester information for claim {claim.id}: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Erro ao atualizar informações do cliente. Tente novamente."),
        )

    # Generate document files
    # Convert applicant data to dict for template processing
    applicant_dict = applicant_data.model_dump(exclude_none=True)
    logger.info(f"Using the following applicant info: {applicant_dict}")

    # Define template and output paths
    templates_and_outputs = [
        (
            LAAS_ASSETS_DIR / "documents/contract.docx",
            TMP_DIR / f"{claim.requester.phone}_contract.docx",
        ),
    ]

    # Generate document files from templates
    generated_paths = generate_document_files(applicant_dict, templates_and_outputs)
    logger.info(f"Generated document paths: {generated_paths}")

    # Upload documents and get URLs
    document_urls = upload_documents_and_get_urls(claim.partner_id, generated_paths)

    # Convert docx to pdf
    for doc_type in ["contract"]:
        resp = convert_docx_to_pdf(
            document_urls[doc_type]["url"],
            document_urls[doc_type]["pdf_upload_url"]["url"],
        )
        logger.info(f"Convert docx to pdf response: {resp.json()}")

    # Download pdf files from S3
    contract_pdf_path = download_s3_file(document_urls["contract"]["pdf_upload_url"]["location"])
    pdf_files = [contract_pdf_path]
    logger.debug(f"Downloaded pdf files: {pdf_files}")

    # Send notification about generated contracts to Slack
    send_document_notification(claim.id, document_urls)

    # Send documents for signature
    merged_pdf_path = merge_pdf_files(pdf_files)
    result = send_docs_signature(
        claim.id, claim.requester.phone, claim.requester.name, SignerName.DANIELE_CARREIRA, merged_pdf_path, ClaimSignableDocumentType.CONTRACT
    )  # TODO: Fazer dependendo do tipo de documento enviado

    if result:
        return ToolResult(
            type=ToolResultType.AGENT_TRANSFER,
            content=AgentTransferResult(agent_name=constants.SIGNATURE_GUIDE_AGENT),
        )
    else:
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Erro ao enviar documentos para assinatura."),
        )


class GenerateContractsInput(BaseModel, extra="allow"):
    """Input schema for generating contracts."""

    applicant_data: dict = Field(
        ...,
        description="Dictionary containing user information with keys: name, marital_status, occupation, cpf, rg, street_name, house_number, complement, neighborhood, zip_code, city, state, nationality.",
    )


@tool(args_schema=GenerateContractsInput)
def generate_contracts(applicant_data: dict, claim: Claim, **kwargs) -> ToolResult:
    """Use isso para gerar os contratos do cliente."""
    logger.info("Generating contracts")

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
    generated_paths = generate_document_files(applicant_data, templates_and_outputs)
    logger.info(f"Generated document paths: {generated_paths}")

    # Upload documents and get URLs
    document_urls = upload_documents_and_get_urls(claim.partner_id, generated_paths)

    # Convert docx to pdf
    for doc_type in ["contract"]:
        resp = convert_docx_to_pdf(
            document_urls[doc_type]["url"],
            document_urls[doc_type]["pdf_upload_url"]["url"],
        )
        logger.info(f"Convert docx to pdf response: {resp.json()}")

    # Download pdf files from S3
    contract_pdf_path = download_s3_file(document_urls["contract"]["pdf_upload_url"]["location"])
    pdf_files = [contract_pdf_path]
    logger.debug(f"Downloaded pdf files: {pdf_files}")

    # Send notification about generated contracts to Slack
    send_document_notification(claim.id, document_urls)

    # Send documents for signature
    merged_pdf_path = merge_pdf_files(pdf_files)
    result = send_docs_signature(
        claim.id, claim.requester.phone, claim.requester.name, SignerName.DANIELE_CARREIRA, merged_pdf_path, ClaimSignableDocumentType.CONTRACT
    )  # TODO: Fazer dependendo do tipo de documento enviado

    if result:
        return ToolResult(
            type=ToolResultType.AGENT_TRANSFER,
            content=AgentTransferResult(agent_name=constants.SIGNATURE_GUIDE_AGENT),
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


class CompleteCaseSummaryInput(BaseModel, extra="allow"):
    """Input schema for completing case summary."""

    summary: str = Field(description="Resumo completo do caso gerado")


@tool(args_schema=CompleteCaseSummaryInput)
def complete_case_summary(
    summary: str,
    claim: Claim,
    **kwargs,
) -> ToolResult:
    """Use isso quando o resumo do caso foi gerado com sucesso para finalizar o processo."""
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


# Tool registry configuration
ALL_TOOLS = [
    # Agent transfer tools
    transfer_to_triage_agent,
    transfer_to_legal_area_triage,
    transfer_to_social_security_triage,
    transfer_to_case_summary_lawyer,
    transfer_to_contract_agent,
    # Escalation tools
    escalate_to_lawyer,
    disqualify_and_escalate,
    disqualify_cuz_opt_out,
    escalate_all_documents_colleted,
    notify_and_escalate,
    # Client status tools
    waiting_response_brb,
    move_to_adm_instruction,
    # Applicant information tools
    register_applicant_info,
    register_applicant_info_and_generate_contracts,
    # Document generation tools
    generate_contracts,
    # Utility tools
    date_time_tool,
    # New tool
    complete_case_summary,
] + shared_tools.ALL_TOOLS

# Create tool lookup maps
TOOLS_MAP = {t.name: t for t in ALL_TOOLS}
NO_ARGS_TOOL_NAMES = [t.name for t in ALL_TOOLS if len(signature(t.func).parameters) == 0]
