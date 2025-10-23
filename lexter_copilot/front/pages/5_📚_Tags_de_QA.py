from pathlib import Path

import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa.tags import add_new_tag_ui, display_tags_ui

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
qa_table = get_qa_table()


def main(user: dict):
    utils.title_ui(file)

    tags = qa_crud.get_company_tags(qa_table, "lexter")

    if not tags:
        st.info("Nenhuma tag encontrada.")
    else:
        display_tags_ui(tags)
        st.divider()

    add_new_tag_ui(user)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
