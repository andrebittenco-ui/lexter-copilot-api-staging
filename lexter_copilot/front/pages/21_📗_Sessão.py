from pathlib import Path

import streamlit as st

from lexter_copilot import schemas
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components import messages as m_comp

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params


def main(user: dict):
    table = get_table()
    utils.title_ui(file)

    session_id = utils.get_param("session_id", qp)
    session = m_crud.get_session(table, session_id)
    if not session:
        st.error("Sessão não encontrada")
        st.stop()

    show_session_ui(session)
    session_messages = m_crud.get_session_messages(table, session_id).Items
    m_comp.show_session_messages_ui(session_messages)


def show_session_ui(session: schemas.Session, disabled: bool = False):
    with st.expander("Detalhes da Sessão", expanded=True):
        col1, col2 = st.columns([1, 1])
        col1.text_input("ID", value=session.id, disabled=disabled)
        col2.text_input("Data", value=utils.get_timestamp_str(session.date), disabled=disabled)
        col1.text_input("Empresa", value=session.company_id, disabled=disabled)
        col2.text_input("Usuário", value=session.user_id, disabled=disabled)
        col1.text_input("Mensagens", value=session.message_ids, disabled=disabled)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
