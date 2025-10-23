from pathlib import Path

import nest_asyncio
import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa import msgs as wp_msgs
from lexter_copilot.front.components.qa.chat_analytics import display_analytics_ui
from lexter_copilot.front.components.qa.chat_classifications import display_chats_cards, display_classifications_table, handle_bulk_refresh
from lexter_copilot.front.components.qa.chat_dataset_preparation import display_chat_filter_ui, manager_dataset_workflow

# Allow nested event loops
nest_asyncio.apply()

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")


def main(user: dict):
    """Main function orchestrating the WhatsApp detailed analysis page."""
    logger.info(f"Starting WhatsApp detailed analysis page for user {user.get('email')}")
    utils.title_ui(file)

    with st.expander("ℹ️ Como funciona esta tela?"):
        st.write(wp_msgs.CHAT_ANALYSIS_HELP_MSG)

    # Load and display dataset filters
    msgs_df, chats_df = manager_dataset_workflow(user)

    # Filter chats based on selected message groups and dates
    filtered_chats_df = display_chat_filter_ui(msgs_df, chats_df)
    filtered_msgs_df = msgs_df[msgs_df["chatid"].isin(filtered_chats_df["chatid"])].reset_index(drop=True)

    # Display analytics checkbox
    show_analytics = st.checkbox("Mostrar Análise", value=True)

    # Display analytics if checkbox is checked
    if show_analytics:
        display_analytics_ui(filtered_msgs_df, filtered_chats_df)

    # Get existing classifications using batch get
    qa_table = get_qa_table()
    chat_ids = filtered_chats_df["chatid"].tolist()
    chat_classifications = qa_crud.get_chat_classifications_by_ids(qa_table, chat_ids)

    # Display chat classifications section
    st.divider()
    col1, col2 = st.columns([4, 1])
    col1.subheader("Classificação dos Chats")

    # Display classifications table
    display_classifications_table(col2, filtered_chats_df, chat_classifications)

    # Handle bulk refresh
    handle_bulk_refresh(filtered_chats_df, chat_classifications)

    # Display chats cards
    display_chats_cards(filtered_chats_df)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
