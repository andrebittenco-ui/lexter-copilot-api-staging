from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client, laas_documents_pipeline_client
from lexter_copilot.external_services.laas_core.schemas.claims import Assignee, Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import Media
from lexter_copilot.external_services.laas_core.schemas.conversations import Message as LaasMessage
from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.memory.pieces import DictMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece


def generate_dossie_markdown_content(claim: Optional[Claim] = None, requester_info: Optional[Dict[str, Any]] = None) -> str:
    """Generate formatted markdown content for dossie delivery.

    Args:
        claim: Claim object with process information
        requester_info: Dictionary with requester information

    Returns:
        str: Formatted markdown content for the dossie response
    """
    generation_date = datetime.now().strftime("%d/%m/%Y às %H:%M")

    content_parts = ["# DOSSIÊ PROCESSUAL DISPONÍVEL\n", "Seu dossiê completo foi compilado e está pronto para download.\n"]

    if claim:
        content_parts.extend(
            [
                _build_process_summary(claim),
                _build_requester_section(claim.requester),
                _build_assignees_section(claim.assignees),
                _build_dates_section(claim),
                _build_tags_section(claim.tags),
                _build_notes_section(claim.last_note_content),
            ]
        )

    content_parts.append(f"*Gerado em {generation_date} | Contém toda documentação e anexos do processo*")

    return "\n".join(filter(None, content_parts))


def _build_process_summary(claim: Claim) -> str:
    """Build the process summary section."""
    if not claim:
        return ""

    summary_lines = ["**RESUMO DO PROCESSO:**"]

    process_fields = [
        ("Benefício", _get_benefit_description(claim.benefit) if claim.benefit else None),
        ("Tipo", _get_type_description(claim.type) if claim.type else None),
        ("Estágio", _get_stage_description(claim.stage) if claim.stage else None),
        ("Status", _get_status_description(claim.status) if claim.status else None),
    ]

    for label, value in process_fields:
        if value:
            summary_lines.append(f"• {label}: {value}")

    return "\n".join(summary_lines) + "\n" if len(summary_lines) > 1 else ""


def _build_requester_section(requester) -> str:
    """Build the requester information section."""
    if not requester:
        return ""

    lines = ["\n**REQUERENTE:**", f"• Nome: {requester.name}", f"• Telefone: {requester.phone}"]

    optional_fields = [
        ("CPF", requester.cpf),
        ("RG", requester.rg),
        ("Email", requester.email),
        ("Estado Civil", requester.marital_status),
        ("Ocupação", requester.occupation),
    ]

    for label, value in optional_fields:
        if value:
            lines.append(f"• {label}: {value}")

    # Add address if available
    address = _build_address_string(requester)
    if address:
        lines.append(f"• Endereço: {address}")

    return "\n".join(lines)


def _build_address_string(requester) -> str:
    """Build address string from requester data."""
    if not requester:
        return ""

    address_fields = [
        requester.street_name,
        requester.house_number,
        requester.neighborhood,
        requester.city,
        requester.state,
        f"CEP: {requester.zip_code}" if requester.zip_code else None,
    ]

    return ", ".join(filter(None, address_fields))


def _build_assignees_section(assignees: List[Assignee]) -> str:
    """Build the assignee section."""
    if not assignees:
        return ""
    assignees_users = laas_client.get_users([a.id for a in assignees])
    assignees_str = " | ".join([f"{a.name} ({a.email})" for a in assignees_users])

    return f"\n**RESPONSÁVEIS:**\n• {assignees_str}"


def _build_dates_section(claim: Claim) -> str:
    """Build the important dates section."""
    if not claim:
        return ""

    lines = ["\n**DATAS IMPORTANTES:**"]

    date_fields = [
        ("Processo criado", claim.created_at),
        ("Primeiro contato", claim.first_contact),
        ("Último contato", claim.last_contact),
    ]

    for label, date_value in date_fields:
        if date_value:
            formatted_date = _format_date_safely(date_value)
            lines.append(f"• {label}: {formatted_date}")

    return "\n".join(lines) if len(lines) > 1 else ""


def _build_tags_section(tags) -> str:
    """Build the tags section."""
    if not tags:
        return ""

    lines = ["\n**TAGS:**"]
    lines.extend(f"• {tag.name}" for tag in tags)

    return "\n".join(lines)


def _build_notes_section(last_note_content: Optional[str]) -> str:
    """Build the last note section."""
    if not last_note_content:
        return ""

    return f"\n**ÚLTIMA ANOTAÇÃO:**\n{last_note_content}"


def _format_date_safely(date_str: str) -> str:
    """Safely format a date string."""
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00")).strftime("%d/%m/%Y às %H:%M")
    except Exception:
        return date_str


def _get_stage_description(stage: str) -> str:
    """Get user-friendly description for claim stage."""
    stage_descriptions = {
        "SCREENING": "Triagem",
        "COMMERCIAL_CLOSURE": "Fechamento comercial",
        "ADMINISTRATIVE_CASE_INSTRUCTION": "Instrução do caso administrativo",
        "ADMINISTRATIVE_FILING": "Protocolo administrativo (entrega do processo ao órgão responsável)",
        "IN_ADMINISTRATIVE_PROCESS": "Em processo administrativo",
        "ADMINISTRATIVE_REJECTION": "Indeferimento administrativo",
        "COMMERCIAL_RENEGOTIATION": "Renegociação comercial",
        "JUDICIAL_CASE_INSTRUCTION": "Instrução do caso judicial",
        "JUDICIAL_FILING": "Protocolo judicial (ajuizamento da ação)",
        "IN_JUDICIAL_PROCESS": "Em processo judicial",
        "JUDICIAL_REJECTION": "Indeferimento judicial",
        "IN_JUDICIAL_EXECUTION": "Em execução judicial",
        "IN_COLLECTION": "Em cobrança",
        "ABANDONED": "Abandonado",
    }
    return stage_descriptions.get(stage, stage)


def _get_status_description(status: str) -> str:
    """Get user-friendly description for claim status."""
    status_descriptions = {"ACTIVE": "Ativo", "ARCHIVED": "Arquivado", "PENDING_APPROVAL": "Aguardando aprovação"}
    return status_descriptions.get(status, status)


def _get_benefit_description(benefit: str) -> str:
    """Get user-friendly description for benefit type."""
    benefit_descriptions = {
        "BPC_LOAS": "BPC/LOAS",
        "RETIREMENT_BY_CONTRIBUTION": "Aposentadoria por Contribuição",
        "RETIREMENT_BY_AGE": "Aposentadoria por Idade",
        "SPECIAL_RETIREMENT": "Aposentadoria Especial",
        "MATERNITY_SALARY": "Salário Maternidade",
        "DEATH_PENSION": "Pensão por Morte",
        "RECLUSION_AID": "Auxílio Reclusão",
        "DISABILITY_AID": "Auxílio Doença",
        "ACCIDENT_AID": "Auxílio Acidente",
        "DISABILITY_RETIREMENT": "Aposentadoria por Invalidez",
        "OTHER": "Outro",
    }
    return benefit_descriptions.get(benefit, benefit)


def _get_type_description(claim_type: str) -> str:
    """Get user-friendly description for claim type."""
    type_descriptions = {
        "ELDERLY": "Idoso",
        "PCD": "Pessoa com Deficiência",
        "OTHER": "Outro",
    }
    return type_descriptions.get(claim_type, claim_type)


def prepare_dossie_output(
    claim_id: str,
) -> str:
    """Generate dossie output with laas messages history and attached documents.

    Args:
        partner_id: The partner ID
        claim_id: The claim ID
        claim: Optional Claim object with complete process information
        requester_info: Optional dictionary with requester information

    Returns:
        The document ID for the generated dossie

    Raises:
        ValueError: If partner_id or claim_id is empty
        RuntimeError: If dossie generation fails
    """
    logger.info(f"Starting dossie generation for claim_id: {claim_id}")

    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    try:
        # Load messages and organize media documents
        laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        laas_messages_str = laas_messages_mem.get_info()
        logger.debug(f"Loaded {len(laas_messages_mem.laas_messages)} messages")

        docs_by_mimetype = _organize_media_documents(laas_messages_mem.laas_messages)
        logger.debug(f"Organized documents into {len(docs_by_mimetype)} mime type categories")

        # Generate HTML content sections
        logger.debug("Generating HTML content sections")
        doc_urls_html = _generate_documents_html(docs_by_mimetype)
        claim_info_html = _generate_claim_info_html(claim)
        applicant_info_html = _generate_applicant_info_html(claim, claim.requester.model_dump(exclude_none=True))
        last_note_html = _generate_last_note_html(claim)
        abandonment_html = _generate_abandonment_html(claim)

        logger.debug("Generating conversation and attachments summary")
        # conversation_and_attachments_summary_html = _generate_conversation_and_attachments_summary_html(laas_messages_mem.laas_messages, docs_by_mimetype)
        conversation_and_attachments_summary_html = _generate_conversation_and_attachments_summary_html(laas_messages_str, docs_by_mimetype)
        # Create complete HTML document
        html_content = _create_html_document(
            claim_id,
            partner_id,
            claim_info_html,
            applicant_info_html,
            conversation_and_attachments_summary_html,
            last_note_html,
            abandonment_html,
            laas_messages_str,
            doc_urls_html,
        )

        # Upload and return document ID
        logger.info("Uploading dossie document")
        document_id = _upload_dossie_document(html_content, partner_id, claim_id)
        logger.info(f"Successfully uploaded dossie document with ID: {document_id}")
        return document_id

    except ValueError:
        # Re-raise ValueError as-is
        raise
    except Exception as e:
        logger.error(f"Error generating dossie: {e}")
        raise RuntimeError(f"Failed to generate dossie: {str(e)}") from e


def _organize_media_documents(laas_messages: List[LaasMessage]) -> Dict[str, List[Tuple[Media, LaasMessage]]]:
    """Organize documents by mime type from laas messages."""
    docs_by_mimetype: Dict[str, List[Tuple[Media, LaasMessage]]] = defaultdict(list)

    # Get messages with attachments - media and document_id are guaranteed by filter
    media_messages = [msg for msg in laas_messages if msg.media is not None and msg.media.document_id]

    for msg in media_messages:
        # Since we filtered above, msg.media is guaranteed to be not None
        media = msg.media
        if media is not None:  # Type guard for static analysis
            # Use mime_type directly - Pydantic schema shows it's Optional[str] with default None
            mime_type = media.mime_type or "unknown"
            docs_by_mimetype[mime_type].append((media, msg))

    return docs_by_mimetype


def _generate_documents_html(docs_by_mimetype: Dict[str, List[Tuple[Media, LaasMessage]]]) -> str:
    """Generate HTML for documents section grouped by mime type."""
    if not docs_by_mimetype:
        return "<p class='no-documents'>Nenhum documento anexado</p>"

    doc_urls_html = ""
    for mime_type, docs_with_msgs in docs_by_mimetype.items():
        # Format mime type for display
        display_type = mime_type.split("/")[-1].upper() if "/" in mime_type else mime_type.upper()

        doc_urls_html += f"<h3 class='mime-type-header'>{display_type}</h3>"
        doc_urls_html += "<ul class='document-list'>"
        doc_urls_html += "".join([_format_document_item(doc, msg) for doc, msg in docs_with_msgs])
        doc_urls_html += "</ul>"

    return doc_urls_html


def _format_document_item(doc: Media, msg: LaasMessage) -> str:
    """Format a single document item in HTML."""
    # Use the timestamp_str property from the Message schema
    timestamp_str = msg.timestamp_str

    message_content = f'<div class="document-message">{msg.body}</div>' if msg.body else ""

    return f"""<li class='document-item'>
        <a href="#" target="_blank" class="document-link">
            {doc.file_name}
            <span class="document-id">ID: {doc.document_id}</span>
        </a>
        <div class="document-metadata">
            <span class="document-sender">Enviado por: Usuário</span>
            <span class="document-date">Data: {timestamp_str}</span>
            {message_content}
        </div>
    </li>"""


def _generate_conversation_and_attachments_summary_html(laas_messages_str: str, docs_by_mimetype: Dict[str, List[Tuple[Media, LaasMessage]]]) -> str:
    """Generate HTML for conversation and attachments summary section."""
    # Import logger at the beginning
    from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.agents import AGENT_MAP, constants

    if not laas_messages_str:
        logger.info("No messages or documents to summarize")
        return ""

    logger.info(f"Starting conversation summary generation with {len(laas_messages_str)} messages and {len(docs_by_mimetype)} document types")

    try:
        logger.debug("Creating memory structure for agent")

        # Create memory structure for the agent
        memory = AgentMemory()

        # Add LAAS messages memory piece
        logger.debug(f"Formatted {len(laas_messages_str)} messages for memory")

        laas_messages_piece = DictMemoryPiece(
            key="LAAS_MESSAGES",
            data={"messages": laas_messages_str},
            info_header="Histórico da Conversa e Documentos",
            format_preferred="text",
        )
        memory.pieces[laas_messages_piece.key] = laas_messages_piece

        # Add documents memory piece
        docs_info = {}
        for mime_type, docs_with_msgs in docs_by_mimetype.items():
            display_type = mime_type.split("/")[-1].upper() if "/" in mime_type else mime_type.upper()
            docs_info[display_type] = [
                {"file_name": doc.file_name, "document_id": doc.document_id, "message_body": msg.body or "", "timestamp": msg.timestamp_str}
                for doc, msg in docs_with_msgs
            ]

        logger.debug(f"Organized {sum(len(docs) for docs in docs_by_mimetype.values())} documents by {len(docs_by_mimetype)} mime types")

        docs_by_mimetype_piece = DictMemoryPiece(
            key="DOCS_BY_MIMETYPE",
            data=docs_info,
            info_header="Documentos Relevantes",
            format_preferred="text",
        )
        memory.pieces[docs_by_mimetype_piece.key] = docs_by_mimetype_piece

        # Get the conversation summary agent
        agent_name = constants.CONVERSATION_AND_ATTACHMENTS_SUMMARY_DOSSIER_AGENT
        logger.debug(f"Getting agent: {agent_name}")

        agent = AGENT_MAP[agent_name]

        # Create LLM instance
        logger.debug("Creating LLM instance")
        llm = create_chat_openai(
            model=agent.model,
            max_tokens=agent.max_tokens,
            temperature=agent.temperature,
        )

        # Prepare messages for the agent
        logger.debug("Preparing LLM messages")
        llm_messages = []
        for prompt_msg in agent.complete_prompt:
            content = prompt_msg["content"]

            # Replace memory placeholders
            for mem_key, mem_piece in memory.pieces.items():
                # Fix linter error: handle both MemoryKey enum and string keys
                if isinstance(mem_key, str):
                    mem_key_str = mem_key
                elif hasattr(mem_key, "value"):
                    mem_key_str = mem_key.value
                else:
                    mem_key_str = str(mem_key)

                placeholder = f"{{{{/memory/{mem_key_str}}}}}"
                if placeholder in content:
                    logger.debug(f"Replacing placeholder {placeholder} with memory piece {mem_key_str}")
                    content = content.replace(placeholder, mem_piece.get_info())

            llm_messages.append({"role": prompt_msg["role"], "content": content})

        logger.debug(f"Prepared {len(llm_messages)} messages for LLM")
        logger.debug(f"LLM messages: {llm_messages}")

        # Invoke the agent
        logger.info("Invoking conversation summary agent")
        response = llm.invoke(llm_messages)
        summary_text = response.content

        logger.debug(f"Agent response length: {len(summary_text)} characters")
        logger.debug(f"Agent response preview: {summary_text[:200]}...")

        # Generate HTML content
        html_content = f"""<div class='container'>
            <h2>Resumo do Caso</h2>
            <div class='summary-content'>{summary_text}</div>
        </div>"""

        logger.info("Successfully generated conversation summary HTML")
        return html_content

    except Exception as e:
        logger.error(f"Error generating conversation summary: {e}")
        logger.exception("Full traceback:")
        # Fallback to simple format if agent invocation fails
        return f"""<div class='container'>
            <h2>Resumo do Caso</h2>
            <div class='summary-content'>
                <p>Erro ao gerar resumo automatizado. Histórico de conversa disponível na seção abaixo.</p>
                <p><strong>Erro:</strong> {str(e)}</p>
            </div>
        </div>"""


def _generate_claim_info_html(claim: Optional[Claim]) -> str:
    """Generate HTML for claim information section."""
    if not claim:
        return ""

    html = "<div class='container'><h2>Informações do Processo</h2><table class='info-table'>"

    # Basic claim information
    claim_fields = [
        ("Benefício", _get_benefit_description(claim.benefit) if claim.benefit else None),
        ("Tipo", _get_type_description(claim.type) if claim.type else None),
        ("Estágio", _get_stage_description(claim.stage) if claim.stage else None),
        ("Status", _get_status_description(claim.status) if claim.status else None),
    ]

    for label, value in claim_fields:
        if value:
            html += f"<tr><td><strong>{label}:</strong></td><td>{value}</td></tr>"

    # Add date fields
    html += _add_date_fields_to_table(claim)

    # Add assignee and tags
    if claim.assignees:
        assignees_users = laas_client.get_users([a.id for a in claim.assignees])
        assignees_str = " | ".join([f"{u.name} ({u.email})" for u in assignees_users])
        html += f"<tr><td><strong>Responsáveis:</strong></td><td>{assignees_str}</td></tr>"

    if claim.tags:
        tags_str = ", ".join([tag.name for tag in claim.tags])
        html += f"<tr><td><strong>Tags:</strong></td><td>{tags_str}</td></tr>"

    html += "</table></div>"
    return html


def _add_date_fields_to_table(claim: Claim) -> str:
    """Add formatted date fields to the HTML table."""
    html = ""
    date_fields = [
        ("Processo criado", claim.created_at),
        ("Primeiro contato", claim.first_contact),
        ("Último contato", claim.last_contact),
    ]

    for label, date_value in date_fields:
        if date_value:
            formatted_date = _format_date_safely(date_value)
            html += f"<tr><td><strong>{label}:</strong></td><td>{formatted_date}</td></tr>"

    return html


def _generate_applicant_info_html(claim: Optional[Claim], requester_info: Optional[Dict[str, Any]]) -> str:
    """Generate HTML for applicant information section."""
    requester = claim.requester if claim else None

    if not requester and not requester_info:
        return ""

    html = "<div class='container'><h2>Informações do Requerente</h2><table class='info-table'>"

    if requester:
        html += _format_claim_requester(requester)
    elif requester_info:
        html += _format_requester_info(requester_info)

    html += "</table></div>"
    return html


def _format_claim_requester(requester) -> str:
    """Format claim requester information."""
    html = f"<tr><td><strong>Nome:</strong></td><td>{requester.name}</td></tr>"
    html += f"<tr><td><strong>Telefone:</strong></td><td>{requester.phone}</td></tr>"

    optional_fields = [
        ("CPF", requester.cpf),
        ("RG", requester.rg),
        ("Email", requester.email),
        ("Estado Civil", requester.marital_status),
        ("Ocupação", requester.occupation),
    ]

    for label, value in optional_fields:
        if value:
            html += f"<tr><td><strong>{label}:</strong></td><td>{value}</td></tr>"

    # Add address information
    address_parts = _build_address_parts(requester)
    if address_parts:
        html += f"<tr><td><strong>Endereço:</strong></td><td>{', '.join(address_parts)}</td></tr>"

    return html


def _build_address_parts(requester) -> List[str]:
    """Build address parts list from requester data."""
    address_parts = []
    fields = [
        requester.street_name,
        requester.house_number,
        requester.neighborhood,
        requester.city,
        requester.state,
    ]

    for field in fields:
        if field:
            address_parts.append(field)

    if requester.zip_code:
        address_parts.append(f"CEP: {requester.zip_code}")

    return address_parts


def _format_requester_info(requester_info: Dict[str, Any]) -> str:
    """Format requester info fallback data."""
    html = ""
    for key, value in requester_info.items():
        if value and value not in ["unknown", "desconhecido"] and key != "phone_number":
            display_key = key.replace("_", " ").capitalize()
            html += f"<tr><td><strong>{display_key}:</strong></td><td>{value}</td></tr>"
    return html


def _generate_last_note_html(claim: Optional[Claim]) -> str:
    """Generate HTML for last note section."""
    if not claim or not claim.last_note_content:
        return ""

    return f"""<div class='container'>
        <h2>Última Anotação</h2>
        <div class='note-content'>{claim.last_note_content}</div>
    </div>"""


def _generate_abandonment_html(claim: Optional[Claim]) -> str:
    """Generate HTML for abandonment information."""
    if not claim or not claim.abandonment:
        return ""

    return f"""<div class='container'>
        <h2>Informações de Abandono</h2>
        <table class='info-table'>
            <tr><td><strong>Motivo:</strong></td><td>{claim.abandonment.reason}</td></tr>
            <tr><td><strong>Data:</strong></td><td>{claim.abandonment.date}</td></tr>
            <tr><td><strong>Estágio anterior:</strong></td><td>{_get_stage_description(claim.abandonment.previous_stage)}</td></tr>
        </table>
    </div>"""


def _create_html_document(
    claim_id: str,
    partner_id: str,
    claim_info_html: str,
    applicant_info_html: str,
    conversation_and_attachments_summary_html: str,
    last_note_html: str,
    abandonment_html: str,
    laas_messages_str: str,
    doc_urls_html: str,
) -> str:
    """Create the complete HTML document."""
    return f"""
        <!DOCTYPE html>
        <html lang="pt-BR">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Dossiê - {claim_id}</title>
            <style>
                {_get_css_styles()}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Dossiê de Atendimento</h1>
                    <span class="timestamp">Gerado em: {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}</span>
                </div>
                <p><strong>ID do Processo:</strong> {claim_id}</p>
                <p><strong>Partner ID:</strong> {partner_id}</p>
            </div>

            {claim_info_html}
            {applicant_info_html}
            {conversation_and_attachments_summary_html}
            {last_note_html}
            {abandonment_html}

            <div class="container">
                <h2>Histórico de Conversa</h2>
                <pre>{laas_messages_str}</pre>
            </div>

            <div class="container">
                <h2>Documentos Anexados</h2>
                {doc_urls_html}
            </div>
        </body>
        </html>
        """


def _get_css_styles() -> str:
    """Get CSS styles for the HTML document."""
    return """
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    line-height: 1.6;
                    color: #333;
                    max-width: 1000px;
                    margin: 0 auto;
                    padding: 20px;
                    background-color: #f9f9f9;
                }
                h1, h2 {
                    color: #2c3e50;
                    border-bottom: 2px solid #ecf0f1;
                    padding-bottom: 10px;
                }
                h3.mime-type-header {
                    color: #34495e;
                    margin-top: 20px;
                    margin-bottom: 10px;
                    font-size: 16px;
                    background-color: #edf2f7;
                    padding: 8px 12px;
                    border-radius: 4px;
                }
                .container {
                    background-color: #fff;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    padding: 25px;
                    margin-bottom: 30px;
                }
                .summary-content {
                    background-color: #f8f9fa;
                    border: 1px solid #e9ecef;
                    border-radius: 4px;
                    padding: 15px;
                    white-space: pre-wrap;
                    font-size: 14px;
                    line-height: 1.5;
                }
                pre {
                    background-color: #f8f9fa;
                    border: 1px solid #e9ecef;
                    border-radius: 4px;
                    padding: 15px;
                    white-space: pre-wrap;
                    font-size: 14px;
                    overflow-x: auto;
                }
                .document-list {
                    list-style-type: none;
                    padding: 0;
                }
                .document-item {
                    margin-bottom: 12px;
                    padding: 10px;
                    background-color: #f1f8ff;
                    border-radius: 4px;
                    transition: background-color 0.2s;
                }
                .document-item:hover {
                    background-color: #e3f2fd;
                }
                .document-link {
                    color: #0366d6;
                    text-decoration: none;
                    display: block;
                    font-weight: 500;
                }
                .document-id {
                    font-size: 12px;
                    color: #666;
                    display: block;
                    margin-top: 4px;
                }
                .document-metadata {
                    margin-top: 8px;
                    font-size: 13px;
                    color: #555;
                    border-top: 1px solid #e1e4e8;
                    padding-top: 8px;
                }
                .document-sender, .document-date {
                    display: block;
                    margin-bottom: 3px;
                }
                .document-message {
                    margin-top: 6px;
                    padding: 6px;
                    background-color: #f6f8fa;
                    border-radius: 3px;
                    font-style: italic;
                }
                .no-documents {
                    font-style: italic;
                    color: #666;
                }
                .header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                .timestamp {
                    font-size: 14px;
                    color: #666;
                }
                .info-table {
                    width: 100%;
                    border-collapse: collapse;
                }
                .info-table td {
                    padding: 8px;
                    border-bottom: 1px solid #eee;
                }
                .info-table tr:last-child td {
                    border-bottom: none;
                }
                .note-content {
                    background-color: #f8f9fa;
                    border: 1px solid #e9ecef;
                    border-radius: 4px;
                    padding: 15px;
                    font-style: italic;
                }
    """


def _upload_dossie_document(html_content: str, partner_id: str, claim_id: str) -> str:
    """Upload the dossie document and return document ID."""
    import tempfile
    from pathlib import Path

    # Create document metadata
    document_metadata = UploadDocument(
        partner_id=partner_id,
        user_id="system",
        ext_document_type="dossie",
        ext_client_id=claim_id,
        skip_processing=True,
    )

    # Create temporary file with descriptive filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    partner_short = partner_id[:8] if len(partner_id) > 8 else partner_id
    filename = f"dossie_{claim_id}_{timestamp}_{partner_short}.html"
    logger.debug(f"Generated filename: {filename}")

    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, prefix=f"{filename[:-5]}_") as temp_file:
        temp_file.write(html_content.encode("utf-8"))
        temp_path = Path(temp_file.name)

    try:
        # Upload to documents pipeline
        doc_result = laas_documents_pipeline_client.upload_document(temp_path, document_metadata)
        document_id = doc_result["document_id"]
        logger.info(f"Successfully uploaded document with ID: {document_id}")
        return document_id
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        logger.exception("Full traceback for upload error:")
        raise
    finally:
        # Always delete the temporary file
        temp_path.unlink()
