import json
import re
from collections import defaultdict
from typing import Dict, List

import requests
import streamlit as st

from lexter_copilot import schemas
from lexter_copilot.agents.base import find_file_user_inputs_in_payload
from lexter_copilot.agents_v2.logic.html_to_docx import html_to_docx
from lexter_copilot.agents_v2.logic.lines_to_html import lines_and_styles_to_html
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import cases as c_crud
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.front import buttons, urls, utils
from lexter_copilot.front.components.cases import show_case_ui

table = get_table()


def show_sessions_ui(col: st, sessions: List[schemas.Session], append_message_actions: bool = True):
    """Show sessions UI."""
    if not len(sessions):
        col.warning("Nenhuma sessão encontrada")
        col.stop()

    show_sessions_ui_default(col, sessions, append_message_actions=append_message_actions)


def show_sessions_ui_default(
    col: st,
    sessions: List[schemas.Session],
    select_all: bool = False,
    append_message_actions: bool = True,
):
    sessions_by_user: Dict[str, List[schemas.Session]] = defaultdict(list)
    for q in sessions:
        sessions_by_user[q.user_id].append(q)

    # Sort sessions by date descending within each user's list
    for user_sessions in sessions_by_user.values():
        user_sessions.sort(key=lambda x: x.date, reverse=True)

    col_sizes = [1, 2, 2, 2, 2, 2, 2, 1]
    cols = col.columns(col_sizes)
    cols[0].write("Select")
    cols[1].write("Id")
    cols[2].write("Company ID")
    cols[3].write("Message IDs")
    cols[4].write("Criado por / em")
    if append_message_actions:
        cols[5].write("Clientes das ações")
    cols[6].write("Abrir")
    col.markdown("---")

    for i, (user, user_sessions) in enumerate(sessions_by_user.items()):
        with col.expander(f"User: **{user}**", expanded=i == 0):
            for session in user_sessions:
                cols = col.columns(col_sizes)
                cols[0].checkbox("S", key="select-{}".format(session.id), value=select_all)
                cols[1].write(session.id)
                cols[2].write(session.company_id)
                cols[3].text_input("Message IDs", value=", ".join(session.message_ids), key=f"message_ids-{session.id}")
                cols[4].write(f"{session.user_id} / {utils.get_timestamp_str(session.date)}")

                if append_message_actions:
                    session_messages = m_crud.get_session_messages(table, session.id).Items
                    clients = set()
                    for message in session_messages:
                        if message.actions:
                            for action in message.actions:
                                if hasattr(action, "client"):
                                    clients.add(action.client)
                    cols[5].write(", ".join(clients) if clients else "-")

                buttons.button1(cols[6], "Abrir", urls.session(session.id))
                col.markdown("---")


def show_session_messages_ui(messages: List[schemas.Message], disabled: bool = False):
    st.subheader("Mensagens")
    for msg in messages:
        show_message_ui(msg, disabled=disabled)


def show_message_ui(msg: schemas.Message, disabled: bool = False, expanded: bool = False):
    with st.expander(f"[{msg.author}] {msg.text[:100]}", expanded=expanded):
        col1, col2 = st.columns([1, 1])
        col1.text_input("ID", value=msg.id, disabled=disabled, key=get_uuid_str())
        col2.text_input("Autor", value=msg.author, disabled=disabled, key=get_uuid_str())
        col1.text_input("Data", value=utils.get_timestamp_str(msg.date), disabled=disabled, key=get_uuid_str())
        col2.text_input("Contexto", value=msg.context, disabled=disabled, key=get_uuid_str())
        col1.text_input("Arquivos", value=msg.files, disabled=disabled, key=get_uuid_str())
        col2.text_area("Texto", value=msg.text, disabled=disabled, key=get_uuid_str())

    show_actions_ui(st, msg, disabled=disabled)

    case = c_crud.get_case(table, msg.id, load_documents=True, load_task_executions=True)
    if case:
        st.info("✨ Encontramos um caso relacionado a esta mensagem! Veja abaixo os detalhes completos do caso e seus documentos.")
        show_case_ui(st, case)


def show_actions_ui(col: st, msg: schemas.Message, disabled: bool = False):
    for action in msg.actions:
        show_action_ui(col, action, disabled=disabled)


def show_action_ui(col: st, action: schemas.ACTIONS, disabled: bool = False):
    if isinstance(action, schemas.ReplaceEntireDocumentActionFormatted):
        with col.expander("Action: **Documento Gerado**", expanded=True):
            show_replace_entire_document_action_ui(action)
        return

    with col.expander(f"Action: **{action.legal_piece_macro_type.upper()} - {action.client}**", expanded=False):
        col1, col2 = st.columns([1, 1])
        i = 1
        for k, v in action.model_dump(exclude_none=True).items():
            if k == "id":
                continue
            k = f"Action.{k}"
            colb = col1 if i % 2 == 0 else col2
            if isinstance(v, str) and v:
                colb.text_area(k, value=v, disabled=disabled, key=get_uuid_str())
            elif isinstance(v, dict):
                for k2, v2 in v.items():
                    if v2:
                        colb.text_area(f"{k}.{k2}", value=v2, disabled=disabled, key=get_uuid_str())
            elif isinstance(v, list):
                for v2 in v:
                    if v2:
                        colb.text_area(f"{k}", value=v2, disabled=disabled, key=get_uuid_str())
            i += 1

    col.subheader("📋 Documentos de Input")
    file_user_inputs = find_file_user_inputs_in_payload(action.model_dump(exclude_none=True))
    col1, col2 = st.columns([1, 1])
    for i, file_user_input in enumerate(file_user_inputs):
        col_to_use = col1 if i % 2 == 0 else col2
        show_file_user_input_ui(col_to_use, file_user_input)


def show_replace_entire_document_action_ui(
    action: schemas.ReplaceEntireDocumentActionFormatted,
):
    # Convert lines and styles to HTML using the existing helper
    html_content = lines_and_styles_to_html(action.lines, action.stylesMap)

    # Add download button for DOCX
    doc_buffer = html_to_docx(html_content)

    _, col2 = st.columns([5, 1])
    col2.download_button(
        label="📄 Download as DOCX",
        data=doc_buffer.getvalue(),
        file_name="document.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        key=f"download_docx_{get_uuid_str()}",  # Add unique key to prevent duplicate IDs
    )

    # Display the HTML content in Streamlit
    st.html(html_content)


def show_file_user_input_ui(col: st, file_user_input: schemas.FileUserInput) -> None:
    try:
        with col.container():
            _add_file_card_style(col)
            _show_document(col, file_user_input)
    except Exception as e:
        col.error(f"❌ Erro ao baixar arquivo: {str(e)}")


def _add_file_card_style(col: st) -> None:
    col.markdown(
        """
        <style>
            .file-card {
                border: 1px solid #ddd;
                border-radius: 8px;
                padding: 20px;
                margin: 10px 0;
                background-color: #ffffff;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                position: relative;
            }
            .file-title {
                color: #1f1f1f;
                font-size: 1.2em;
                margin-bottom: 10px;
                padding-right: 150px;
            }
            .file-id {
                color: #666;
                font-size: 0.9em;
                font-family: monospace;
            }
            .download-btn {
                display: inline-block;
                padding: 8px 16px;
                background-color: #f0f2f6;
                border-radius: 4px;
                color: #0066cc;
                text-decoration: none;
                transition: background-color 0.2s;
                position: absolute;
                top: 20px;
                right: 20px;
            }
            .download-btn:hover {
                background-color: #e1e4e8;
            }
            .file-text-container {
                margin-top: 15px;
            }
            .file-text-header {
                font-weight: bold;
                margin-bottom: 5px;
                color: #333;
            }
            .file-text {
                max-height: 300px;
                overflow-y: auto;
                padding: 15px;
                background-color: #f8f9fa;
                border-radius: 4px;
                font-family: monospace;
                white-space: pre-wrap;
                line-height: 1.5;
                font-size: 0.9em;
                border: 1px solid #e9ecef;
            }
        </style>
    """,
        unsafe_allow_html=True,
    )


def _show_document(col: st, file_user_input: schemas.FileUserInput) -> None:
    if file_user_input.file.cortexId:
        doc_dict = documents_pipeline_client.backoffice_api_get_document(
            file_user_input.file.cortexId,
        )
        location_get_url = doc_dict.get("url", "")
        text_location_get_url = doc_dict.get("text_location_get_url", "")
        text = documents_pipeline_client.backoffice_api_get_document_content(
            file_user_input.file.cortexId,
        ).get("text", "")

    else:
        doc_dict = documents_pipeline_client.get_document(
            file_user_input.file.documentId,
            add_location_get_url=True,
            add_text_location_get_url=True,
        )
        location_get_url = doc_dict.get("location_get_url", "")
        text_location_get_url = doc_dict.get("text_location_get_url", "")
        text = None
    _render_file_card(
        col,
        doc_dict["name"],
        file_user_input.file.documentId,
        location_get_url,
        text_location_get_url,
        text,
        file_user_input,
    )


def _render_file_card(
    col: st,
    name: str,
    doc_id: str,
    url: str,
    text_url: str,
    text: str,
    file_user_input: schemas.FileUserInput,
) -> None:
    text = _get_processed_text(text_url) if text_url else text

    with col.expander(f"📄 {name}", expanded=True):
        st.markdown(
            f"""
            <div class="file-id">ID: {doc_id}</div>
            <a href="{url}" class="download-btn">⬇️ Baixar arquivo original</a>
            {f'<div class="file-text-container"><div class="file-text-header">Texto Extraído:</div><div class="file-text">{text}</div></div>' if text else ''}
            """,
            unsafe_allow_html=True,
        )


def _get_processed_text(text_url: str) -> str:
    """Get and process text from URL."""
    if not text_url:
        return ""

    response = requests.get(text_url)
    if response.status_code != 200:
        return ""

    try:
        text = json.loads(response.text)
        text = text.replace("</page>", "-" * 50)
        text = re.sub(r"<\/?[a-zA-Z_][^>]*>", "", text)
        return "\n".join(line for line in text.splitlines() if line.strip())
    except Exception as e:
        logger.error(f"Error processing text: {e}")
        return ""


if __name__ == "__main__":
    cortex_document_id = "e6377e80fb7a43c489e1ee87df22a65a"
    file_user_input = schemas.FileUserInput(
        file=schemas.File(
            documentId=cortex_document_id,
            cortexId=cortex_document_id,
        )
    )
