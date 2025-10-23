from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.dossie_generator import (
    generate_dossie_markdown_content,
    prepare_dossie_output,
)
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_documents_pipeline_client
from lexter_copilot.memory.pieces import ClaimMemoryPiece
from lexter_copilot.schemas.whatsapp import NoFurtherActionResult, ToolResult, ToolResultType
from lexter_copilot.services.laas_assistant import crud
from lexter_copilot.services.laas_assistant.actions import SendSlackNotificationAction, send_slack_notification
from lexter_copilot.services.laas_assistant.schemas import ActionStatus, FileReference, MessageResultData, ThreadMessageEnhanced

assistant_table = get_assistant_table()


class GenerateDossieInput(BaseModel):
    """Input schema for generating dossie."""

    claim_id: str = Field(description="ID do caso/processo")

    class Config:
        extra = "allow"


@tool(args_schema=GenerateDossieInput)
def generate_claim_dossie(
    claim_id: str,
    thread_msg: ThreadMessageEnhanced,
    claim_mem: ClaimMemoryPiece,
    **kwargs,
) -> ToolResult:
    """Gera um dossiê completo de um processo específico.

    Args:
        claim_id: ID do caso/processo

    Returns:
        ToolResult com NO_FURTHER_ACTION após processar completamente o dossiê
    """
    # claim_id = args["claim_id"]
    # thread_msg = args["thread_msg"]
    # claim_mem = args["claim_mem"]

    try:
        claim = claim_mem.claim
        # Obter informações do claim
        partner_id = claim.partner_id
        user_id = thread_msg.user_id

        # Obter informações do requester se disponível
        requester_info = claim.requester.model_dump(exclude_none=True)

        # Gerar documento do dossiê
        dossie_document_id = prepare_dossie_output(claim_id=claim_id)
        dossie_doc: dict = laas_documents_pipeline_client.get_document(dossie_document_id, add_location_get_url=True)
        dossie_url = dossie_doc["location_get_url"]

        # Preparar conteúdo da resposta usando a função do dossie_generator
        content = generate_dossie_markdown_content(claim=claim, requester_info=requester_info)
        file_references = [FileReference(document_id=dossie_document_id, label="Dossiê + Anexos")]

        # Criar ação de notificação Slack
        additional_info = {"Acessar Dossiê": dossie_url, "Acessar Caso": urls.claim(claim_id)}

        notification_action = SendSlackNotificationAction(
            message="Novo dossiê gerado",
            channel_name=cfg.external_services.LIA_DOCUMENTS_SLACK_CHANNEL_NAME,
            status=ActionStatus.PENDING,
            message_type="AVISO",
            additional_info=additional_info,
            context={
                "user_id": user_id,
                "partner_id": partner_id,
            },
        )
        notification_action = send_slack_notification(notification_action)

        # Criar resultado final
        result = MessageResultData(
            markdown_content=content,
            actions=[notification_action],
            files=file_references,
        )

        # Marcar mensagem como processada com resultado
        crud.mark_message_processed_with_result(
            assistant_table,
            thread_id=thread_msg.thread_id,
            message_id=thread_msg.message_id,
            result=result,
        )

        logger.info(f"Dossie generated successfully for claim {claim_id} with document ID {dossie_document_id}")

        return ToolResult(
            type=ToolResultType.NO_FURTHER_ACTION,
            content=NoFurtherActionResult(message="Dossiê gerado e processado com sucesso"),
        )

    except Exception as e:
        logger.error(f"Error generating dossie for claim {claim_id}: {e}")
        raise RuntimeError(f"Failed to generate dossie: {str(e)}") from e


# List of all dossie generation tools
DOSSIE_GENERATION_TOOLS = [
    generate_claim_dossie,
]
