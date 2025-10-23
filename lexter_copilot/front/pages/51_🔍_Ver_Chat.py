from pathlib import Path

import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa.messages import display_chat_with_messages
from lexter_copilot.logic.qa import dataset_preparation

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params


def main(user: dict):
    """Main function orchestrating the WhatsApp detailed analysis page."""
    logger.info(f"Starting WhatsApp detailed analysis page for user {user.get('email')}")
    utils.title_ui(file)

    # Get chat_id from URL or input
    chat_id = utils.get_param("chat_id", qp)
    chat_id_input = st.text_input("Digite o ID do chat:", value=chat_id if chat_id else "")
    if not chat_id_input:
        st.warning("Por favor insira um ID de chat")
        return
    chat_id = chat_id_input

    # Load dataset
    msgs_df = dataset_preparation.get_chat_messages(chat_id)
    if len(msgs_df) == 0:
        st.error("Nenhuma mensagem encontrada para o período selecionado.")
        return

    st.info(f"Chat selecionado: {chat_id}")

    # Display chat messages
    chat_msgs_df = msgs_df[msgs_df["chatid"] == chat_id]

    display_chat_with_messages(user, chat_msgs_df, chat_id, st)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)


if __name__ == "__main__":
    pass
