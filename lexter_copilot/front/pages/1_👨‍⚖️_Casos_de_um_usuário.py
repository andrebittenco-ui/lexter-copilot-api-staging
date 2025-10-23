from pathlib import Path
from typing import Optional

import streamlit as st

from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import cases as c_crud
from lexter_copilot.front import auth, buttons, page_config, sidebar, urls, utils

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
table = get_table()


def main(user: dict):
    utils.title_ui(file)

    user_id = filter_ui(user)
    if user_id:
        # Obter casos para usuário específico
        user_cases = c_crud.get_user_cases(table, user_id, load_location=True)

        # Ordenar casos por data/hora em ordem decrescente e pegar os últimos 10
        sorted_cases = sorted(user_cases, key=lambda x: x.get("timestamp", ""), reverse=True)[:10]

        if sorted_cases:
            st.subheader(f"Últimos 10 casos para usuário {user_id}")

            # Criar tabela para exibir casos
            col1, col2 = st.columns(2)
            for i, case in enumerate(sorted_cases):
                col = col1 if i % 2 == 0 else col2
                with col.expander(f"Processo nº: {case['id']}", expanded=True):
                    st.write(f"- Data/Hora: `{utils.get_timestamp_str(case.get('timestamp'))}`")
                    st.write(f"- Cliente: `{case.get('client', 'Não informado')}`")
                    st.write(f"- Área: `{case.get('area', 'Não informada')}`")
                    st.write(
                        f"- Tipo de Peça: `{case.get('legal_piece_micro_type', 'Não informado')} ({case.get('legal_piece_macro_type', 'Não informado')})`"
                    )
                    buttons.button1(st, "Ver Caso", urls.case(case["id"]), width=50)
        else:
            st.info(f"Nenhum caso encontrado para o usuário {user_id}.")
    else:
        st.info("Por favor, insira um ID de Usuário ou E-mail para carregar os casos.")


def filter_ui(user: dict) -> Optional[str]:
    st.subheader("Filtrar")

    col1, col2 = st.columns(2)

    with col1:
        default_user_id = utils.get_param("user_id", qp) or user.get("user_id_by_stage", {}).get(cfg.STAGE)
        user_id = st.text_input("ID do Usuário", value=default_user_id, help="Ex: 'user_id1'")
        user_id = user_id.strip()

    with col2:
        default_email = utils.get_param("email", qp) or user["email"]
        email = st.text_input("E-mail", value=default_email, help="Ex: 'usuario@exemplo.com'")
        email = email.strip()

    if email and not user_id:
        user_id = utils.get_user_id_by_email(email, cfg)
        if not user_id:
            st.error("E-mail não encontrado")
            return None

    return user_id if user_id else None


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
