import pandas as pd
import streamlit as st

from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.front import urls
from lexter_copilot.front.components.qa import chat_classification
from lexter_copilot.front.components.qa.utils import prepare_message_content
from lexter_copilot.logic.qa import dataset_preparation
from lexter_copilot.schemas import qa as qa_schemas

qa_table = get_qa_table()

TIME_COLORS = {
    "Primeira mensagem": ("#666666", "⚪"),  # Cinza médio para melhor contraste
    "01 0-5 seg": ("#2E7D32", "🟢"),  # Verde médio-escuro (média dos 4 primeiros verdes)
    "02 5-15 seg": ("#4CAF50", "🟢"),  # Verde base (mantido)
    "03 15-30 seg": ("#856404", "🟡"),  # Amarelo escuro (mantido)
    "04 30-60 seg": ("#9C6C04", "🟡"),  # Amarelo médio-escuro (mantido)
    "05 1-5 min": ("#B37400", "🟡"),  # Amarelo âmbar escuro (mantido)
    "06 5-60 min": ("#BF360C", "🟠"),  # Laranja avermelhado (média dos laranjas)
    "07 1-12 horas": ("#961717", "🔴"),  # Vermelho mais escuro (média dos vermelhos)
    "08 > 12 horas": ("#6A0F0F", "🔴"),  # Vermelho profundo (mantido)
}


def display_ticket_with_messages(
    user: dict,
    ticket_msgs_df: pd.DataFrame,
    ticket_id: str,
    col: st.delta_generator.DeltaGenerator,
    details_expanded: bool = True,
    msgs_expanded: bool = True,
    show_classification: bool = True,
) -> bool:
    """Display ticket messages"""
    col1, col2 = col.columns([3, 1])
    col1.subheader(f"Ver Ticket `{ticket_id}`")

    if len(ticket_msgs_df) == 0:
        st.error("Ticket não encontrado")
        return

    col2.text("")
    col2.download_button(
        label="📥 Download Mensagens do Ticket (CSV)",
        data=ticket_msgs_df.to_csv(index=False),
        file_name=f"ticket_{ticket_id}.csv",
        mime="text/csv",
        key=f"download_ticket_{ticket_id}",
        use_container_width=True,
    )

    _display_ticket_details(user, ticket_msgs_df, ticket_id, col, details_expanded)

    if show_classification:
        chat_classification.display_classification(ticket_id, st)

    col.write("### Mensagens do Ticket")

    with col.expander("Mensagens do Ticket", expanded=msgs_expanded):
        display_ticket_messages(ticket_msgs_df, col)
    return True


def _display_ticket_details(
    user: dict,
    ticket_msgs_df: pd.DataFrame,
    selected_ticket: str,
    col: st.delta_generator.DeltaGenerator,
    expanded: bool = True,
):
    """Display detailed ticket statistics in an expander"""
    _display_ticket_tags(user, selected_ticket, col)
    with col.expander("📊 Detalhes do Ticket", expanded=expanded):
        _display_basic_info(ticket_msgs_df, col)
        _display_response_times(ticket_msgs_df, col)


def _display_basic_info(ticket_msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator):
    """Display basic ticket information"""
    applicant_name = ticket_msgs_df["applicantname"].iloc[0] if not pd.isna(ticket_msgs_df["applicantname"].iloc[0]) else "N/A"
    sender_counts = ticket_msgs_df["sender_type"].value_counts()

    col1, col2, _ = col.columns(3)

    with col1:
        col1.markdown("##### 📌 Informações Básicas")
        col1.markdown(
            f"""
        - **Solicitante:** {applicant_name}
        - **Total de Mensagens:** {len(ticket_msgs_df)}
        """
        )

    with col2:
        col2.markdown("##### 👥 Mensagens por Remetente")
        for sender, count in sender_counts.items():
            col2.markdown(f"- {sender}: **{count}**")


def _display_response_times(ticket_msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator):
    """Display response time statistics"""
    col.markdown("##### ⏱️ Tempos de Resposta")
    col1, col2, col3 = col.columns(3)

    response_stats = dataset_preparation.calculate_response_stats(ticket_msgs_df)
    sender_types = {dataset_preparation.APPLICANT: col1, dataset_preparation.ASSISTANT: col2, dataset_preparation.OFFICE: col3}

    for sender, sender_col in sender_types.items():
        with sender_col:
            sender_col.markdown(f"**{sender}**")
            if sender in response_stats.index:
                _display_time_stats(response_stats.loc[sender], sender_col)


def _display_ticket_tags(user: dict, ticket_id: str, col: st.delta_generator.DeltaGenerator):
    """Display ticket tags and tag management UI"""
    col.markdown("##### Tags")

    # Get data
    company_id = "lexter"
    tags = qa_crud.get_chat_tags(qa_table, ticket_id)
    available_tags = qa_crud.get_company_tags(qa_table, company_id)

    # Display existing tags
    if not tags:
        col.markdown("*Nenhuma tag atribuída*")
    else:
        _display_existing_tags(tags, col)

    # Display add tag UI
    _display_add_tag_ui(user, ticket_id, company_id, available_tags, col)


def _display_existing_tags(tags: list, col: st.delta_generator.DeltaGenerator):
    """Display list of existing tags with remove buttons"""
    for tag in tags:
        tag_def = qa_crud.get_tag_definition_by_id(qa_table, tag.tag_id)
        if not tag_def:
            continue

        tag_col, remove_col = col.columns([8, 1])

        # Display tag with color
        color = tag_def.color if tag_def.color else "#808080"
        tag_text = f"🏷️ {tag_def.tag_name}"
        if tag.value is False:
            tag_text += " (Não)"
        if tag.reason:
            tag_text += f" - {tag.reason}"

        tag_col.markdown(
            f'<div style="background-color:{color}20; padding:8px; border-radius:4px; border:1px solid {color}">'
            f'<a href="{urls.qa_tag(tag_def.tag_id)}" style="color:{color}; text-decoration:none">'
            f"{tag_text}</a></div>",
            unsafe_allow_html=True,
        )

        # Remove button
        if remove_col.button("🗑️", key=f"remove_tag_{tag.ticket_id}_{tag.tag_id}", type="secondary", use_container_width=True):
            qa_crud.delete_chat_tag(qa_table, tag.ticket_id, tag.tag_id)
            st.rerun()


def _display_add_tag_ui(user: dict, ticket_id: str, company_id: str, available_tags: list, col: st.delta_generator.DeltaGenerator):
    """Display UI for adding new tags"""
    with col.expander("➕ Atribuir Tag"):
        col1, col2 = st.columns([3, 1])

        # Tag selection dropdown
        tag_options = {t.tag_name: t for t in available_tags}
        selected_tag_name = col1.selectbox("Selecione uma tag:", options=list(tag_options.keys()), key="tag_select")

        # Value radio
        value = col1.radio("Valor:", ["Sim", "Não"], horizontal=True, key="tag_value")
        value = value == "Sim"

        # Optional reason
        reason = col1.text_input("Motivo (opcional):", key="tag_reason")

        # Add button
        col2.write("")  # Spacing
        col2.write("")  # Additional spacing
        if col2.button("➕ Atribuir", use_container_width=True):
            selected_tag = tag_options[selected_tag_name]
            new_tag = qa_schemas.ChatTagDB(
                chat_id=ticket_id,
                tag_id=selected_tag.tag_id,
                company_id=company_id,
                tagger_id=user["username"],
                value=value,
                reason=reason if reason else None,
            )
            qa_crud.insert_chat_tag(qa_table, new_tag)
            st.rerun()


def _display_time_stats(stats: pd.Series, col: st.delta_generator.DeltaGenerator):
    """Display formatted time statistics"""
    stat_labels = {"mean": "Média", "median": "Mediana", "min": "Mínimo"}

    for stat_name, value in stats.items():
        if pd.isna(value):
            continue

        time_str = f"{value:.1f}s" if value < 60 else f"{value/60:.1f}min" if value < 3600 else f"{value/3600:.1f}h"
        col.markdown(f"- {stat_labels[stat_name]}: {time_str}")


def display_tickets_messages(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator):
    """Display a list of tickets with messages."""
    if len(tickets_df) == 0:
        col.info("Nenhum ticket encontrado.")
        return

    # Number of tickets to display per page
    TICKETS_PER_PAGE = 10

    # Calculate total pages
    total_tickets = len(tickets_df)
    total_pages = (total_tickets + TICKETS_PER_PAGE - 1) // TICKETS_PER_PAGE

    # Add page selector
    col1, col2 = col.columns([4, 1])
    col1.subheader("Tickets")
    page = col2.number_input("Página", min_value=1, max_value=max(1, total_pages), value=1)

    # Calculate start and end indices for current page
    start_idx = (page - 1) * TICKETS_PER_PAGE
    end_idx = min(start_idx + TICKETS_PER_PAGE, total_tickets)

    # Display pagination info
    col2.markdown(f"Mostrando tickets {start_idx + 1}-{end_idx} de {total_tickets}")

    # Display tickets for current page
    page_tickets = tickets_df.iloc[start_idx:end_idx]
    for _, ticket in page_tickets.iterrows():
        ticket_id = ticket["id"]
        ticket_msgs_df = msgs_df[msgs_df["ticket_id"] == ticket_id]
        num_messages = len(ticket_msgs_df)
        first_msg_date = ticket_msgs_df.iloc[0]["timestamp"].strftime("%d/%m/%Y")

        with col.container():
            col1, col2 = col.columns([4, 1])
            with col1.expander(f"🎫 Ticket {ticket_id} | 📅 {first_msg_date} | 💬 {num_messages} mensagens", expanded=False):
                display_ticket_messages(ticket_msgs_df, st)
            with col2:
                col2.link_button("Ver Ticket", urls.ticket(ticket_id), use_container_width=True)


def display_ticket_messages(ticket_msgs_df: pd.DataFrame, col: st.delta_generator.DeltaGenerator):
    """Display all messages in a ticket"""
    for _, msg in ticket_msgs_df.iterrows():
        display_message_row(msg, col)


def display_message_row(msg, col: st.delta_generator.DeltaGenerator):
    """Display a single message row with timestamp, sender and content."""
    cols = col.columns([1, 8, 1, 1])

    # Column 1: Sender type
    with cols[0]:
        cols[0].text(msg["sender_type"])

    # Column 2: Message body
    with cols[1]:
        formatted_text = prepare_message_content(msg)
        cols[1].markdown(formatted_text, unsafe_allow_html=False)

    # Column 3: Timestamp
    with cols[2]:
        cols[2].text(f"{msg['timestamp'].strftime('%d/%m')} | {msg['timestamp'].strftime('%H:%M:%S')}")

    # Column 4: Time since last
    with cols[3]:
        if not pd.isna(msg["time_since_last"]):
            color, emoji = TIME_COLORS.get(msg["time_group"], ("#000000", "⚫"))
            cols[3].markdown(
                f'{emoji} <span style="color:{color}">{msg["time_group"]} ({msg["time_since_last"]:.1f}s)</span>', unsafe_allow_html=True
            )

    col.divider()
