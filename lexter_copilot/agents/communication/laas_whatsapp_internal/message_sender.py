"""Message sending utilities for LAAS WhatsApp internal agent.

This module handles the sending of custom messages and support documents
to clients via the LAAS system. It provides a cleaner separation of concerns
by breaking down complex message sending logic into focused functions.
"""


import os
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client, laas_documents_pipeline_client
from lexter_copilot.external_services.laas_core.schemas import conversations as conv_schemas
from lexter_copilot.external_services.laas_core.schemas.conversations import MessageType
from lexter_copilot.external_services.laas_core.schemas.templates import TemplateKey
from lexter_copilot.external_services.laas_documents_pipeline.enums import DocumentType
from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.whatsapp import MessageCustomization
from lexter_copilot.services.audio_generation.main import generate_audio_with_fallback
from lexter_copilot.services.support_docs import SupportDoc


def _map_document_type_to_message_type(document_type: Optional[str], file_name: Optional[str] = None) -> MessageType:
    """Map document pipeline type to LAAS message type.

    Args:
        document_type: Type from documents pipeline
        file_name: File name to help determine type if document_type is None

    Returns:
        MessageType: Appropriate message type for LAAS
    """
    if not document_type:
        # Fallback to file extension if document type is not available
        if file_name:
            file_name_lower = file_name.lower()
            if any(ext in file_name_lower for ext in [".mp4", ".mov", ".avi", ".mkv"]):
                return MessageType.VIDEO
            elif any(ext in file_name_lower for ext in [".mp3", ".wav", ".m4a", ".ogg"]):
                return MessageType.AUDIO
            elif any(ext in file_name_lower for ext in [".pdf", ".doc", ".docx", ".txt"]):
                return MessageType.DOCUMENT
        return MessageType.IMAGE  # Default fallback

    # Map document pipeline types to message types
    type_mapping = {
        DocumentType.JPEG: MessageType.IMAGE,
        DocumentType.JPG: MessageType.IMAGE,
        DocumentType.PNG: MessageType.IMAGE,
        DocumentType.TIFF: MessageType.IMAGE,
        DocumentType.PDF_TEXT: MessageType.DOCUMENT,
        DocumentType.PDF_SCAN: MessageType.DOCUMENT,
        DocumentType.DOCX: MessageType.DOCUMENT,
        DocumentType.AUDIO: MessageType.AUDIO,
        DocumentType.VIDEO: MessageType.VIDEO,
        DocumentType.MP4: MessageType.VIDEO,
    }

    # Convert string to enum if needed
    if isinstance(document_type, str):
        try:
            document_type = DocumentType(document_type)
        except ValueError:
            logger.warning(f"Unknown document type: {document_type}")
            return MessageType.IMAGE  # Default fallback

    return type_mapping.get(document_type, MessageType.IMAGE)


def _resolve_support_docs_from_codes(support_docs_codes: List[str], support_docs: Dict[str, SupportDoc]) -> List[SupportDoc]:
    """Convert support doc codes to SupportDoc objects.

    Args:
        support_docs_codes: List of support document codes

    Returns:
        List of valid SupportDoc objects
    """
    support_docs_list: List[SupportDoc] = []
    for code in support_docs_codes:
        if code in support_docs:
            support_docs_list.append(support_docs[code])
        else:
            logger.error(f"Support doc with code '{code}' not found")

    return support_docs_list


def _collect_document_ids(support_docs_list: List[SupportDoc]) -> List[str]:
    """Collect all document IDs from support docs for batch retrieval.

    Args:
        support_docs_list: List of support documents

    Returns:
        List of all document IDs
    """
    all_doc_ids = []
    for support_doc in support_docs_list:
        if support_doc.document_ids:
            all_doc_ids.extend(support_doc.document_ids)
    return all_doc_ids


def _fetch_documents_info(doc_ids: List[str]) -> Dict[str, Dict]:
    """Fetch document information from pipeline to determine types.

    Args:
        doc_ids: List of document IDs to fetch info for

    Returns:
        Dictionary mapping document ID to document info
    """
    docs_info = {}
    if not doc_ids:
        return docs_info

    try:
        docs_response = laas_documents_pipeline_client.get_documents_by_ids(ids=doc_ids)
        docs_data = docs_response.get("Items", []) if isinstance(docs_response, dict) else docs_response
        docs_info = {doc["document_id"]: doc for doc in docs_data}
        logger.info(f"Retrieved info for {len(docs_info)} documents from pipeline")
    except Exception as e:
        logger.warning(f"Error fetching document info from pipeline: {e}")

    return docs_info


def _send_single_document(
    claim_id: str,
    agent_name: str,
    doc_id: str,
    support_doc: SupportDoc,
    message_text: str,
    docs_info: Dict[str, Dict],
    langfuse_trace_id: Optional[str] = None,
) -> bool:
    """Send a single document to the client.

    Args:
        claim_id: The claim ID
        agent_name: The agent name
        doc_id: Document ID to send
        support_doc: Support document object
        message_text: Message text to send (if any)
        docs_info: Dictionary with document information
        langfuse_trace_id: Optional trace ID for Langfuse tracking

    Returns:
        True if successful, False otherwise
    """
    try:
        logger.info(f"Sending support doc '{support_doc.name}' (ID: {doc_id}) to {claim_id}")

        # Determine message type based on document info
        doc_info = docs_info.get(doc_id, {})
        document_type = doc_info.get("type")
        file_name = doc_info.get("name")
        message_type = _map_document_type_to_message_type(document_type, file_name)

        logger.debug(f"Document {doc_id}: type={document_type}, name={file_name}, mapped_type={message_type}")

        response = laas_client.send_message(
            claim_id=claim_id,
            type=message_type,
            body=message_text,
            document_id=doc_id,
            agent_name=agent_name,
            langfuse_trace_id=langfuse_trace_id,
        )

        logger.info(f"Successfully sent support doc message: {response}")
        return True

    except Exception as e:
        logger.error(f"Error sending support doc '{support_doc.code}' with ID '{doc_id}': {e}")
        return False


def _send_support_document_with_message(
    claim_id: str,
    agent_name: str,
    support_doc: SupportDoc,
    message_text: str,
    docs_info: Dict[str, Dict],
    is_first_doc: bool = False,
    langfuse_trace_id: Optional[str] = None,
) -> bool:
    """Send all documents for a support doc with optional message.

    Args:
        claim_id: The claim ID
        agent_name: The agent name
        support_doc: Support document to send
        message_text: Message text to send with first document
        docs_info: Dictionary with document information
        is_first_doc: Whether this is the first document being sent
        langfuse_trace_id: Optional trace ID for Langfuse tracking

    Returns:
        True if at least one document was sent successfully, False otherwise
    """
    if not support_doc.document_ids:
        logger.error(f"No document_id found for support doc '{support_doc.code}' in stage '{cfg.STAGE}'")
        return False

    success_count = 0

    # Send a message for each document ID
    for j, doc_id in enumerate(support_doc.document_ids):
        # Only send message text with the very first document
        current_message = message_text if (is_first_doc and j == 0) else ""

        if _send_single_document(claim_id, agent_name, doc_id, support_doc, current_message, docs_info, langfuse_trace_id):
            success_count += 1

    # Aguarda para garantir ordem correta de envio das mensagens
    if support_doc.wait_time_seconds:
        time.sleep(support_doc.wait_time_seconds)

    return success_count > 0


def send_custom_message(
    claim_id: str,
    agent_name: str,
    msg_customization: MessageCustomization,
    support_docs: Dict[str, SupportDoc],
    langfuse_trace_id: Optional[str] = None,
) -> bool:
    """Send support documents with custom message to client via LaaS server.

    This function handles the complete process of sending support documents:
    1. Validates support doc codes
    2. Fetches document information from the pipeline
    3. Sends each document with appropriate message type
    4. Handles errors gracefully

    Args:
        claim_id: The claim ID to send messages to
        agent_name: The agent name sending the messages
        msg_customization: Configuration for the message and documents
        support_docs: Dictionary of available support documents
        langfuse_trace_id: Optional trace ID for Langfuse tracking

    Returns:
        True if at least one document was sent successfully, False otherwise
    """
    if not msg_customization.support_docs_codes:
        logger.error("No support docs codes provided in message customization")
        return False

    # Step 1: Convert support_docs_codes to SupportDoc objects
    support_docs_list = _resolve_support_docs_from_codes(msg_customization.support_docs_codes, support_docs)

    if not support_docs_list:
        logger.error("No valid support docs found for the provided codes")
        return False

    # Step 2: Collect all document IDs for batch retrieval
    doc_ids = _collect_document_ids(support_docs_list)

    # Step 3: Get document information from pipeline to determine types
    docs_info = _fetch_documents_info(doc_ids)

    # Step 4: Send each support document
    total_success = False
    for i, support_doc in enumerate(support_docs_list):
        try:
            success = _send_support_document_with_message(
                claim_id=claim_id,
                agent_name=agent_name,
                support_doc=support_doc,
                message_text=msg_customization.message,
                docs_info=docs_info,
                is_first_doc=(i == 0),
                langfuse_trace_id=langfuse_trace_id,
            )
            if success:
                total_success = True

        except Exception as e:
            logger.error(f"Error sending support doc '{support_doc.code}': {e}")
            continue

    logger.info(f"Completed sending {len(support_docs_list)} support documents")
    return total_success


def _get_time_since_last_user_message(claim_id: str) -> Optional[timedelta]:
    """Get the time elapsed since the last user message.

    Args:
        claim_id: The claim ID to check messages for

    Returns:
        Time elapsed since last user message, or None if unable to determine
    """
    try:
        messages_response = laas_client.get_messages(claim_id=claim_id, limit="20")
        last_user_msg = None

        for msg in reversed(messages_response.messages):
            if msg.role == "user":
                last_user_msg = msg
                break

        if last_user_msg:
            current_time = datetime.now(last_user_msg.datetime_obj.tzinfo)
            time_since_last_user = current_time - last_user_msg.datetime_obj
            logger.debug(f"Time since last user message: {time_since_last_user}")
            return time_since_last_user

    except Exception as e:
        logger.warning(f"Could not retrieve last user message for claim {claim_id}: {e}")

    return None


def _should_use_reactivation_template(time_since_last_user: Optional[timedelta]) -> bool:
    """Determine if we should use the reactivation template based on time elapsed.

    Args:
        time_since_last_user: Time elapsed since last user message

    Returns:
        True if we should use the reactivation template
    """
    # Check if more than 23 hours 45 minutes (1425 minutes) since last user message
    return time_since_last_user is not None and time_since_last_user > timedelta(minutes=1425)


def _send_template_message(claim_id: str, clean_content: str, agent_name: str, langfuse_trace_id: Optional[str] = None):
    """Send a template message.

    Args:
        claim_id: The claim ID to send the message to
        clean_content: The cleaned message content
        agent_name: The name of the agent sending the message
        langfuse_trace_id: Optional trace ID for Langfuse tracking

    """
    # Clean any message break markers and other formatting markers
    clean_content = clean_content.replace("|||", " ").strip()
    # Remove multiple spaces and normalize whitespace
    clean_content = re.sub(r"\s+", " ", clean_content)

    laas_client.send_template_message(
        claim_id=claim_id,
        template_key=TemplateKey.REACTIVATE_CHAT,
        message=clean_content,
        agent_name=agent_name,
        skip_ai_trigger=True,
        langfuse_trace_id=langfuse_trace_id,
    )


def _send_media_message(
    claim_id: str,
    clean_content: str,
    agent_name: str,
    document_id: str,
    message_type: conv_schemas.MessageType,
    langfuse_trace_id: Optional[str] = None,
) -> None:
    """Send a media message with document attachment.

    Args:
        claim_id: The claim ID to send the message to
        clean_content: The cleaned message content
        agent_name: The name of the agent sending the message
        document_id: The document ID for the attachment
        message_type: The type of media message
        langfuse_trace_id: Optional trace ID for Langfuse tracking
    """
    logger.info(f"Sending {message_type.value} message with document {document_id}")
    laas_client.send_message(
        claim_id=claim_id,
        type=message_type,
        body=clean_content if clean_content else None,
        document_id=document_id,
        agent_name=agent_name,
        langfuse_trace_id=langfuse_trace_id,
    )


def _send_audio_message(
    claim_id: str,
    message_str: str,
    agent_name: str,
    langfuse_trace_id: Optional[str] = None,
    provider: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> None:
    """Send an audio message by generating audio and uploading it.

    Args:
        claim_id: The claim ID to send the message to
        message_str: The message content
        agent_name: The name of the agent sending the message
        langfuse_trace_id: Optional trace ID for Langfuse tracking
        provider: Optional specific audio provider to use (chirp3, elevenlabs, gemini_pro, gemini_flash, openai)
        header_args: Optional header arguments to use

    """
    temp_audio_path = generate_audio_with_fallback(message_str, provider=provider, header_args=header_args)

    try:
        # Upload audio using upload_and_wait_document
        audio_doc = laas_documents_pipeline_client.upload_document(
            fpath=temp_audio_path,
            body_in=UploadDocument(
                partner_id=claim_id,
                user_id="audio_agent",
                skip_processing=True,
            ),
        )

        logger.info("Sending audio message")
        laas_client.send_message(
            claim_id=claim_id,
            type=conv_schemas.MessageType.AUDIO,
            body=message_str,
            document_id=audio_doc["document_id"],
            agent_name=agent_name,
            langfuse_trace_id=langfuse_trace_id,
        )
    except Exception as e:
        error_msg = f"Error sending audio message for claim {claim_id}: {str(e)}"
        logger.error(error_msg)
        claim_url = urls.claim(claim_id)

        # Create footer string with agent name and claim URL
        footer_agent_str = f"Enviado por {agent_name}" if agent_name else None
        footer_claim_str = f"<{claim_url}|👉 Abrir Claim>" if claim_url else None
        footer_str = " • ".join([part for part in [footer_agent_str, footer_claim_str] if part])

        # Create the Slack message
        title = "❌ Falha ao enviar mensagem de áudio"
        fields = [
            SlackField(title="Claim", value=f"<{claim_url}|👉 Abrir Claim>"),
            SlackField(title="Agente", value=agent_name),
            SlackField(title="Erro", value=str(e)),
        ]

        attachment = SlackAttachment(
            fallback=title,
            color_name="red",
            fields=fields,
            footer=footer_str,
        )

        slack_message = SlackMessage(text=title, attachments=[attachment])

        send_slack_message(slack_message, cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME)
        raise e
    finally:
        # Clean up temporary file
        if temp_audio_path.exists():
            os.unlink(temp_audio_path)


def _send_text_message(
    claim_id: str,
    clean_content: str,
    agent_name: str,
    message_break_marker: str = "|||",
    time_between_messages: int = 1,
    langfuse_trace_id: Optional[str] = None,
) -> None:
    """Send a regular text message, handling message breaks.

    Args:
        claim_id: The claim ID to send the message to
        clean_content: The cleaned message content
        agent_name: The name of the agent sending the message
        message_break_marker: The marker to use to break the message
        time_between_messages: The time to wait between messages in seconds
        langfuse_trace_id: Optional trace ID for Langfuse tracking
    """
    logger.info("Sending text message")

    # Split message if break marker is present
    if message_break_marker in clean_content:
        parts = [part.strip() for part in clean_content.split(message_break_marker) if part.strip()]

        for part in parts:
            laas_client.send_message(
                claim_id=claim_id,
                type=conv_schemas.MessageType.TEXT,
                body=part,
                agent_name=agent_name,
                langfuse_trace_id=langfuse_trace_id,
            )
            if part != parts[-1]:  # Don't sleep after last message
                time.sleep(time_between_messages)
    else:
        laas_client.send_message(
            claim_id=claim_id,
            type=conv_schemas.MessageType.TEXT,
            body=clean_content,
            agent_name=agent_name,
            langfuse_trace_id=langfuse_trace_id,
        )


def send_laas_message_with_audio_support(
    claim_id: str,
    message_str: str,
    agent_name: str,
    prefers_audio: bool = False,
    document_id: Optional[str] = None,
    message_type: Optional[conv_schemas.MessageType] = None,
    message_break_marker: str = "|||",
    time_between_messages: int = 1,
    langfuse_trace_id: Optional[str] = None,
    provider: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> None:
    """Send message via LaaS client with enhanced support for audio, attachments, and template handling.

    Args:
        claim_id: The claim ID to send the message to
        message_str: The text content of the message
        agent_name: The name of the agent sending the message
        prefers_audio: Whether the user prefers audio messages
        document_id: Optional document ID for attachments
        message_type: Optional message type override (for attachments)
        langfuse_trace_id: Optional trace ID for Langfuse tracking
        provider: Optional specific audio provider to use (chirp3, elevenlabs, gemini_pro, gemini_flash, openai)
    """
    logger.info(f"Sending message via LaaS client: {message_str}")

    # Get time since last user message to check for long delays
    time_since_last_user = _get_time_since_last_user_message(claim_id)

    # Clean the message content
    message_str = clean_interview_message(message_str)

    # Check if we should use reactivation template for long delays
    if _should_use_reactivation_template(time_since_last_user):
        logger.info(f"Long delay detected ({time_since_last_user}), sending with reactivation template")
        _send_template_message(claim_id, message_str, agent_name, langfuse_trace_id)
        return

    # Handle attachments/media messages
    if document_id and message_type:
        _send_media_message(claim_id, message_str, agent_name, document_id, message_type, langfuse_trace_id)
        return

    # Handle audio messages
    if prefers_audio:
        _send_audio_message(claim_id, message_str, agent_name, langfuse_trace_id, provider, header_args)
        return

    # Default: send text message
    _send_text_message(claim_id, message_str, agent_name, message_break_marker, time_between_messages, langfuse_trace_id)


def clean_interview_message(message_str: str) -> str:
    return re.sub(r"(?:###|\*\*\*) Grupo \d+:", "", message_str)


if __name__ == "__main__":
    claim_id = "684307550dfad8c3d22f4414"
    agent_name = "TestAgent"
    message = "Edneia, com todas essas informações, já gerei o contrato de prestação de serviços. Ele foi enviado para o seu WhatsApp. Esse contrato serve para garantir seus direitos e deixar tudo bem explicado entre você e o escritório. Recomendo que leia com atenção para entender todas as condições. Se surgir qualquer dúvida, pode me perguntar antes de assinar, tá bom? Estou aqui para te ajudar. Agora, vou te explicar como assinar digitalmente. Você vai receber uma mensagem da Authentic LTDA no WhatsApp, que é nossa parceira para assinaturas digitais seguras. Siga este passo a passo. 1. Abra a conversa da Authentic LTDA. 2. Clique em Assinar documento. 3. Preencha seu nome, CPF e data de nascimento. 4. Clique em Continuar e depois em Avançar. 5. Confira os dados e finalize clicando em Assinar. Assim que assinar, me avise por aqui, por favor. Se precisar de ajuda durante o processo, é só chamar."

    send_laas_message_with_audio_support(
        claim_id=claim_id,
        message_str=message,
        agent_name=agent_name,
        prefers_audio=True,
        provider="chirp3",
    )
