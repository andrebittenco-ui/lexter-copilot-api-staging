from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import streamlit as st

from lexter_copilot.core.config import cfg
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

    user_id = get_filtered_user_id(user)
    if not user_id:
        st.info("Por favor insira um ID de Usuário ou Email para carregar as sessões.")
        return

    period_start, period_end = get_period_filter()
    display_user_sessions(user_id, period_start, period_end)


def get_filtered_user_id(user: dict) -> Optional[str]:
    """Get user ID from filters."""
    st.subheader("Filtrar Usuário")
    col1, col2 = st.columns(2)

    default_user_id = utils.get_param("user_id", qp) or user.get("user_id_by_stage", {}).get(cfg.STAGE)
    user_id = col1.text_input("ID do Usuário", value=default_user_id, help="Ex: 'user_id1'").strip()

    default_email = utils.get_param("email", qp) or user["email"]
    email = col2.text_input("Email", value=default_email, help="Ex: 'user@example.com'").strip()

    if email and not user_id:
        user_id = utils.get_user_id_by_email(email, cfg)
        if not user_id:
            st.error("Email não encontrado")
            return None

    return user_id if user_id else None


def get_period_filter() -> tuple[datetime, datetime]:
    """Get date range from filters."""
    st.subheader("Filtrar Período")
    col1, col2 = st.columns(2)

    # Default to last 7 days
    default_end = datetime.now()
    default_start = default_end - timedelta(days=7)

    start_date = col1.date_input("Data Inicial", value=default_start, max_value=datetime.now())
    end_date = col2.date_input("Data Final", value=default_end, min_value=start_date, max_value=datetime.now())

    # Convert dates to datetime with time
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())

    return start_datetime, end_datetime


def display_user_sessions(user_id: str, start_date: datetime, end_date: datetime):
    """Display sessions for a user within date range."""
    sessions = m_crud.get_sessions(
        table,
        user_ids=[user_id],
        start_date=start_date.isoformat(),
        end_date=end_date.isoformat(),
    )

    if not sessions.Items:
        st.info(f"Nenhuma sessão encontrada entre {start_date.date()} e {end_date.date()}.")
        return

    append_message_actions = st.checkbox("Mostrar clientes das ações", value=True)
    m_comp.show_sessions_ui(st, sessions.Items, append_message_actions=append_message_actions)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
