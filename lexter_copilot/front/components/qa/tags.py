import asyncio
from collections import Counter
from typing import List, Optional

import nest_asyncio
import pandas as pd
import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import urls
from lexter_copilot.front.components.qa import msgs
from lexter_copilot.front.components.qa import ticket_dataset_preparation as dp
from lexter_copilot.front.components.qa.ticket_messages import TIME_COLORS, prepare_message_content
from lexter_copilot.logic.qa.ticket_tag_prediction import predict_ticket_tag_from_data
from lexter_copilot.schemas import qa as qa_schemas

# Apply nest_asyncio to allow nested event loops
nest_asyncio.apply()

ss = st.session_state
qa_table = get_qa_table()


# Initialize session state variables
if "show_delete_confirmation" not in ss:
    ss.show_delete_confirmation = False


def display_tags_ui(tags: list[qa_schemas.TagDefinitionDB]):
    """Display all tags."""
    st.subheader("🏷️ Tags")
    for tag in tags:
        display_tag_card(tag)


def display_tag_card(tag: qa_schemas.TagDefinitionDB):
    """Display a single tag as a card."""
    # Get tickets with this tag and count positives
    tickets_with_tag = qa_crud.get_tickets_by_tag(qa_table, tag.tag_id, tag.company_id)
    num_positives = sum(1 for t in tickets_with_tag if t.value)
    total_tickets = len(tickets_with_tag)
    positive_pct = (num_positives / total_tickets * 100) if total_tickets else 0

    # Create colored tag container
    color = tag.color if tag.color else "#808080"
    # Create clickable tag card with key info
    st.markdown(
        f"""
        <a href="{urls.qa_tag(tag.tag_id)}" style="text-decoration:none">
            <div style="background-color:{color}10; border:1px solid {color}; border-radius:4px; padding:12px; margin:4px 0">
                <div style="display:flex; justify-content:space-between; align-items:center">
                    <div>
                        <span style="color:{color}; font-size:16px; font-weight:500">🏷️ {tag.tag_name}</span>
                        <span style="color:{color}; margin-left:12px">{num_positives}/{total_tickets} <strong>({positive_pct:.0f}%)</strong></span>
                    </div>
                    <span style="color:{color}80; font-size:13px">ID: {tag.tag_id} • Criado em: {tag.created_at.strftime('%Y-%m-%d')}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def add_new_tag_ui(user: dict):
    """Display and handle the form for adding a new tag."""
    st.subheader("➕ Nova Tag")

    with st.form("new_tag_form"):
        st.caption("* Campos obrigatórios")

        tag_name = st.text_input("Nome da Tag*", help="Nome da tag (ex: valor_alto, desinteresse, sem_documentos, concorrente)", max_chars=200)
        description = st.text_area(
            "Descrição*",
            help="Descreva detalhadamente quando uma mensagem deve receber esta tag. Esta descrição será usada como instrução para classificação automática.",
            height=200,
            placeholder="Descreva detalhadamente quando uma mensagem deve receber esta tag.\n\nExemplo:\nEsta tag deve ser aplicada quando:\n1. A mensagem contém palavras de urgência como 'urgente', 'emergência'\n2. O contexto indica necessidade de resposta imediata\n3. Há menção a prazos curtos ou vencidos",
        )
        color = st.color_picker("Cor", value="#808080")

        submitted = st.form_submit_button("Criar Tag")

    if submitted:
        if not all([tag_name, description]):
            st.error("Por favor preencha todos os campos obrigatórios")
            return

        # Check if tag exists
        existing_tag = qa_crud.get_tag_definition_by_name(qa_table, "lexter", tag_name)
        if existing_tag:
            st.error(f"Já existe uma tag com o nome '{tag_name}'. Por favor, escolha um nome diferente ou edite a tag existente.")
            return

        try:
            new_tag = qa_schemas.TagDefinitionDB(tag_name=tag_name, description=description, company_id="lexter", color=color)
            qa_crud.insert_tag_definition(qa_table, new_tag)
            st.success("Tag criada com sucesso!")

            # Suggest going to tag page to refine
            st.info("Para refinar a descrição e testar a tag, acesse a página da tag")

            col1, col2 = st.columns(2)
            with col1:
                st.link_button("Ir para página da tag", urls.qa_tag(new_tag.tag_id), use_container_width=True)
            with col2:
                if st.button("Continuar criando tags", use_container_width=True):
                    st.rerun()

        except Exception as e:
            st.error(f"Erro ao criar tag: {str(e)}")
            return


def display_delete_button(tag: qa_schemas.TagDefinitionDB):
    """Handle the delete button and confirmation workflow."""
    if not ss.show_delete_confirmation:
        if st.button("🗑️ Excluir Tag", type="primary", use_container_width=True):
            ss.show_delete_confirmation = True
            st.rerun()
    else:
        st.warning(f"Tem certeza que deseja excluir a tag {tag.tag_name}?")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("✓ Confirmar", type="primary", use_container_width=True):
                try:
                    qa_crud.delete_tag_definition(qa_table, tag.company_id, tag.tag_name)
                    st.success("Tag excluída com sucesso!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Erro ao excluir tag: {str(e)}")
        with col2:
            if st.button("✗ Cancelar", use_container_width=True):
                ss.show_delete_confirmation = False


def display_edit_form(tag_def: qa_schemas.TagDefinitionDB):
    """Display and handle the tag editing form."""
    with st.expander("📝 Detalhes da Tag", expanded=True):
        with st.form("edit_tag_form"):
            # Input fields in two columns
            col1, col2 = st.columns([2, 1])
            with col1:
                name = st.text_input("Nome", value=tag_def.tag_name)
                description = st.text_area("Descrição", value=tag_def.description or "", height=200)
            with col2:
                # Metadata display
                category = st.text_input("Categoria", value=tag_def.category or "")
                color = st.color_picker("Cor", value=tag_def.color or "#000000")
                st.markdown(f"**ID:** {tag_def.tag_id}")
                st.markdown(f"**Criado em:** {tag_def.created_at.strftime('%Y-%m-%d %H:%M')}")
                st.markdown(f"**Atualizado em:** {tag_def.updated_at.strftime('%Y-%m-%d %H:%M')}")
                st.markdown(f"**Empresa:** {tag_def.company_id}")

            # Handle form submission
            if st.form_submit_button("💾 Salvar Alterações"):
                _handle_tag_definition_update(tag_def, name, description, color, category)


def _handle_tag_definition_update(tag_def: qa_schemas.TagDefinitionDB, name: str, description: str, color: str, category: str):
    """Handle tag update form submission."""
    try:
        update_fields = {
            k: v
            for k, v in {
                "tag_name": name if name != tag_def.tag_name else None,
                "description": description if description != tag_def.description else None,
                "color": color if color != tag_def.color else None,
                "category": category if category != tag_def.category else None,
            }.items()
            if v is not None
        }

        if update_fields:
            qa_crud.update_tag_definition(qa_table, tag_def.tag_id, update_fields)
            st.success("Tag atualizada com sucesso!")
            st.rerun()
        else:
            st.info("Nenhuma alteração detectada")
    except Exception as e:
        st.error(f"Erro ao atualizar tag: {str(e)}")


def _rerun_existing_tickets(
    tag_def: qa_schemas.TagDefinitionDB, msgs_df: pd.DataFrame, tickets_df: pd.DataFrame, ticket_tags: List[qa_schemas.TicketTagDB]
):
    """Rerun tag tests on existing tagged tickets."""
    existing_tickets_df = tickets_df[tickets_df["id"].isin({t.ticket_id for t in ticket_tags})]
    num_existing = len(existing_tickets_df)

    if existing_tickets_df.empty:
        st.warning("Nenhum ticket existente encontrado no período selecionado")
        return

    _run_tests_with_cost(tag_def, msgs_df, existing_tickets_df, num_existing, "Rerodando predição")


def display_test_section(
    tag_def: qa_schemas.TagDefinitionDB,
    ticket_tags: List[qa_schemas.TicketTagDB],
    msgs_df: pd.DataFrame,
    tickets_df: pd.DataFrame,
):
    """Display and handle the tag testing section."""
    # Add rerun button before dataset generation
    num_existing = len(ticket_tags)
    rerun_button = _display_cost_button(num_existing, "🔄 Rerodar predição")

    st.subheader("🧪 Testar e Refinar Tag")
    with st.expander("ℹ️ Como funciona o teste de tags?"):
        st.write(msgs.TEST_TAG_HELP_MSG)

    if msgs_df is None:
        return

    # Run retest on existing tickets if button clicked
    if rerun_button:
        _rerun_existing_tickets(tag_def, msgs_df, tickets_df, ticket_tags)

    refine_dataset = st.checkbox("Refinar dataset antes de testar", value=False)
    if refine_dataset:
        filtered_tickets_df = dp.display_ticket_filter_ui(msgs_df, tickets_df)
        if filtered_tickets_df is None or filtered_tickets_df.empty:
            return
    else:
        filtered_tickets_df = tickets_df

    # Remove tickets that already have this tag
    tagged_ticket_ids = {t.ticket_id for t in ticket_tags}
    filtered_tickets_df = filtered_tickets_df[~filtered_tickets_df["id"].isin(tagged_ticket_ids)]

    if filtered_tickets_df.empty:
        st.warning("Todos os tickets filtrados já possuem esta tag")
        return

    # Display test configuration and get number of tickets to test
    num_test_tickets = _display_test_config(filtered_tickets_df)

    # Run tests if requested
    if _display_cost_button(num_test_tickets, "🧪 Rodar predição"):
        _run_tests_with_cost(tag_def, msgs_df, filtered_tickets_df, num_test_tickets, "Testando tag")


def _display_test_config(filtered_tickets_df: pd.DataFrame) -> int:
    """Display test configuration options and return number of test tickets."""
    st.success(f"Carregados {len(filtered_tickets_df)} tickets para teste")
    num_test_tickets = st.number_input("Número de tickets para testar", min_value=1, max_value=100, value=10)
    _display_cost_estimate(num_test_tickets)
    return num_test_tickets


def _display_cost_estimate(num_tickets: int, cost_per_test: float = 0.015) -> None:
    """Display estimated cost for number of tickets."""
    estimated_cost = num_tickets * cost_per_test
    st.caption(f"Custo estimado para os {num_tickets} tickets selecionados: ~${estimated_cost:.2f} USD")


def _display_cost_button(num_tickets: int, button_prefix: str, cost_per_test: float = 0.01) -> bool:
    """Display button with cost estimate and return click status."""
    estimated_cost = num_tickets * cost_per_test
    return st.button(f"{button_prefix} {num_tickets} Tickets (~${estimated_cost:.2f} USD)", use_container_width=True)


def _run_tests_with_cost(
    tag_def: qa_schemas.TagDefinitionDB, msgs_df: pd.DataFrame, tickets_df: pd.DataFrame, num_tickets: int, progress_msg: str
) -> None:
    """Run tests on tickets and save results."""
    st.info(f"{progress_msg} para todos os {num_tickets} tickets")

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(_run_tag_tests(tag_def, msgs_df, tickets_df, num_tickets))
        st.rerun()
    except Exception as e:
        st.error(f"Erro ao processar tickets: {str(e)}")
    finally:
        loop.close()


async def _run_tag_tests(
    tag_def: qa_schemas.TagDefinitionDB,
    msgs_df: pd.DataFrame,
    tickets_df: pd.DataFrame,
    num_tickets: int,
) -> List[Optional[qa_schemas.TicketTagDB]]:
    """Run tag tests on selected tickets and display results."""
    with st.spinner("Rodando tag nos tickets selecionados..."):
        test_tickets_df = tickets_df.sample(n=min(num_tickets, len(tickets_df)))
        return await _process_test_tickets(tag_def, msgs_df, test_tickets_df)


def _save_ticket_tag(ticket_tag: Optional[qa_schemas.TicketTagDB]) -> bool:
    """Save a single ticket tag prediction to database.

    Returns:
        bool: True if save was successful, False otherwise
    """
    if not ticket_tag:
        return False

    try:
        qa_crud.insert_ticket_tag(qa_table, ticket_tag)
        return True
    except Exception as e:
        st.error(f"Erro ao salvar tag para ticket {ticket_tag.ticket_id}: {str(e)}")
        return False


async def _predict_and_save_ticket_tag(
    ticket_id: str, tag_def: qa_schemas.TagDefinitionDB, ticket_msgs_df: pd.DataFrame
) -> Optional[qa_schemas.TicketTagDB]:
    """Predict tag for a ticket and save the result.

    Returns:
        The predicted and saved TicketTagDB, or None if prediction/save failed
    """
    result = await predict_ticket_tag_from_data(ticket_id, tag_def, ticket_msgs_df)
    if result and _save_ticket_tag(result):
        return result
    return None


async def _process_test_tickets(
    tag_def: qa_schemas.TagDefinitionDB, msgs_df: pd.DataFrame, test_tickets_df: pd.DataFrame
) -> List[Optional[qa_schemas.TicketTagDB]]:
    """Process each test ticket and return results."""
    status_text = st.empty()
    progress_bar = st.progress(0.0)
    results = []

    # Create list of coroutines for all tickets
    tasks = []
    for _, ticket in test_tickets_df.iterrows():
        ticket_id = ticket["id"]
        ticket_msgs_df = msgs_df[msgs_df["ticket_id"] == ticket_id]
        tasks.append(_predict_and_save_ticket_tag(ticket_id, tag_def, ticket_msgs_df))

    # Run predictions concurrently
    for i, (ticket, result) in enumerate(zip(test_tickets_df.itertuples(), await asyncio.gather(*tasks))):
        ticket_id = ticket.id  # Access id as attribute instead of dict key
        progress_bar.progress((i + 1) / len(test_tickets_df))
        status_text.text(f"Analisando ticket {i+1} de {len(test_tickets_df)}: {ticket_id}")
        results.append(result)

    progress_bar.empty()
    status_text.empty()
    return results


def display_analytics(ticket_tags: List[qa_schemas.TicketTagDB]):
    """Display analytics section with tag usage metrics."""

    total_tickets = len(ticket_tags)
    unique_taggers = len(set(tag.tagger_id for tag in ticket_tags))

    # Count positive and negative tags
    positive_tags = sum(1 for tag in ticket_tags if tag.value)
    negative_tags = sum(1 for tag in ticket_tags if not tag.value)

    pos_percentage = (positive_tags / total_tickets * 100) if total_tickets > 0 else 0
    neg_percentage = (negative_tags / total_tickets * 100) if total_tickets > 0 else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total de Tickets", total_tickets)
    with col2:
        st.metric("Usuários Distintos", unique_taggers)
    with col3:
        st.metric("Positivos", f"{positive_tags} ({pos_percentage:.1f}%)")
    with col4:
        st.metric("Negativos", f"{negative_tags} ({neg_percentage:.1f}%)")

    # Análise por tagger
    tagger_counts = Counter(tag.tagger_id for tag in ticket_tags)
    st.markdown("**Top Taggers:**")
    for tagger, count in tagger_counts.most_common(5):
        percentage = (count / total_tickets) * 100
        st.markdown(f"- `{tagger}`: **{count}** ({percentage:.1f}%)")


def display_tickets_table(ticket_tags: List[qa_schemas.TicketTagDB], msgs_df: pd.DataFrame):
    """Display all tagged tickets in a table format."""
    if not ticket_tags:
        st.info("Nenhum ticket marcado com esta tag")
        return

    # Get messages for all tickets
    ticket_ids = [tag.ticket_id for tag in ticket_tags]
    filtered_msgs_df = msgs_df[msgs_df["ticket_id"].isin(ticket_ids)].copy().reset_index(drop=True)

    if filtered_msgs_df.empty:
        st.info("Nenhum ticket marcado com esta tag")
        return

    # Split tickets into positive and negative
    positive_ticket_tags = [tt for tt in ticket_tags if tt.value]
    negative_ticket_tags = [tt for tt in ticket_tags if not tt.value]

    tab_pos, tab_neg = st.tabs(["✅ Positivos", "❌ Negativos"])

    with tab_pos:
        display_tickets_page(positive_ticket_tags, filtered_msgs_df)

    with tab_neg:
        display_tickets_page(negative_ticket_tags, filtered_msgs_df)


def display_tickets_page(ticket_tags: List[qa_schemas.TicketTagDB], msgs_df: pd.DataFrame):
    """Display a paginated list of tickets with their messages."""
    if len(ticket_tags) == 0:
        st.info("Nenhum ticket encontrado")
        return

    # Setup pagination
    pagination_info = _setup_pagination(ticket_tags)
    page_ticket_tags = _get_page_tickets(ticket_tags, pagination_info)

    # Display tickets
    for ticket_tag in page_ticket_tags:
        _display_ticket(ticket_tag, msgs_df)


def _setup_pagination(ticket_tags: List[qa_schemas.TicketTagDB]) -> dict:
    """Setup pagination controls and return pagination info."""
    total_tickets = len(ticket_tags)
    TICKETS_PER_PAGE = 10
    total_pages = (total_tickets + TICKETS_PER_PAGE - 1) // TICKETS_PER_PAGE

    # Add page selector
    col1, col2 = st.columns([4, 1])
    tab_type = "Positivos" if ticket_tags[0].value else "Negativos"
    col1.subheader(f"Tickets {tab_type}")

    page = col2.number_input(f"Página ({tab_type})", min_value=1, max_value=max(1, total_pages), value=1, key=f"page_{tab_type.lower()}")

    # Calculate page range
    start_idx = (page - 1) * TICKETS_PER_PAGE
    end_idx = min(start_idx + TICKETS_PER_PAGE, total_tickets)
    col2.markdown(f"Mostrando tickets {start_idx + 1}-{end_idx} de {total_tickets}")

    return {"start_idx": start_idx, "end_idx": end_idx}


def _get_page_tickets(ticket_tags: List[qa_schemas.TicketTagDB], pagination_info: dict) -> List[qa_schemas.TicketTagDB]:
    """Get tickets for current page."""
    return ticket_tags[pagination_info["start_idx"] : pagination_info["end_idx"]]


def _display_ticket(ticket_tag: qa_schemas.TicketTagDB, msgs_df: pd.DataFrame):
    """Display a single ticket with its messages."""
    ticket_msgs = msgs_df[msgs_df["ticket_id"] == ticket_tag.ticket_id]
    num_messages = len(ticket_msgs)
    first_msg_date = ticket_msgs.iloc[0]["timestamp"].strftime("%d/%m/%Y")

    with st.expander(f"🎫 Ticket {ticket_tag.ticket_id} | 📅 {first_msg_date} | 💬 {num_messages} mensagens"):
        _display_ticket_header(ticket_tag.ticket_id)
        _display_ticket_tag_edit_form(ticket_tag)
        _display_messages(ticket_msgs)


def _display_ticket_header(ticket_id: str):
    """Display ticket header with ID and view button."""
    with st.container():
        header_col1, header_col2 = st.columns([4, 1])
        with header_col1:
            st.subheader(f"Ticket {ticket_id}")
        with header_col2:
            st.link_button("Ver Ticket", urls.ticket(ticket_id), use_container_width=True)


def _display_ticket_tag_edit_form(ticket_tag: qa_schemas.TicketTagDB):
    """Display and handle tag editing form."""
    with st.form(f"edit_tag_{ticket_tag.ticket_id}"):
        col1, col2 = st.columns([4, 1])
        with col1:
            new_value = st.checkbox("Tag Value", value=ticket_tag.value)
            new_reason = st.text_area("Motivo", value=ticket_tag.reason if ticket_tag.reason else "", height=250)
            if st.form_submit_button("Atualizar Ticket Tag"):
                updated_ticket_tag = qa_schemas.TicketTagDB(
                    ticket_id=ticket_tag.ticket_id,
                    tag_id=ticket_tag.tag_id,
                    company_id=ticket_tag.company_id,
                    tagger_id=ticket_tag.tagger_id,
                    timestamp=ticket_tag.timestamp,
                    value=new_value,
                    reason=new_reason,
                )
                _handle_ticket_tag_update(updated_ticket_tag)
        with col2:
            # Show current tag values
            st.markdown("#### Valores Atuais")
            st.markdown(f"**Ticket ID:** {ticket_tag.ticket_id}")
            st.markdown(f"**Tag ID:** {ticket_tag.tag_id}")
            st.markdown(f"**Company ID:** {ticket_tag.company_id}")
            st.markdown(f"**Tagger ID:** {ticket_tag.tagger_id}")
            st.markdown(f"**Timestamp:** {ticket_tag.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")


def _handle_ticket_tag_update(updated_ticket_tag: qa_schemas.TicketTagDB):
    """Handle tag update submission."""
    try:
        qa_crud.update_ticket_tag(qa_table, updated_ticket_tag)
        st.success("Tag atualizada com sucesso!")
    except Exception as e:
        st.error(f"Erro ao atualizar tag: {str(e)}")


def _display_messages(ticket_msgs_df: pd.DataFrame):
    """Display messages for a ticket."""
    st.markdown("#### Mensagens")
    for _, msg in ticket_msgs_df.iterrows():
        cols = st.columns([1, 8, 1, 1])

        cols[0].text(msg["sender_type"])
        formatted_text = prepare_message_content(msg)
        cols[1].markdown(formatted_text, unsafe_allow_html=False)
        cols[2].text(f"{msg['timestamp'].strftime('%d/%m')} | {msg['timestamp'].strftime('%H:%M:%S')}")

        if not pd.isna(msg["time_since_last"]):
            color, emoji = TIME_COLORS.get(msg["time_group"], ("#000000", "⚫"))
            cols[3].markdown(
                f'{emoji} <span style="color:{color}">{msg["time_group"]} ({msg["time_since_last"]:.1f}s)</span>', unsafe_allow_html=True
            )
        st.divider()


if __name__ == "__main__":
    qa_table = get_qa_table()
    ticket_id = "01JKDPETHREZ6TBWVCPRVCP3A8"
    tag_id = "ebee5e39-1db9-4a59-9b12-a1c490a7597a"
    # Get tag definition
    tag_def = qa_crud.get_tag_definition_by_id(qa_table, tag_id)

    # Get messages and tickets data
    msgs_df, tickets_df = dp.load_msgs_tickets_dataset(None, None, False)

    # Get existing tickets with this tag
    ticket_tags = qa_crud.get_tickets_by_tag(qa_table, tag_id, "lexter")
    filtered_tickets_df = tickets_df[tickets_df["id"].isin({t.ticket_id for t in ticket_tags})]
    num_test_tickets = len(filtered_tickets_df)
