from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st

from lexter_copilot.core.database import get_table
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components import messages as m_comp

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
table = get_table()


def main(user: dict):
    utils.title_ui(file)

    # Date range inputs
    col1, col2 = st.columns(2)

    # Default to last 7 days
    default_end = datetime.now()
    default_start = default_end - timedelta(days=7)

    start_date = col1.date_input("Data Inicial", value=default_start, max_value=datetime.now())
    end_date = col2.date_input("Data Final", value=default_end, min_value=start_date, max_value=datetime.now())

    # Convert dates to datetime with time
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())

    sessions = m_crud.get_sessions(table, start_date=start_datetime.isoformat(), end_date=end_datetime.isoformat())

    if not sessions.Items:
        st.info(f"Nenhuma sessão encontrada entre {start_date} e {end_date}.")
        return

    append_message_actions = st.checkbox("Mostrar clientes das ações", value=False)

    m_comp.show_sessions_ui(st, sessions.Items, append_message_actions=append_message_actions)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
