from pathlib import Path

import streamlit as st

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

    case_id = utils.get_param("case_id", qp)
    if not case_id:
        st.warning("Sem caso selecionado. Acesse **Casos de um usuário** no menu lateral para escolher um.")
        st.stop()

    try:
        case = c_crud.get_case(table, case_id, load_documents=True, load_task_executions=True)
        if not case:
            st.error("Caso não encontrado")
            st.stop()

        col0, _, col1 = st.columns([2, 4, 2])
        buttons.button2(col0, "↩️ Voltar para Casos", urls.cases_by_user())

        st.subheader(f"Caso {case.id}")

        # Informações básicas do caso
        st.write(f"- Cliente: `{case.client}`")
        st.write(f"- Área: `{case.area}`")
        st.write(f"- Tipo de Peça (Macro): `{case.legal_piece_macro_type}`")
        st.write(f"- Tipo de Peça (Micro): `{case.legal_piece_micro_type}`")
        st.write(f"- Data/Hora: `{utils.get_timestamp_str(case.timestamp)}`")

        # Documentos do caso
        if case.documents:
            st.subheader("Documentos")
            with st.expander(f"📄 Documentos ({len(case.documents)})", expanded=False):
                for doc in case.documents:
                    st.markdown("---")  # Add separator between documents
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"- ID: `{doc.document_id}`")
                        st.write(f"- Tipo: `{doc.doc_type}`")
                        if doc.summary:
                            st.write(f"- Resumo: {doc.summary}")
                    with col2:
                        if doc.location_get_url:
                            st.download_button(
                                "⬇️ Baixar documento", doc.location_get_url, file_name=f"documento_{doc.document_id}.pdf", mime="application/pdf"
                            )

        # Execuções de tarefas
        if case.task_executions:
            st.subheader("Execuções de Tarefas")
            with st.expander(f"⚙️ Execuções de Tarefas ({len(case.task_executions)})", expanded=False):
                for exec_name, task_exec in case.task_executions.items():
                    st.markdown("---")  # Add horizontal line between tasks
                    st.write(f"**Task:** `{exec_name}`")
                    status_color = "🟢" if task_exec.status == "completed" else "🔴" if task_exec.status == "failed" else "🟡"
                    st.write(f"{status_color} **Status:** `{task_exec.status}`")

                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Iniciado em:**\n`{utils.get_timestamp_str(task_exec.started_at)}`")
                    with col2:
                        if task_exec.completed_at:
                            st.write(f"**Concluído em:**\n`{utils.get_timestamp_str(task_exec.completed_at)}`")

                    if task_exec.task_result:
                        st.write("**Resultado:**")
                        st.code(task_exec.task_result)

                    if task_exec.error:
                        st.error(task_exec.error)

    except Exception as e:
        st.error(f"Erro ao carregar caso: {str(e)}")
        st.stop()


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
