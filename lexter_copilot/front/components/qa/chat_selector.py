from typing import List

import pandas as pd
import streamlit as st

from lexter_copilot.front import buttons, urls, utils
from lexter_copilot.schemas import qa as qa_schemas

ss = st.session_state
qp = st.query_params

# Initialize session state for chat selection
if "selected_chat_index" not in ss:
    ss.selected_chat_index = 0


def display_chat_selector(
    st: st.delta_generator.DeltaGenerator,
    msgs_df: pd.DataFrame,
    filtered_chats_df: pd.DataFrame,
    chat_classifications: List[qa_schemas.ChatClassificationDB],
) -> str:
    st.divider()
    st.subheader("Selecione um Chat para Análise")

    chat_options = _create_chat_options(msgs_df, filtered_chats_df)
    sorted_options = _sort_chat_options(chat_options, chat_classifications)

    if not sorted_options:
        st.warning("Nenhum chat encontrado")
        st.stop()

    default_index = _get_default_selection_index(sorted_options)

    col1, col2 = st.columns(2)
    with col1:
        selected_chat = _create_chat_selector(sorted_options, default_index)

        # Navigation buttons
        col_prev, col_next = st.columns(2)

        # Get current index
        current_index = next(i for i, opt in enumerate(sorted_options) if opt["id"] == selected_chat)

        # Previous button
        if col_prev.button("⬅️ Anterior", disabled=current_index == 0, use_container_width=True):
            ss.selected_chat_index = max(0, current_index - 1)
            selected_chat = sorted_options[ss.selected_chat_index]["id"]
            st.rerun()

        # Next button
        if col_next.button("Próximo ➡️", disabled=current_index == len(sorted_options) - 1, use_container_width=True):
            ss.selected_chat_index = min(len(sorted_options) - 1, current_index + 1)
            selected_chat = sorted_options[ss.selected_chat_index]["id"]
            st.rerun()

    st.info(f"Chat selecionado: {selected_chat}")

    _, col2 = st.columns([3, 1])
    if selected_chat:
        buttons.button1(col2, "🔍 Ver Chat em Nova Página", urls.chat(selected_chat), width=100, height=40, font_size=14)

    return selected_chat


def _create_chat_options(msgs_df: pd.DataFrame, chats_df: pd.DataFrame) -> list[dict]:
    """Create list of chat options with ID, label and office message count."""
    chat_options = []
    for chat_id in chats_df["chatid"]:
        chat_msgs = msgs_df[msgs_df["chatid"] == chat_id]
        applicants = set(chat_msgs["applicantname"])
        applicant = "Sem nome" if len(applicants) == 0 else applicants.pop()

        chat_options.append(
            {
                "id": chat_id,
                "label": f"{applicant} (Chat {chat_id})",
            }
        )
    return chat_options


def _sort_chat_options(
    chat_options: list[dict],
    chat_classifications: List[qa_schemas.ChatClassificationDB],
) -> list[dict]:
    """Sort chat options: first classified chats, then A-Z, then special chars, then 'Sem nome' last."""
    # Add classification status
    classified_chat_ids = {c.chat_id for c in chat_classifications}
    for opt in chat_options:
        if opt["id"] in classified_chat_ids:
            opt["label"] = "✅ " + opt["label"]
            opt["is_classified"] = True
        else:
            opt["is_classified"] = False

    def sort_key(x):
        label = x["label"].lower()
        if not x["is_classified"]:
            if label.startswith("sem nome"):
                return (2, 2, label)
            elif label[0].isalpha():
                return (2, 0, label)
            else:
                return (2, 1, label)
        else:
            if label.startswith("✅ sem nome"):
                return (1, 2, label)
            elif label[2].isalpha():  # Skip "✅ " prefix
                return (1, 0, label)
            else:
                return (1, 1, label)

    return sorted(chat_options, key=sort_key)


def _get_default_selection_index(sorted_options: list[dict]) -> int:
    """Get default selection index based on URL parameter."""
    if not sorted_options:
        return 0

    selected_chat_param = utils.get_param("chat_id", qp)
    if not selected_chat_param:
        # Get stored index or default to 0, ensuring it's within bounds
        stored_index = ss.selected_chat_index if "selected_chat_index" in ss else 0
        return min(max(0, stored_index), len(sorted_options) - 1)

    try:
        default_index = next(i for i, opt in enumerate(sorted_options) if opt["id"] == selected_chat_param)
        return default_index
    except StopIteration:
        # Get stored index or default to 0, ensuring it's within bounds
        stored_index = ss.selected_chat_index if "selected_chat_index" in ss else 0
        return min(max(0, stored_index), len(sorted_options) - 1)


def _create_chat_selector(filtered_options: list[dict], default_index: int) -> str:
    """Create and return chat selector widget."""
    return st.selectbox(
        "Selecione o chat:",
        options=[opt["id"] for opt in filtered_options],
        format_func=lambda x: next(opt["label"] for opt in filtered_options if opt["id"] == x),
        index=default_index,
    )
