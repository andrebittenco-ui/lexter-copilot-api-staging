from datetime import datetime
from pathlib import Path
from typing import List, Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_documents_pipeline_client
from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.memory.pieces import ClaimMemoryPiece, DictMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.schemas.whatsapp import NoFurtherActionResult, ToolResult, ToolResultType
from lexter_copilot.services.laas_assistant import crud
from lexter_copilot.services.laas_assistant.actions import SendSlackNotificationAction, send_slack_notification
from lexter_copilot.services.laas_assistant.schemas import ActionStatus, FileReference, MessageResultData, ThreadMessageEnhanced
from lexter_copilot.services.markdown_html.enums import StyleType
from lexter_copilot.services.markdown_html.logic import convert_lines_and_styles_to_html
from lexter_copilot.services.markdown_html.schemas import LineMarkdown
from lexter_copilot.services.markdown_html.styles import STYLES_MAP

assistant_table = get_assistant_table()


# TODO: Verificar se passar por LLM
def _convert_markdown_to_lines(markdown_content: str) -> List[LineMarkdown]:
    """Converte conteúdo markdown em uma lista de LineMarkdown formatada."""
    if not markdown_content:
        return []

    lines = []

    # Processar o conteúdo markdown linha por linha
    content_lines = markdown_content.strip().split("\n")

    for line in content_lines:
        line = line.strip()
        if not line:
            # Linha vazia
            lines.append(LineMarkdown(type=StyleType.P, text="", listId="P_STYLE"))
        elif line.startswith("```"):
            line_text = line.replace("```", " ").strip()
            lines.append(LineMarkdown(type=StyleType.P, text=line_text, listId="P_STYLE"))
        elif line.startswith("**") or line.upper().startswith("AO INSS") or line.upper().startswith("AGÊNCIA DIGITAL DA PREVIDÊNCIA SOCIAL"):
            # Subtítulo (H3)
            title_text = line.replace("**", "").strip()
            lines.append(LineMarkdown(type=StyleType.PROCESS_ADDRESSING, text=title_text.upper(), listId="PROCESS_STYLE"))
        elif line.startswith("##"):
            # Subtítulo (H2)
            title_text = line.replace("##", "").strip()
            lines.append(LineMarkdown(type=StyleType.H2, text=title_text.upper(), listId="header"))
        elif line.startswith("#"):
            # Título principal (H1)
            title_text = line.replace("#", "").strip()
            lines.append(LineMarkdown(type=StyleType.H1, text=title_text.upper(), listId="header"))
        elif line.upper().startswith("EXCELENTÍSSIMO") or line.upper().startswith("VOSSA EXCELÊNCIA"):
            # Endereçamento
            lines.append(LineMarkdown(type=StyleType.ENDERECAMENTO, text=line, listId="header_title"))
        elif line.upper().startswith("PROCESSO N") or line.upper().startswith("NÚMERO DO PROCESSO"):
            # Processo no endereçamento
            lines.append(LineMarkdown(type=StyleType.PROCESS_ADDRESSING, text=line, listId="PROCESS_STYLE"))
        elif line.isupper() and len(line) > 10:
            # Título de ação (texto em maiúsculo)
            lines.append(LineMarkdown(type=StyleType.ACTION_TITLE, text=line, listId="ACTION_STYLE"))
        else:
            # Parágrafo normal
            lines.append(LineMarkdown(type=StyleType.P, text=line, listId="P_STYLE"))

    lines.append(LineMarkdown(type=StyleType.P_CENTER, text="<br>", listId="P_STYLE_CENTER"))
    lines.append(LineMarkdown(type=StyleType.P_CENTER, text="______________________________", listId="P_STYLE_CENTER"))
    lines.append(LineMarkdown(type=StyleType.P_CENTER, text="Daniele de Mattos Carreira Turqueti", listId="P_STYLE_CENTER"))
    lines.append(LineMarkdown(type=StyleType.P_CENTER, text="OAB/SP 315.238", listId="P_STYLE_CENTER"))

    return lines


class GenerateBPCComplaintInput(BaseModel):
    """Input schema for generating BPC complaint."""

    claim_id: str = Field(description="ID do caso/processo")
    bpc_complaint_content: Optional[str] = Field(default=None, description="Conteúdo da petição BPC gerada pelo agente BPC_COMPLAINT_AGENT")

    class Config:
        extra = "allow"


@tool(args_schema=GenerateBPCComplaintInput)
def generate_bpc_complaint(
    claim_id: str,
    thread_msg: ThreadMessageEnhanced,
    claim_mem: ClaimMemoryPiece,
    **kwargs,
) -> ToolResult:
    """Gera uma petição inicial para o BPC.

    Esta ferramenta é específica para o agente BPC_COMPLAINT_GENERATION_AGENT e gera petições
    iniciais para o benefício BPC-LOAS baseadas nas informações coletadas durante
    a triagem e coleta de documentos.

    A tool invoca o agente BPC_COMPLAINT_AGENT diretamente.

    Args:
        claim_id: ID do caso/processo

    Returns:
        ToolResult com NO_FURTHER_ACTION após processar completamente a petição
    """
    try:
        claim = claim_mem.claim
        # Obter informações do claim
        partner_id = claim.partner_id
        user_id = thread_msg.user_id

        # Carregar mensagens
        laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        laas_messages_str = laas_messages_mem.get_info()
        logger.debug(f"Loaded {len(laas_messages_mem.laas_messages)} messages")

        # Determinar o conteúdo da petição BPC
        # Invocar o agente BPC_COMPLAINT_AGENT para gerar a petição
        logger.info(f"Invoking BPC_COMPLAINT_AGENT to generate complaint for claim {claim_id}")
        bpc_complaint_content = _generate_bpc_complaint(laas_messages_str)
        print(bpc_complaint_content)

        # Gerar documento da petição BPC
        complaint_document_id = _prepare_bpc_complaint_output(bpc_complaint_content=bpc_complaint_content, partner_id=partner_id, claim_id=claim_id)
        complaint_doc: dict = laas_documents_pipeline_client.get_document(complaint_document_id, add_location_get_url=True)
        complaint_url = complaint_doc["location_get_url"]

        # Preparar conteúdo da resposta para petição BPC
        content = bpc_complaint_content
        file_references = [FileReference(document_id=complaint_document_id, label="Petição InicialBPC")]

        # Criar ação de notificação Slack específica para petição BPC
        additional_info = {"Acessar Petição Inicial BPC": complaint_url, "Acessar Caso": urls.claim(claim_id)}

        notification_action = SendSlackNotificationAction(
            message="Nova petição inicial BPC gerada",
            channel_name=cfg.external_services.LIA_DOCUMENTS_SLACK_CHANNEL_NAME,
            status=ActionStatus.PENDING,
            message_type="AVISO",
            additional_info=additional_info,
            context={
                "user_id": user_id,
                "partner_id": partner_id,
            },
        )
        logger.info(f"Petição BPC gerada: {complaint_url}")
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

        logger.info(f"BPC complaint generated successfully for claim {claim_id} with document ID {complaint_document_id}")

        return ToolResult(
            type=ToolResultType.NO_FURTHER_ACTION,
            content=NoFurtherActionResult(message="Petição BPC gerada e processada com sucesso"),
        )

    except Exception as e:
        logger.error(f"Error generating BPC complaint for claim {claim_id}: {e}")
        raise RuntimeError(f"Failed to generate BPC complaint: {str(e)}") from e


def _generate_bpc_complaint(laas_messages_str: str) -> str:
    """Invoca o agente BPC_COMPLAINT_AGENT para gerar a petição BPC."""

    if not laas_messages_str:
        logger.info("No messages or documents to summarize")
        return ""

    try:
        logger.debug("Creating memory structure for agent")

        # Create memory structure for the agent
        memory = AgentMemory()

        # Add LAAS messages memory piece
        logger.debug(f"Formatted {len(laas_messages_str)} messages for memory")

        laas_messages_piece = DictMemoryPiece(
            key="LAAS_MESSAGES",
            data={"messages": laas_messages_str},
            info_header="Histórico da Conversa",
            format_preferred="text",
        )
        memory.pieces[laas_messages_piece.key] = laas_messages_piece

        # Get the BPC complaint agent
        from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1 import constants
        from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.agents import AGENT_MAP

        agent_name = constants.BPC_COMPLAINT_AGENT
        logger.debug(f"Getting agent: {agent_name}")

        agent = AGENT_MAP[agent_name]

        # Create LLM instance
        logger.debug("Creating LLM instance")
        llm = create_chat_openai(
            model=agent.model,
            max_tokens=agent.max_tokens,
            temperature=agent.temperature,
        )

        # Load BPC complaint examples
        examples_file_path = Path(__file__).parent.parent / "bpc_complaint_examples.md"
        bpc_complaint_examples = ""
        try:
            with open(examples_file_path, "r", encoding="utf-8") as f:
                bpc_complaint_examples = f.read()
            logger.debug(f"Loaded BPC complaint examples from {examples_file_path}")
        except Exception as e:
            logger.error(f"Failed to load BPC complaint examples: {e}")
            bpc_complaint_examples = ""

        # Prepare messages for the agent
        logger.debug("Preparing LLM messages")
        llm_messages = []
        for prompt_msg in agent.complete_prompt:
            content = prompt_msg["content"]

            # Replace BPC_COMPLAINT_EXAMPLES placeholder
            if "{{BPC_COMPLAINT_EXAMPLES}}" in content:
                logger.debug("Replacing BPC_COMPLAINT_EXAMPLES placeholder")
                content = content.replace("{{BPC_COMPLAINT_EXAMPLES}}", bpc_complaint_examples)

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
        logger.info("Invoking BPC complaint agent")
        response = llm.invoke(llm_messages)
        bpc_complaint_content = str(response.content)

        logger.debug(f"Agent response length: {len(bpc_complaint_content)} characters")
        logger.debug(f"Agent response preview: {bpc_complaint_content[:200]}...")

        logger.info("Successfully generated BPC complaint content")
        return bpc_complaint_content

    except Exception as e:
        logger.error(f"Error generating BPC complaint content: {e}")
        raise RuntimeError(f"Failed to generate BPC complaint content: {str(e)}") from e


def _prepare_bpc_complaint_output(
    bpc_complaint_content: str,
    partner_id: str,
    claim_id: str,
) -> str:
    """Generate BPC complaint output.

    Args:
        bpc_complaint_content: The content of the BPC complaint
        partner_id: The ID of the partner
        claim_id: The ID of the claim

    Returns:
        The document ID for the generated BPC complaint

    Raises:
        ValueError: If partner_id or claim_id is empty
        RuntimeError: If dossie generation fails
    """
    try:
        logger.debug("Converting BPC complaint content to formatted HTML using LineMarkdown")

        # Converter conteúdo para LineMarkdown
        lines = _convert_markdown_to_lines(bpc_complaint_content)
        logger.debug(f"Lines: {lines}")

        # Criar HTML formatado a partir das linhas
        bpc_complaint_html = convert_lines_and_styles_to_html(lines, STYLES_MAP)
        logger.debug(f"BPC complaint HTML: {bpc_complaint_html}")

        # Create complete HTML document
        html_content = _create_html_document(bpc_complaint_html)

        # Upload and return document ID
        logger.info("Uploading BPC complaint document")
        document_id = _upload_bpc_complaint_document(html_content, partner_id, claim_id)
        logger.info(f"Successfully uploaded BPC complaint document with ID: {document_id}")
        return document_id

    except ValueError:
        # Re-raise ValueError as-is
        raise
    except Exception as e:
        logger.error(f"Error generating BPC complaint: {e}")
        raise RuntimeError(f"Failed to generate BPC complaint: {str(e)}") from e


def _create_html_document(bpc_complaint_html: str) -> str:
    """Create a complete HTML document for the BPC complaint.

    Args:
        bpc_complaint_html: The HTML content of the BPC complaint

    Returns:
        Complete HTML document
    """
    html_template = f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Petição Inicial BPC/LOAS</title>
        <style>
            @page {{
                margin: 2.5cm;
                size: A4;
            }}

            body {{
                font-family: 'Times New Roman', 'Liberation Serif', serif;
                line-height: 1.8;
                font-size: 12pt;
                color: #1a1a1a;
                background-color: #ffffff;
                margin: 0;
                padding: 0;
            }}

            .document-container {{
                max-width: 21cm;
                margin: 0 auto;
                background: white;
                box-shadow: 0 0 20px rgba(0,0,0,0.1);
                padding: 3cm;
            }}

            .header {{
                text-align: center;
                margin-bottom: 3em;
                border-bottom: 3px solid #2c3e50;
                padding-bottom: 1em;
            }}

            .header h1 {{
                color: #2c3e50;
                font-size: 18pt;
                font-weight: bold;
                margin: 0 0 0.5em 0;
                text-transform: uppercase;
                letter-spacing: 2px;
            }}

            .header .subtitle {{
                color: #34495e;
                font-size: 14pt;
                font-weight: normal;
                margin: 0;
                font-style: italic;
            }}

            .content {{
                margin-top: 2em;
                text-align: justify;
            }}

            /* Responsive design */
            @media print {{
                body {{
                    background: white;
                }}
                .document-container {{
                    box-shadow: none;
                    padding: 0;
                }}
            }}

            @media screen and (max-width: 768px) {{
                .document-container {{
                    padding: 1cm;
                    margin: 1cm;
                }}
                body {{
                    font-size: 11pt;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="document-container">
            <div class="header">
                <h1>Petição Inicial</h1>
                <p class="subtitle">Benefício de Prestação Continuada (BPC/LOAS)</p>
            </div>

            <div class="content">
                {bpc_complaint_html}
            </div>
        </div>

    </body>
    </html>
    """

    return html_template


def _upload_bpc_complaint_document(html_content: str, partner_id: str, claim_id: str) -> str:
    """Upload the BPC complaint document and return document ID."""
    import tempfile
    from pathlib import Path

    # Create document metadata
    document_metadata = UploadDocument(
        partner_id=partner_id,
        user_id="system",
        ext_document_type="bpc_complaint",
        ext_client_id=claim_id,
        skip_processing=True,
    )

    # Create temporary file with descriptive filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    partner_short = partner_id[:8] if len(partner_id) > 8 else partner_id
    filename = f"bpc_complaint_{claim_id}_{timestamp}_{partner_short}.html"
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


# Lista de ferramentas específicas para o BPC_COMPLAINT_GENERATION_AGENT
BPC_COMPLAINT_GENERATION_TOOLS = [
    generate_bpc_complaint,
]
