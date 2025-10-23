from pathlib import Path

import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa.ticket_messages import display_ticket_with_messages
from lexter_copilot.logic.qa import dataset_preparation

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params


def main(user: dict):
    """Main function orchestrating the ticket analysis page."""
    logger.info(f"Starting ticket analysis page for user {user.get('email')}")
    utils.title_ui(file)

    # Get ticket_id from URL or input
    ticket_id = utils.get_param("ticket_id", qp)
    ticket_id_input = st.text_input("Digite o ID do ticket:", value=ticket_id if ticket_id else "")
    if not ticket_id_input:
        st.warning("Por favor insira um ID de ticket")
        return
    ticket_id = ticket_id_input

    # Load dataset
    msgs_df = dataset_preparation.get_ticket_messages(ticket_id)
    if len(msgs_df) == 0:
        st.error("Nenhuma mensagem encontrada para este ticket.")
        st.stop()

    st.info(f"Ticket selecionado: {ticket_id}")

    # Display ticket messages
    ticket_msgs_df = msgs_df[msgs_df["ticket_id"] == ticket_id]

    display_ticket_with_messages(user, ticket_msgs_df, ticket_id, st)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)


if __name__ == "__main__":
    pass
