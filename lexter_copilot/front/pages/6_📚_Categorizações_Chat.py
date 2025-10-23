from pathlib import Path

import pandas as pd
import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components.qa import chat_classification

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
qa_table = get_qa_table()


def main(user: dict):
    utils.title_ui(file)

    # Get all chat classifications
    classifications = qa_crud.get_chat_classifications(qa_table)

    if not classifications:
        st.info("Nenhuma classificação encontrada.")
        return

    # Display classifications in a table
    st.subheader("📊 Classificações de Chat")

    # Convert to dataframe for better display
    class_data = []
    for c in classifications:
        class_data.append(
            {
                "Chat ID": c.chat_id,
                "Data": c.timestamp.strftime("%Y-%m-%d %H:%M"),
                "Tipo do Caso": c.subject_type_list or "N/A",
                "Status": c.normalized_case_status or "N/A",
                "Fatores Bloqueantes": c.blocking_factors or "N/A",
                "Resumo": c.summary or "N/A",
            }
        )

    df = pd.DataFrame(class_data)
    st.dataframe(df, use_container_width=True)

    # Allow viewing individual chat details
    st.subheader("🔍 Ver Detalhes do Chat")
    selected_chat = st.selectbox("Selecione um chat:", df["Chat ID"].tolist())

    if selected_chat:
        st.markdown("---")
        chat_classification.display_classification(selected_chat, st)


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
