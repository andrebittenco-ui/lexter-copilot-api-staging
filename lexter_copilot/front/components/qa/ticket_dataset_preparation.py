import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Tuple

import pandas as pd
import streamlit as st

from lexter_copilot.front.components.qa.utils import prepare_message_content
from lexter_copilot.logic.qa import dataset_preparation as dp


def display_dataset_generation_ui(col: st.delta_generator.DeltaGenerator) -> Tuple[datetime, datetime, bool]:
    """Returns start/end datetimes and update flag for dataset filtering."""
    col.subheader("Gerar dataset")

    # Fixed start date of Jan 20, 2025
    start_date = datetime(2025, 1, 20).date()
    end_date = datetime.now().date()

    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())

    # Check if dataset needs update by reading last update info
    parquet_file = Path("/tmp") / "analise_ticket.parquet"
    last_update_file = Path(str(parquet_file).replace(".parquet", "_last_update.txt"))

    # Add force update button
    force_update = col.button("🔄 Forçar atualização do dataset")

    update_button = force_update
    if last_update_file.exists():
        with open(last_update_file, "r") as f:
            update_info = dict(line.split(": ") for line in f.read().strip().split("\n"))
            last_start = datetime.strptime(update_info["start_datetime"], "%Y-%m-%d %H:%M:%S")
            last_end = datetime.strptime(update_info["end_datetime"], "%Y-%m-%d %H:%M:%S")

            col.caption(
                f"Última atualização: {update_info['last_update']}\n"
                f"| Período: {update_info['start_datetime'][:10]} → {update_info['end_datetime'][:10]}"
            )

            # Check if current period matches last update period
            if last_start.date() == start_datetime.date() and last_end.date() == end_datetime.date() and not force_update:
                col.success("✅ Dataset já está atualizado para o período selecionado!")
            else:
                col.info("ℹ️ Dataset será atualizado para o novo período")
                update_button = True
    else:
        col.info("ℹ️ Dataset será gerado pela primeira vez")
        update_button = True

    return start_datetime, end_datetime, update_button


def load_msgs_tickets_dataset(
    start_datetime: datetime,
    end_datetime: datetime,
    update_button: bool,
    suffix: str = "analise_ticket",
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load or update the dataset based on parameters."""
    parquet_file = Path("/tmp") / f"{suffix}.parquet"

    last_update_file = Path(str(parquet_file).replace(".parquet", "_last_update.txt"))

    if update_button or not parquet_file.exists():
        with st.spinner("Carregando dados dos tickets e mensagens..."):
            st.info("Buscando tickets...")
            tickets_df = dp.get_tickets_df(start_datetime, end_datetime)
            if len(tickets_df) == 0:
                st.error("Nenhum ticket encontrado para o período selecionado.")
                st.stop()
            st.info(f"Encontrados {len(tickets_df)} tickets")

            st.info("Buscando mensagens...")
            msgs_df = dp.get_messages(start_datetime, end_datetime)
            if len(msgs_df) == 0:
                st.error("Nenhuma mensagem encontrada para o período selecionado.")
                st.stop()
            st.info(f"Encontradas {len(msgs_df)} mensagens")

            st.info("Preparando dados...")
            msgs_df = dp.prepare_messages_data(msgs_df)
            msgs_df = dp.append_ticket_id_to_messages(msgs_df, tickets_df)
            tickets_df = dp.prepare_tickets_df(msgs_df, tickets_df)

            st.info("Salvando dataset...")
            # Save both dataframes and update timestamp with period info
            msgs_df.to_parquet(parquet_file)
            tickets_df.to_parquet(str(parquet_file).replace(".parquet", "_tickets.parquet"))
            with open(last_update_file, "w") as f:
                update_info = {
                    "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "start_datetime": start_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                    "end_datetime": end_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                }
                f.write("\n".join([f"{k}: {v}" for k, v in update_info.items()]))
            st.success("✅ Dataset atualizado com sucesso!")
            st.rerun()

    with st.spinner("📊 Carregando análise do dataset..."):
        msgs_df = pd.read_parquet(parquet_file)
        tickets_df = pd.read_parquet(str(parquet_file).replace(".parquet", "_tickets.parquet"))

    return msgs_df, tickets_df


def display_dataset_info(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame):
    """Display dataset information and download button."""
    if len(msgs_df) == 0:
        st.error("Nenhuma mensagem encontrada para o período selecionado.")
        st.stop()

    st.info(
        f"Totais: {len(msgs_df['companyid'].unique())} escritórios | {len(msgs_df['ticket_id'].unique())} tickets | {len(msgs_df)} mensagens\n\n"
        f"Período: {msgs_df['timestamp'].min().strftime('%d/%m/%Y %H:%M')} → {msgs_df['timestamp'].max().strftime('%d/%m/%Y %H:%M')}"
    )

    col1, col2 = st.columns(2)
    col2a, col2b = col2.columns(2)
    col2a.download_button(
        label="📥 Download Mensagens (CSV)",
        data=msgs_df.to_csv(index=False),
        file_name=f"mensagens_{msgs_df['timestamp'].min().strftime('%Y%m%d')}_{msgs_df['timestamp'].max().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        help="Baixar todas as mensagens do período selecionado em formato CSV",
        use_container_width=True,
    )

    col2b.download_button(
        label="📥 Download Tickets (CSV)",
        data=tickets_df.to_csv(index=False),
        file_name=f"tickets_{msgs_df['timestamp'].min().strftime('%Y%m%d')}_{msgs_df['timestamp'].max().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        help="Baixar métricas agregadas por ticket do período selecionado em formato CSV",
        use_container_width=True,
    )


def display_ticket_filter_ui(msgs_df: pd.DataFrame, tickets_df: pd.DataFrame) -> pd.DataFrame:
    """Get the selected ticket ID from available tickets."""
    st.subheader("Filtrar Dataset")

    # Add filters for message groups
    col1, col2 = st.columns(2)
    with col1:
        # Set up date range filter
        min_date = tickets_df["first_message_time"].dt.date.min()
        max_date = tickets_df["first_message_time"].dt.date.max()

        # Default to last week's data (yesterday and 7 days before)
        default_end_date = datetime.now().date() - timedelta(days=1)
        default_start_date = datetime.now().date() - timedelta(days=8)

        # Ensure dates are valid within dataset boundaries
        default_end_date = min(default_end_date, max_date)
        default_start_date = max(default_start_date, min_date)
        default_start_date = min(default_start_date, default_end_date)

        # Display date picker
        date_range = st.date_input(
            "Filtrar por período:",
            value=(default_start_date, default_end_date),
            min_value=min_date,
            max_value=max_date,
        )
        start_date, end_date = date_range if len(date_range) == 2 else (default_start_date, default_end_date)
        filtered_dates = tickets_df[
            (tickets_df["first_message_time"].dt.date >= start_date) & (tickets_df["first_message_time"].dt.date <= end_date)
        ]["first_message_time"].dt.date.unique()
        selected_date_groups = sorted(filtered_dates)

        companies = sorted(tickets_df["company_name"].unique())
        selected_companies = st.multiselect("Filtrar por escritório:", options=companies, default=[])
        if not selected_companies:
            selected_companies = companies

        msg_groups = sorted(tickets_df["message_count_group"].unique())
        selected_total_msg_groups = st.multiselect(
            "Filtrar por grupo de mensagens totais:",
            options=msg_groups,
            default=[],
            format_func=lambda x: x.replace("msgs", "mensagens").replace("msg", "mensagem"),
        )
        if not selected_total_msg_groups:
            selected_total_msg_groups = msg_groups

        office_msg_groups = sorted(tickets_df["office_message_count_group"].unique())
        selected_office_msg_groups = st.multiselect(
            "Filtrar por grupo de mensagens do escritório:",
            options=office_msg_groups,
            default=[],
            format_func=lambda x: x.replace("msgs", "mensagens").replace("msg", "mensagem"),
        )
        if not selected_office_msg_groups:
            selected_office_msg_groups = office_msg_groups

        status_options = sorted(tickets_df["status"].unique())
        selected_status = st.multiselect("Filtrar por status do ticket:", options=status_options, default=[])
        if not selected_status:
            selected_status = status_options

        # Filter out NA values and convert to list before sorting
        unique_steps = [step for step in tickets_df["step"].unique() if pd.notna(step)]
        unique_steps = sorted(unique_steps)
        selected_steps = st.multiselect("Filtrar por etapa do ticket:", options=unique_steps, default=[])
        if not selected_steps:
            selected_steps = unique_steps

    with col2:
        office_interaction = st.radio("Filtrar por interação do escritório:", options=["Todos", "Com interação", "Sem interação"], horizontal=True)

        first_sender = st.radio(
            "Filtrar por primeiro remetente:", options=["Todos", "👨‍👩‍👧‍👦 applicant", "👨‍⚖️ office", "🤖 assistant"], horizontal=True, index=1
        )

        has_audio = st.radio("Filtrar por áudio do solicitante:", options=["Todos", "Apenas com áudio", "Apenas sem áudio"], horizontal=True)

        has_office_audio = st.radio("Filtrar por áudio do escritório:", options=["Todos", "Apenas com áudio", "Apenas sem áudio"], horizontal=True)

        has_applicant_image = st.radio(
            "Filtrar por imagem do solicitante:", options=["Todos", "Apenas com imagem", "Apenas sem imagem"], horizontal=True
        )

        has_office_image = st.radio("Filtrar por imagem do escritório:", options=["Todos", "Apenas com imagem", "Apenas sem imagem"], horizontal=True)

        summary_status = st.radio("Filtrar por status do sumário:", options=["Todos", "Com sumário", "Sem sumário"], horizontal=True)

    # Add regex pattern filters
    regex_patterns = []
    regex_cols = []

    col1, col2 = st.columns([8, 2])
    with col1:
        pattern = st.text_input("Filtrar por conteúdo (Regex):", key="regex_0")
        if pattern:
            regex_patterns.append(pattern)
            regex_cols.append("content")
    with col2:
        if st.button("➕ Adicionar outro padrão"):
            st.session_state.num_regex_patterns = st.session_state.get("num_regex_patterns", 1) + 1

    # Add additional regex pattern inputs if requested
    for i in range(1, st.session_state.get("num_regex_patterns", 1)):
        col1, col2 = st.columns([8, 2])
        with col1:
            pattern = st.text_input("Padrão regex:", key=f"regex_{i}")
            if pattern:
                regex_patterns.append(pattern)
                regex_cols.append("content")
        with col2:
            st.text("")
            if st.button("❌", key=f"remove_{i}"):
                st.session_state.num_regex_patterns -= 1
                st.rerun()

    # Apply filters
    filter_params = {
        "office_msg_groups": selected_office_msg_groups,
        "total_msg_groups": selected_total_msg_groups,
        "date_groups": selected_date_groups,
        "has_audio": has_audio,
        "has_office_audio": has_office_audio,
        "has_applicant_image": has_applicant_image,
        "has_office_image": has_office_image,
        "summary_status": summary_status,
        "office_interaction": office_interaction,
        "first_sender": first_sender,
        "companies": selected_companies,
        "status": selected_status,
        "steps": selected_steps,
    }

    filtered_tickets_df = _apply_filters(tickets_df, filter_params)

    # Apply regex filters to messages if any patterns exist
    if regex_patterns:
        try:
            filtered_msgs_df = msgs_df[msgs_df["ticket_id"].isin(filtered_tickets_df["ticket_id"].unique())].copy()

            for pattern in regex_patterns:
                filtered_msgs_df["normalized_content"] = filtered_msgs_df.apply(lambda x: " ".join(prepare_message_content(x).split()), axis=1)
                pattern_matches = filtered_msgs_df["normalized_content"].str.contains(pattern, regex=True, na=False, case=False)
                filtered_msgs_df = filtered_msgs_df[pattern_matches]

            filtered_tickets_df = filtered_tickets_df[filtered_tickets_df["ticket_id"].isin(filtered_msgs_df["ticket_id"].unique())]

        except re.error:
            st.error("Erro no padrão regex. Por favor, verifique a sintaxe.")

    return filtered_tickets_df.reset_index(drop=True)


def _apply_filters(tickets_df: pd.DataFrame, filter_params: dict) -> pd.DataFrame:
    """Apply the selected filters to the tickets dataframe."""
    filtered_df = tickets_df[
        (tickets_df["office_message_count_group"].isin(filter_params["office_msg_groups"]))
        & (tickets_df["message_count_group"].isin(filter_params["total_msg_groups"]))
        & (tickets_df["first_message_time"].dt.date.isin(filter_params["date_groups"]))
        & (tickets_df["company_name"].isin(filter_params["companies"]))
        & (tickets_df["status"].isin(filter_params["status"]))
        & (tickets_df["step"].isin(filter_params["steps"]))
    ]

    # Apply audio filter
    if filter_params["has_audio"] == "Apenas com áudio":
        filtered_df = filtered_df[filtered_df["has_applicant_audio"]]
    elif filter_params["has_audio"] == "Apenas sem áudio":
        filtered_df = filtered_df[~filtered_df["has_applicant_audio"]]

    # Apply office audio filter
    if filter_params["has_office_audio"] == "Apenas com áudio":
        filtered_df = filtered_df[filtered_df["has_office_audio"]]
    elif filter_params["has_office_audio"] == "Apenas sem áudio":
        filtered_df = filtered_df[~filtered_df["has_office_audio"]]

    # Apply applicant image filter
    if filter_params["has_applicant_image"] == "Apenas com imagem":
        filtered_df = filtered_df[filtered_df["has_applicant_image"]]
    elif filter_params["has_applicant_image"] == "Apenas sem imagem":
        filtered_df = filtered_df[~filtered_df["has_applicant_image"]]

    # Apply office image filter
    if filter_params["has_office_image"] == "Apenas com imagem":
        filtered_df = filtered_df[filtered_df["has_office_image"]]
    elif filter_params["has_office_image"] == "Apenas sem imagem":
        filtered_df = filtered_df[~filtered_df["has_office_image"]]

    # Apply summary status filter
    if filter_params["summary_status"] == "Com sumário":
        filtered_df = filtered_df[filtered_df["has_summary_completed"]]
    elif filter_params["summary_status"] == "Sem sumário":
        filtered_df = filtered_df[~filtered_df["has_summary_completed"]]

    # Apply office interaction filter
    if filter_params["office_interaction"] == "Com interação":
        filtered_df = filtered_df[filtered_df["office_message_count"] > 0]
    elif filter_params["office_interaction"] == "Sem interação":
        filtered_df = filtered_df[filtered_df["office_message_count"] == 0]

    # Apply first sender filter
    if filter_params["first_sender"] != "Todos":
        filtered_df = filtered_df[filtered_df["first_sender_type"] == filter_params["first_sender"]]

    return filtered_df


if __name__ == "__main__":
    # Get filter parameters from UI
    start_datetime, end_datetime, update_button = display_dataset_generation_ui(st)

    # Load or update dataset
    msgs_df, tickets_df = load_msgs_tickets_dataset(start_datetime, end_datetime, update_button, suffix="analise_ticket")
    if msgs_df is None:
        st.error("Nenhuma mensagem encontrada para o período selecionado.")
        st.stop()
