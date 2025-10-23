from collections import Counter
from pathlib import Path
from typing import List

import pandas as pd
import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.schemas import qa as qa_schemas

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
qa_table = get_qa_table()

# Initialize session state variables
if "show_delete_confirmation" not in ss:
    ss.show_delete_confirmation = False


def main(user: dict):
    utils.title_ui(file)

    field_id = qp.get("field_id")
    if not field_id:
        st.error("Nenhum campo selecionado")
        return

    field = qa_crud.get_classification_field(qa_table, field_id)
    if not field:
        st.error(f"Campo {field_id} não encontrado")
        st.link_button("Voltar para Campos de QA", "/Campos_de_QA", use_container_width=True)
        return

    col_title, col_buttons = st.columns([4, 1])
    with col_title:
        st.header(f"📊 Campo: {field.name}")
    with col_buttons:
        display_delete_button(field)

    display_field_details(field)

    field_values = qa_crud.get_field_values_by_field(qa_table, field_id)
    if not field_values:
        st.info("Nenhum valor registrado para este campo")
        return

    display_analytics(field_values)
    display_values_table(field_values)


def display_delete_button(field: qa_schemas.ClassificationFieldDB):
    """Handle the delete button and confirmation workflow."""
    if not ss.show_delete_confirmation:
        if st.button("🗑️ Excluir Campo", type="primary", use_container_width=True):
            ss.show_delete_confirmation = True
            st.rerun()
    else:
        st.warning(f"Tem certeza que deseja excluir o campo {field.name}?")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("✓ Confirmar", type="primary", use_container_width=True):
                try:
                    qa_crud.delete_classification_field(qa_table, field.field_id)
                    st.success("Campo excluído com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao excluir campo: {str(e)}")
        with col2:
            if st.button("✗ Cancelar", use_container_width=True):
                ss.show_delete_confirmation = False


def display_field_details(field: qa_schemas.ClassificationFieldDB):
    """Display and handle the editable field details form."""
    with st.expander("📝 Detalhes do Campo", expanded=True):
        with st.form("edit_field_form"):
            name = st.text_input("Nome", value=field.name)
            description = st.text_area("Descrição", value=field.description, height=200)
            active = st.checkbox("Ativo", value=field.active)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**ID:** {field.field_id}")
                st.markdown(f"**Empresa:** {field.company_id}")
            with col2:
                st.markdown(f"**Criado em:** {field.created_at.strftime('%Y-%m-%d %H:%M')}")

            if st.form_submit_button("💾 Salvar Alterações"):
                try:
                    update_fields = {}
                    if name != field.name:
                        update_fields["name"] = name
                    if description != field.description:
                        update_fields["description"] = description
                    if active != field.active:
                        update_fields["active"] = active

                    if update_fields:
                        qa_crud.update_classification_field(qa_table, field.field_id, update_fields)
                        st.success("Campo atualizado com sucesso!")
                        st.rerun()
                    else:
                        st.info("Nenhuma alteração detectada")
                except Exception as e:
                    st.error(f"Erro ao atualizar campo: {str(e)}")


def display_analytics(field_values: List[qa_schemas.ChatFieldValueDB]):
    """Display analytics section with value frequencies and metrics."""
    st.subheader("📈 Análise dos Valores")

    # Initialize counter for individual values
    value_counts = Counter()
    total_values = 0

    # Count individual values if value.value is a list, otherwise count as is
    for value in field_values:
        try:
            # Try to evaluate as list
            val_list = eval(value.value)
            if isinstance(val_list, list):
                value_counts.update(val_list)
                total_values += len(val_list)
            else:
                value_counts[value.value] += 1
                total_values += 1
        except Exception as e:
            logger.error(f"Error evaluating value {value.value}: {e}")
            # If not a valid list, count as single value
            value_counts[value.value] += 1
            total_values += 1

    col3, col4 = st.columns(2)
    with col3:
        st.metric("Total de Classificações", total_values)
        st.metric("Valores Únicos", len(value_counts))

    with col4:
        st.markdown("**Valores Mais Comuns:**")
        for value, count in value_counts.most_common(5):
            percentage = (count / total_values) * 100
            st.markdown(f"- `{value}`: **{count}** ({percentage:.1f}%)")


def display_values_table(field_values: List[qa_schemas.ChatFieldValueDB]):
    """Display all field values in a table format."""
    st.subheader("🗃️ Todos os Valores")

    data = []
    for value in field_values:
        data.append(
            {
                "Chat ID": value.chat_id,
                "Valor": value.value,
                "Classificador": value.classifier_id,
                "Data": value.timestamp.strftime("%Y-%m-%d %H:%M"),
            }
        )

    df = pd.DataFrame(data)
    st.dataframe(
        df.sort_values("Data", ascending=False),
        use_container_width=True,
        column_config={
            "Chat ID": st.column_config.TextColumn("Chat ID", width="medium"),
            "Valor": st.column_config.TextColumn("Valor", width="medium"),
            "Classificador": st.column_config.TextColumn("Classificador", width="medium"),
            "Data": st.column_config.TextColumn("Data", width="medium"),
        },
    )


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
