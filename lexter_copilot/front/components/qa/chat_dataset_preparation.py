import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Tuple

import pandas as pd
import streamlit as st

from lexter_copilot.front.components.qa import msgs as wp_msgs
from lexter_copilot.front.components.qa.utils import prepare_message_content
from lexter_copilot.logic.qa import dataset_preparation as dp


def manager_dataset_workflow(user: dict, suffix: str = "analise_chat") -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Display and handle dataset filtering UI elements."""
    # Get filter parameters from UI
    start_datetime, end_datetime, update_button = display_dataset_filter_ui()

    # Load or update dataset
    msgs_df, chats_df = load_msgs_chats_dataset(user, start_datetime, end_datetime, update_button, suffix=suffix)
    if msgs_df is None:
        st.error("Nenhuma mensagem encontrada para o período selecionado.")
        st.stop()

    display_dataset_info(msgs_df, chats_df)
    return msgs_df, chats_df


def display_dataset_filter_ui() -> Tuple[datetime, datetime, bool]:
    """Returns start/end datetimes and update flag for dataset filtering."""
    st.subheader("Filtros para gerar o dataset")

    # Date range inputs for yesterday only (midnight to midnight)
    default_end_date = datetime.now().date() - timedelta(days=2)  # Yesterday
    default_start_date = default_end_date  # Same as end date to get just yesterday

    dates = st.date_input(
        "Filtrar por período:", value=(default_start_date, default_end_date), min_value=datetime(2024, 10, 1).date(), max_value=datetime.now().date()
    )
    if len(dates) == 0:
        st.error("Por favor, selecione uma data")
        st.stop()
    elif len(dates) > 1:
        start_date, end_date = dates
    else:
        start_date = end_date = dates[0]

    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())

    # Refresh button to update local dataset
    col1, col2 = st.columns([1, 6])
    update_button = col1.button("🔄 Atualizar Dataset", help=wp_msgs.UPDATE_BUTTON_HELP_MSG, use_container_width=True)
    with col2:
        st.caption(wp_msgs.UPDATE_BUTTON_HELP_MSG)

    return start_datetime, end_datetime, update_button


def load_msgs_chats_dataset(
    user: dict,
    start_datetime: datetime,
    end_datetime: datetime,
    update_button: bool,
    suffix: str = "analise_chat",
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load or update the dataset based on parameters."""
    parquet_file = Path("/tmp") / f"{user.get('email')}_{suffix}.parquet"

    last_update_file = Path(str(parquet_file).replace(".parquet", "_last_update.txt"))

    if update_button or not parquet_file.exists():
        with st.spinner("Carregando mensagens..."):
            msgs_df = dp.get_messages(start_datetime, end_datetime)
            if len(msgs_df) == 0:
                st.error("Nenhuma mensagem encontrada para o período selecionado.")
                return None, None
            msgs_df = dp.prepare_messages_data(msgs_df)
            chats_df = dp.prepare_chats_df(msgs_df)
            # Save both dataframes and update timestamp with period info
            msgs_df.to_parquet(parquet_file)
            chats_df.to_parquet(str(parquet_file).replace(".parquet", "_chats.parquet"))
            with open(last_update_file, "w") as f:
                update_info = {
                    "last_update": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "start_datetime": start_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                    "end_datetime": end_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                }
                f.write("\n".join([f"{k}: {v}" for k, v in update_info.items()]))

    with st.spinner("Carregando análise..."):
        msgs_df = pd.read_parquet(parquet_file)
        chats_df = pd.read_parquet(str(parquet_file).replace(".parquet", "_chats.parquet"))

        # Display last update time and period if available
        if last_update_file.exists():
            with open(last_update_file, "r") as f:
                update_info = dict(line.split(": ") for line in f.read().strip().split("\n"))
            st.caption(
                f"Última atualização: {update_info['last_update']}\n" f"Período: {update_info['start_datetime']} → {update_info['end_datetime']}"
            )

    return msgs_df, chats_df


def display_dataset_info(msgs_df: pd.DataFrame, chats_df: pd.DataFrame):
    """Display dataset information and download button."""
    col1, col2 = st.columns(2)
    col1.info(
        f"Totais: {len(msgs_df['companyid'].unique())} escritórios | {len(msgs_df['chatid'].unique())} chats | {len(msgs_df)} mensagens\n\n"
        f"Período: {msgs_df['timestamp'].min().strftime('%d/%m/%Y %H:%M')} → {msgs_df['timestamp'].max().strftime('%d/%m/%Y %H:%M')}"
    )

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
        label="📥 Download Chats (CSV)",
        data=chats_df.to_csv(index=False),
        file_name=f"chats_{msgs_df['timestamp'].min().strftime('%Y%m%d')}_{msgs_df['timestamp'].max().strftime('%Y%m%d')}.csv",
        mime="text/csv",
        help="Baixar métricas agregadas por chat do período selecionado em formato CSV",
        use_container_width=True,
    )


def display_chat_filter_ui(msgs_df: pd.DataFrame, chats_df: pd.DataFrame) -> pd.DataFrame:
    """Get the selected chat ID from available chats."""
    st.subheader("Fitlrar Dataset")

    # Add filters for message groups
    col1, col2 = st.columns(2)
    with col1:
        # Add date filter
        min_date = chats_df["first_message_time"].dt.date.min()
        max_date = chats_df["first_message_time"].dt.date.max()
        date_range = st.date_input("Filtrar por período:", value=(min_date, max_date), min_value=min_date, max_value=max_date)
        start_date, end_date = date_range if len(date_range) == 2 else (min_date, max_date)
        filtered_dates = chats_df[(chats_df["first_message_time"].dt.date >= start_date) & (chats_df["first_message_time"].dt.date <= end_date)][
            "first_message_time"
        ].dt.date.unique()
        selected_date_groups = sorted(filtered_dates)

        selected_total_msg_groups = st.multiselect(
            "Filtrar por grupo de mensagens totais:",
            options=sorted(chats_df["message_count_group"].unique()),
            default=sorted(chats_df["message_count_group"].unique()),
            format_func=lambda x: x.replace("msgs", "mensagens").replace("msg", "mensagem"),
        )

        has_audio = st.radio("Filtrar por áudio do solicitante:", options=["Todos", "Apenas com áudio", "Apenas sem áudio"], horizontal=True)

        summary_status = st.radio("Filtrar por status do sumário:", options=["Todos", "Com sumário", "Sem sumário"], horizontal=True)

    with col2:
        selected_office_msg_groups = st.multiselect(
            "Filtrar por grupo de mensagens do escritório:",
            options=sorted(chats_df["office_message_count_group"].unique()),
            default=sorted(chats_df["office_message_count_group"].unique()),
            format_func=lambda x: x.replace("msgs", "mensagens").replace("msg", "mensagem"),
        )

        office_interaction = st.radio("Filtrar por interação do escritório:", options=["Todos", "Com interação", "Sem interação"], horizontal=True)

        first_sender = st.radio(
            "Filtrar por primeiro remetente:", options=["Todos", "👨‍👩‍👧‍👦 applicant", "👨‍⚖️ office", "🤖 assistant"], horizontal=True, index=1
        )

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
        "summary_status": summary_status,
        "office_interaction": office_interaction,
        "first_sender": first_sender,
    }

    filtered_chats_df = _apply_filters(chats_df, filter_params)

    # Apply regex filters to messages if any patterns exist
    if regex_patterns:
        try:
            filtered_msgs_df = msgs_df[msgs_df["chatid"].isin(filtered_chats_df["chatid"].unique())].copy()

            for pattern in regex_patterns:
                filtered_msgs_df["normalized_content"] = filtered_msgs_df.apply(lambda x: " ".join(prepare_message_content(x).split()), axis=1)
                pattern_matches = filtered_msgs_df["normalized_content"].str.contains(pattern, regex=True, na=False, case=False)
                filtered_msgs_df = filtered_msgs_df[pattern_matches]

            filtered_chats_df = filtered_chats_df[filtered_chats_df["chatid"].isin(filtered_msgs_df["chatid"].unique())]

        except re.error:
            st.error("Erro no padrão regex. Por favor, verifique a sintaxe.")

    st.info(f"{len(filtered_chats_df)} chats filtrados")

    return filtered_chats_df.reset_index(drop=True)


def _apply_filters(chats_df: pd.DataFrame, filter_params: dict) -> pd.DataFrame:
    """Apply the selected filters to the chats dataframe."""
    filtered_df = chats_df[
        (chats_df["office_message_count_group"].isin(filter_params["office_msg_groups"]))
        & (chats_df["message_count_group"].isin(filter_params["total_msg_groups"]))
        & (chats_df["first_message_time"].dt.date.isin(filter_params["date_groups"]))
    ]

    # Apply audio filter
    if filter_params["has_audio"] == "Apenas com áudio":
        filtered_df = filtered_df[filtered_df["has_applicant_audio"]]
    elif filter_params["has_audio"] == "Apenas sem áudio":
        filtered_df = filtered_df[~filtered_df["has_applicant_audio"]]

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


def display_ticket_filter_ui(tickets_df: pd.DataFrame) -> pd.DataFrame:
    """Display and handle ticket filtering UI elements."""
    st.subheader("Filtrar Tickets")

    col1, col2 = st.columns(2)
    with col1:
        # Filter by date
        min_date = tickets_df["createdat"].dt.date.min()
        max_date = tickets_df["createdat"].dt.date.max()
        date_range = st.date_input("Filtrar por período:", value=(min_date, max_date), min_value=min_date, max_value=max_date)
        start_date, end_date = date_range if len(date_range) == 2 else (min_date, max_date)

        # Filter by status
        status_options = sorted(tickets_df["status"].unique())
        selected_status = st.multiselect("Filtrar por status:", options=status_options, default=status_options)

    with col2:
        # Filter by audio presence
        has_audio = st.radio("Filtrar por áudio:", options=["Todos", "Com áudio", "Sem áudio"], horizontal=True)

    # Apply filters
    filtered_df = tickets_df[
        (tickets_df["createdat"].dt.date >= start_date) & (tickets_df["createdat"].dt.date <= end_date) & (tickets_df["status"].isin(selected_status))
    ]

    # Apply audio filter if needed
    if has_audio == "Com áudio":
        filtered_df = filtered_df[filtered_df["has_audio"]]
    elif has_audio == "Sem áudio":
        filtered_df = filtered_df[~filtered_df["has_audio"]]

    st.info(f"{len(filtered_df)} tickets filtrados")

    return filtered_df.reset_index(drop=True)
