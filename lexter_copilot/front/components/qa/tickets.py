import pandas as pd
import streamlit as st

from lexter_copilot.front import urls


def display_tickets_cards(filtered_tickets_df: pd.DataFrame) -> None:
    """Display ticket cards in an expandable container with pagination."""
    # Number of tickets to display per page
    TICKETS_PER_PAGE = 10

    # Calculate total pages
    total_tickets = len(filtered_tickets_df)
    total_pages = (total_tickets + TICKETS_PER_PAGE - 1) // TICKETS_PER_PAGE

    # Add page selector
    col1, col2 = st.columns([4, 1])
    col1.subheader("Tickets")
    page = col2.number_input("Página", min_value=1, max_value=max(1, total_pages), value=1)

    # Calculate start and end indices for current page
    start_idx = (page - 1) * TICKETS_PER_PAGE
    end_idx = min(start_idx + TICKETS_PER_PAGE, total_tickets)

    # Display pagination info
    col2.markdown(f"Mostrando tickets {start_idx + 1}-{end_idx} de {total_tickets}")

    # Display tickets for current page
    for idx in range(start_idx, end_idx):
        ticket = filtered_tickets_df.iloc[idx]
        with st.container():
            col1, col2 = st.columns([4, 1])
            with col1.expander(f"**Ticket {ticket.id}** - {ticket.applicantname} ({ticket.createdat.strftime('%Y-%m-%d')})", expanded=False):
                col1a, col1b = st.columns([1, 1])
                with col1a:
                    st.markdown(f"**Ticket ID:** {ticket.id}")
                    st.markdown(f"**Empresa:** {ticket.company_name}")
                    st.markdown(f"**Aplicante:** {ticket.applicantname}")
                    st.markdown(f"**Status:** {ticket.status}")
                    st.markdown(f"**Etapa:** {ticket.step}")
                    st.markdown(f"**Criado em:** {ticket.createdat.strftime('%Y-%m-%d %H:%M')}")
                    st.markdown(f"**Fechado em:** {ticket.closedat}")
                    st.markdown(f"**Total Mensagens:** {ticket.message_count}")
                    st.markdown(f"**Mensagens Escritório:** {ticket.office_message_count}")
                st.markdown(f"**Primeiro Remetente:** {ticket.first_sender_type}")
                st.markdown(f"**Tem Áudio:** {'Sim' if ticket.has_applicant_audio else 'Não'}")
                st.markdown(f"**Tem Resumo:** {'Sim' if ticket.has_summary_completed else 'Não'}")
            with col2:
                st.link_button("Ver Ticket", urls.ticket(ticket.id), use_container_width=True)
