from pathlib import Path

import nest_asyncio
import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa import msgs as wp_msgs
from lexter_copilot.front.components.qa.ticket_analytics import display_analytics_ui
from lexter_copilot.front.components.qa.ticket_dataset_preparation import (
    display_dataset_generation_ui,
    display_dataset_info,
    display_ticket_filter_ui,
    load_msgs_tickets_dataset,
)
from lexter_copilot.front.components.qa.ticket_messages import display_tickets_messages

# Allow nested event loops
nest_asyncio.apply()

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")


def main(user: dict):
    """Main function orchestrating the ticket analysis page."""
    logger.info(f"Starting ticket analysis page for user {user.get('email')}")
    utils.title_ui(file)

    with st.expander("ℹ️ Como funciona esta tela?"):
        st.write(wp_msgs.TICKET_ANALYTICS_HELP_MSGS["main"])

    # Get filter parameters from UI
    start_datetime, end_datetime, update_button = display_dataset_generation_ui(st)

    # Load or update dataset
    msgs_df, tickets_df = load_msgs_tickets_dataset(start_datetime, end_datetime, update_button, suffix="analise_ticket")
    if msgs_df is None:
        st.error("Nenhuma mensagem encontrada para o período selecionado.")
        st.stop()

    # Filter tickets based on selected message groups and dates
    filtered_tickets_df = display_ticket_filter_ui(msgs_df, tickets_df)
    filtered_msgs_df = msgs_df[msgs_df["ticket_id"].isin(filtered_tickets_df["id"])].reset_index(drop=True)

    display_dataset_info(filtered_msgs_df, filtered_tickets_df)

    # Display analytics checkbox
    show_analytics = st.checkbox("Mostrar Análise", value=True)

    # Display analytics if checkbox is checked
    if show_analytics:
        display_analytics_ui(filtered_msgs_df, filtered_tickets_df)

    # Display tickets with messages
    display_tickets_messages(filtered_msgs_df, filtered_tickets_df, st)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
