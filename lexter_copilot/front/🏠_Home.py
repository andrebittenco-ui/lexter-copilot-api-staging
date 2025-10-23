from pathlib import Path

import streamlit as st

from lexter_copilot.core.config import cfg
from lexter_copilot.front import auth, buttons, page_config, sidebar, urls

file = Path(__file__).resolve()
page_config.set_page_config(file)


def main():
    st.write("# {}".format(cfg.main.SERVICE_NAME.title()))

    col1, col2 = st.columns(2)

    # Sessões Column
    col1.header("Sessões")
    buttons.button1(col1, "📚 Sessões", urls.sessions())
    buttons.button1(col1, "📚 Sessões de um usuário", urls.sessions_by_user())

    # Casos Column
    col2.header("Casos")
    buttons.button1(col2, "➕ Novo Caso", urls.new_case())
    buttons.button1(col2, "👨‍⚖️ Casos de um usuário", urls.cases_by_user())

    # Analytics Column
    col1.header("Analytics")
    buttons.button1(col1, "📊 Análise Inputs Criação de Peça", urls.create_one_piece_input_analysis())
    buttons.button1(col1, "💬 Análise Whatsapp Chats", urls.whatsapp_chat_analysis())
    buttons.button1(col1, "🔍 Análise Chat", urls.chat_analysis())

    # QA Column
    col1.header("QA")
    buttons.button1(col1, "🔬 Campos de QA", urls.qa_fields())
    buttons.button1(col1, "🔬 Tags de QA", urls.qa_tags())

    # Outros Column
    col2.header("Outros")
    buttons.button1(col2, "🔬 Checar Output", urls.describe_output())
    buttons.button1(col2, "🔬 QA Piece", urls.qa_piece())

    col1.header("Pocs")
    buttons.button1(col1, "🔬 Poc Placeholders", urls.placeholder())


def page(user, authenticator):
    sidebar.sidebar(file.stem, user, authenticator)
    main()


auth.auth_wrapper(page)
