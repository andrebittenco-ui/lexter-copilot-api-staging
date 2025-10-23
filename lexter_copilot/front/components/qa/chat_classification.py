import asyncio
import uuid

import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.logic.qa import chat_categorization
from lexter_copilot.schemas.qa import ChatClassificationDB


def display_classification(chat_id: str, col: st.delta_generator.DeltaGenerator) -> None:
    """Display chat classification information in the provided column.

    Args:
        chat_id: ID of the chat to display classification for
        col: Streamlit column to display the classification in
    """
    qa_table = get_qa_table()
    chat_class = qa_crud.get_chat_classification(qa_table, chat_id)

    if not chat_class:
        if col.button("Gerar Classificação Automática"):
            with col.spinner("Gerando classificação automática do chat..."):
                chat_class = asyncio.run(chat_categorization.analyze_chat_by_id(chat_id))
                if not chat_class:
                    col.error("Não foi possível gerar a classificação automática do chat.")
                    return

    if chat_class:
        _display_classification_details(col, chat_class)


def _display_classification_details(col: st.delta_generator.DeltaGenerator, chat_class: ChatClassificationDB) -> None:
    """Display all classification details in an expander."""
    with col.expander("📊 Classificação Automática do Chat", expanded=True):
        col.info("Esta classificação foi gerada automaticamente.")
        col1, col2 = col.columns(2)

        with col1:
            _display_case_info(col1, chat_class)

        with col2:
            _display_factors_summary(col2, chat_class)

        # _display_metadata(col, chat_class.metadata)


def _display_case_info(col1: st.delta_generator.DeltaGenerator, chat_class: ChatClassificationDB) -> None:
    """Display case information in the provided column."""
    col1.subheader("📝 Informações do Caso")
    col1.markdown("### 📋 Tipo do Caso")
    if chat_class.subject_type_list:
        col1.multiselect(
            "Tipos identificados:", options=chat_class.subject_type_list, default=chat_class.subject_type_list, key=f"subject_types_{uuid.uuid4()}"
        )
    else:
        col1.markdown(
            "<div style='padding:10px; background-color:#fafafa; border-radius:5px; color:#666;'>" "Nenhum tipo identificado</div>",
            unsafe_allow_html=True,
        )
    col1.text_input("Status do Caso", value=chat_class.normalized_case_status or "N/A", key=f"case_status_{uuid.uuid4()}")


def _display_factors_summary(col2: st.delta_generator.DeltaGenerator, chat_class: ChatClassificationDB) -> None:
    """Display blocking factors and summary in the provided column."""
    col2.subheader("🚧 Fatores e Resumo")
    col2.info(f"Fatores Bloqueantes:\n\n{chat_class.blocking_factors or 'N/A'}")
    col2.success(f"Resumo:\n\n{chat_class.summary or 'N/A'}")


def _display_metadata(col: st.delta_generator.DeltaGenerator, metadata: dict) -> None:
    """Display metadata in an expander if available."""
    if metadata:
        col.subheader("ℹ️ Metadados")
        for key, value in metadata.items():
            col.text_input(key, value, key=f"metadata_{key}_{uuid.uuid4()}")
