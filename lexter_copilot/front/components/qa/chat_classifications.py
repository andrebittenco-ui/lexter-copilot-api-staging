import asyncio
from typing import List

import pandas as pd
import streamlit as st

from lexter_copilot.core.config import cfg
from lexter_copilot.front import urls
from lexter_copilot.logic.qa import chat_categorization
from lexter_copilot.schemas import qa as qa_schemas


def display_chats_cards(filtered_chats_df: pd.DataFrame) -> None:
    """Display classification cards in an expandable container with pagination."""
    # Number of chats to display per page
    CHATS_PER_PAGE = 10

    # Calculate total pages
    total_chats = len(filtered_chats_df)
    total_pages = (total_chats + CHATS_PER_PAGE - 1) // CHATS_PER_PAGE

    # Add page selector
    col1, col2 = st.columns([4, 1])
    col1.subheader("Chats")
    page = col2.number_input("Página", min_value=1, max_value=max(1, total_pages), value=1)

    # Calculate start and end indices for current page
    start_idx = (page - 1) * CHATS_PER_PAGE
    end_idx = min(start_idx + CHATS_PER_PAGE, total_chats)

    # Display pagination info
    col2.markdown(f"Mostrando chats {start_idx + 1}-{end_idx} de {total_chats}")

    # Display chats for current page
    for idx in range(start_idx, end_idx):
        chat = filtered_chats_df.iloc[idx]
        with st.container():
            col1, col2 = st.columns([4, 1])
            with col1.expander(f"**Chat {chat.chatid}** - {chat.applicantname} ({chat.first_message_time.strftime('%Y-%m-%d')})", expanded=False):
                col1a, col1b = st.columns([1, 1])
                with col1a:
                    st.markdown(f"**Chat ID:** {chat.chatid}")
                    st.markdown(f"**Empresa:** {chat.companyid}")
                    st.markdown(f"**Aplicante:** {chat.applicantname}")
                with col1b:
                    st.markdown(f"**Primeira Mensagem:** {chat.first_message_time.strftime('%Y-%m-%d %H:%M')}")
                    st.markdown(f"**Última Mensagem:** {chat.last_message_time.strftime('%Y-%m-%d %H:%M')}")
                    st.markdown(f"**Total Mensagens:** {chat.message_count}")
                    st.markdown(f"**Mensagens Escritório:** {chat.office_message_count}")
                st.markdown(f"**Primeiro Remetente:** {chat.first_sender_type}")
                st.markdown(f"**Tem Áudio:** {'Sim' if chat.has_applicant_audio else 'Não'}")
                st.markdown(f"**Tempo Médio Resposta:** {chat.response_time_mean:.1f}s")
                st.markdown(f"**Tempo Mediano Resposta:** {chat.response_time_median:.1f}s")
            with col2:
                st.link_button("Ver Chat", urls.chat(chat.chatid), use_container_width=True)


def display_classifications_table(
    col: st.delta_generator.DeltaGenerator,
    filtered_chats_df: pd.DataFrame,
    chat_classifications: List[qa_schemas.ChatClassificationDB],
) -> None:
    """Display table of chat classifications with download option."""
    # Create base chat data map from filtered chats, assuming chatid is unique
    chat_data = filtered_chats_df.set_index("chatid").to_dict("index")

    # Transform each chat entry
    for chat_id, data in chat_data.items():
        chat_data[chat_id] = {
            "Chat ID": chat_id,
            "Aplicante": data.get("applicantname", "Sem nome"),
            "Data Primeira Mensagem": data.get("first_message_time"),
            "Data Última Mensagem": data.get("last_message_time"),
            "Total Mensagens": data.get("message_count", 0),
            "Mensagens Escritório": data.get("office_message_count", 0),
            "Grupo Mensagens": data.get("message_count_group", "N/A"),
            "Grupo Msgs Escritório": data.get("office_message_count_group", "N/A"),
            "Tempo Médio Resposta": f"{data.get('response_time_mean', 0):.1f}s",
            "Tempo Mediano Resposta": f"{data.get('response_time_median', 0):.1f}s",
            "Tem Áudio": "Sim" if data.get("has_applicant_audio") else "Não",
            "Primeiro Remetente": data.get("first_sender_type", "N/A"),
            "Link": cfg.FRONT_URL.rstrip("/") + urls.chat(chat_id),
            "Tipo do Caso": "N/A",
            "Status": "N/A",
            "Fatores Bloqueantes": "N/A",
            "Resumo": "N/A",
        }

    # Enrich with classification data
    for chat_class in chat_classifications:
        if chat_class.chat_id in chat_data:
            # Convert subject_type_list to string if it's a list
            subject_type = chat_class.subject_type_list
            if isinstance(subject_type, list):
                subject_type = ", ".join(subject_type)

            chat_data[chat_class.chat_id].update(
                {
                    "Tipo do Caso": subject_type or "N/A",
                    "Status": chat_class.normalized_case_status or "N/A",
                    "Fatores Bloqueantes": chat_class.blocking_factors or "N/A",
                    "Resumo": chat_class.summary or "N/A",
                }
            )

    # Create dataframe from enriched data
    classifications = list(chat_data.values())
    if classifications:
        df = pd.DataFrame(classifications)
        st.dataframe(
            df,
            column_config={
                "Chat ID": st.column_config.Column(width="small"),
                "Aplicante": st.column_config.Column(width="small"),
                "Data Primeira Mensagem": st.column_config.DatetimeColumn(width="small", format="DD/MM/YY HH:mm"),
                "Data Última Mensagem": st.column_config.DatetimeColumn(width="small", format="DD/MM/YY HH:mm"),
                "Total Mensagens": st.column_config.NumberColumn(width="small"),
                "Mensagens Escritório": st.column_config.NumberColumn(width="small"),
                "Grupo Mensagens": st.column_config.Column(width="small"),
                "Grupo Msgs Escritório": st.column_config.Column(width="small"),
                "Tempo Médio Resposta": st.column_config.Column(width="small"),
                "Tempo Mediano Resposta": st.column_config.Column(width="small"),
                "Tem Áudio": st.column_config.Column(width="small"),
                "Primeiro Remetente": st.column_config.Column(width="small"),
                "Link": st.column_config.LinkColumn(width="small"),
                "Tipo do Caso": st.column_config.Column(width="medium"),
                "Status": st.column_config.Column(width="medium"),
                "Fatores Bloqueantes": st.column_config.Column(width="medium"),
                "Resumo": st.column_config.Column(width="large"),
            },
            use_container_width=True,
            hide_index=True,
        )
        st.success(f"✅ {len([c for c in classifications if c['Tipo do Caso'] != 'N/A'])} chats classificados de {len(classifications)} total")

        # Add download button
        timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        col.download_button(
            label="📥 Download Classificações (CSV)",
            data=df.to_csv(index=False),
            mime="text/csv",
            file_name=f"classificacoes_chat_{timestamp}.csv",
            key="download_classifications",
            use_container_width=True,
        )
    else:
        st.info("Nenhum chat encontrado com os filtros aplicados")


def handle_bulk_refresh(filtered_chats_df: pd.DataFrame, chat_classifications: List[qa_schemas.ChatClassificationDB]) -> None:
    """Handle bulk refresh of chat classifications."""
    # Get unclassified chats
    not_classified_chats = filtered_chats_df[~filtered_chats_df["chatid"].isin([c.chat_id for c in chat_classifications])]["chatid"].tolist()
    if not_classified_chats:
        st.info(f"ℹ️ {len(not_classified_chats)} chats não classificados")
    else:
        st.success("✅ Todos os chats já estão classificados")

    MAX_CHATS_TO_PROCESS = 100
    can_refresh = 0 < len(not_classified_chats) <= MAX_CHATS_TO_PROCESS

    # Handle large datasets
    if not can_refresh and len(not_classified_chats) > MAX_CHATS_TO_PROCESS:
        st.warning("⚠️ Dataset possui mais de 100 chats não classificados. Por favor, aplique mais filtros ou use a opção abaixo.")
        process_partial = st.checkbox("Processar apenas uma parte dos chats", value=False)
        if process_partial:
            num_chats = st.number_input(
                "Quantidade de chats para processar:", min_value=1, max_value=100, value=min(10, len(not_classified_chats)), step=1
            )
            can_refresh = True

    # Process refresh
    if st.button(
        "🔄 Gerar Classificações Automáticas",
        help="Gera/atualiza classificações para os chats não classificados (máximo de 100 chats)",
        disabled=not can_refresh,
    ):
        chats_to_analyze = (
            not_classified_chats[:num_chats] if "process_partial" in locals() and process_partial else not_classified_chats[:MAX_CHATS_TO_PROCESS]
        )

        with st.spinner(f"Gerando classificações para {len(chats_to_analyze)} chats..."):
            # Create and run tasks
            tasks = [chat_categorization.analyze_chat_by_id(chat_id) for chat_id in chats_to_analyze]
            progress_bar = st.progress(0)
            status_text = st.empty()

            # Process tasks
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            results = []
            try:
                for i, task in enumerate(tasks, 1):
                    result = loop.run_until_complete(task)
                    results.append(result)
                    progress_bar.progress(i / len(tasks))
                    status_text.text(f"Processando chat {i} de {len(tasks)}")
            finally:
                loop.close()

            # Show results
            successful = sum(1 for r in results if r is not None)
            if successful > 0:
                st.success(f"✅ {successful} classificações geradas com sucesso!")
            if successful < len(chats_to_analyze):
                st.warning(f"⚠️ {len(chats_to_analyze) - successful} classificações falharam")

            st.rerun()
