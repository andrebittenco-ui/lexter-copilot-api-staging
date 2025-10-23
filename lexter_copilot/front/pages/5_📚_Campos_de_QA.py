from pathlib import Path

import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import auth, page_config, sidebar, urls, utils
from lexter_copilot.schemas.qa import ClassificationFieldDB

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
qa_table = get_qa_table()


def main(user: dict):
    utils.title_ui(file)

    # Get all classification fields
    fields = qa_crud.get_classification_fields(qa_table)

    if not fields:
        st.info("Nenhum campo de classificação encontrado.")
        return

    display_fields_ui(fields)

    st.divider()

    add_new_field_ui()


def display_field_card(field: ClassificationFieldDB):
    """Display a single classification field as a card."""
    with st.container():
        col1, col2 = st.columns([4, 1])
        with col1.expander(f"**{field.name}** (ID: {field.field_id})", expanded=False):
            col1a, col1b = st.columns([1, 1])
            with col1a:
                st.markdown(f"**ID:** {field.field_id}")
                st.markdown(f"**Empresa:** {field.company_id}")
            with col1b:
                st.markdown(f"**Criado em:** {field.created_at.strftime('%Y-%m-%d %H:%M')}")
                st.markdown(f"**Ativo:** {'Sim' if field.active else 'Não'}")
            st.text_area("Descrição", value=field.description, disabled=True, height=200)
        with col2:
            st.link_button("Ver Detalhes", urls.qa_field(field.field_id), use_container_width=True)


def display_fields_ui(fields: list[ClassificationFieldDB]):
    """Display all classification fields."""
    st.subheader("📊 Campos de Classificação")
    for field in fields:
        display_field_card(field)


def add_new_field_ui():
    """Display and handle the form for adding a new classification field."""
    st.subheader("➕ Novo Campo")

    with st.form("new_field_form"):
        st.caption("* Campos obrigatórios")

        field_id = st.text_input("ID do Campo*", help="Identificador único do campo (ex: subject, status, priority)")

        name = st.text_input("Nome do Campo*", help="Nome de exibição do campo")

        description = st.text_area("Descrição*", help="Descrição do propósito e uso do campo", height=200)

        active = st.checkbox("Campo Ativo", value=True, help="Define se o campo está ativo para uso")

        submitted = st.form_submit_button("Adicionar Campo")

        if submitted:
            if not field_id or not name or not description:
                st.error("Por favor preencha todos os campos obrigatórios")
                return

            # Check if field already exists
            existing_field = qa_crud.get_classification_field(qa_table, field_id)
            if existing_field:
                st.error(f"Já existe um campo com o ID '{field_id}'. " "Por favor, escolha um ID diferente ou edite o campo existente.")
                return

            try:
                new_field = ClassificationFieldDB(
                    field_id=field_id,
                    name=name,
                    description=description,
                    company_id="lexter",
                    active=active,
                )

                qa_crud.insert_classification_field(qa_table, new_field)
                st.success("Campo adicionado com sucesso!")
                st.rerun()

            except Exception as e:
                st.error(f"Erro ao adicionar campo: {str(e)}")


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
