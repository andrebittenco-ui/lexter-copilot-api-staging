from pathlib import Path

import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa import tags
from lexter_copilot.front.components.qa import ticket_dataset_preparation as dp

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
qa_table = get_qa_table()

# Initialize session state variables
if "show_delete_confirmation" not in ss:
    ss.show_delete_confirmation = False

if "test_results" not in ss:
    ss.test_results = None


def main(user: dict):
    utils.title_ui(file)

    with st.expander("📊 Geração do Dataset", expanded=False):
        start_datetime, end_datetime, update_button = dp.display_dataset_generation_ui(st)
        msgs_df, tickets_df = dp.load_msgs_tickets_dataset(start_datetime, end_datetime, update_button)

    tag_id = qp.get("tag_id")
    if not tag_id:
        st.error("Nenhuma tag selecionada")
        return

    tag_def = qa_crud.get_tag_definition_by_id(qa_table, tag_id)
    if not tag_def:
        st.error(f"Tag {tag_id} não encontrada")
        st.link_button("Voltar para Tags de QA", "/Tags_de_QA", use_container_width=True)
        return

    col_title, col_buttons = st.columns([4, 1])
    with col_title:
        st.header(f"🏷️ Tag: {tag_def.tag_name}")
    with col_buttons:
        tags.display_delete_button(tag_def)

    tags.display_edit_form(tag_def)

    ticket_tags = qa_crud.get_tickets_by_tag(qa_table, tag_id, tag_def.company_id)
    if not ticket_tags:
        st.info("Nenhum ticket marcado com esta tag")

    st.subheader("🗃️ Tickets Marcados")
    tags.display_analytics(ticket_tags)
    tags.display_tickets_table(ticket_tags, msgs_df)
    tags.display_test_section(tag_def, ticket_tags, msgs_df, tickets_df)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
