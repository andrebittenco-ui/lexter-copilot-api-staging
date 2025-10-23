import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import awswrangler as wr
import boto3
import botocore
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.front import auth, page_config, sidebar, utils

# Set matplotlib style
plt.style.use("classic")

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
ss = st.session_state
qp = st.query_params
table = get_table()
s3_client = boto3.client("s3")

# Company IDs to exclude from analysis
COMPANY_BLACKLIST = ["5f725fec7495366012210cad"]

# Define color palettes
SINGLE_COLOR = "#E67E22"  # Orange

# Orange gradient color palette
MULTI_COLORS = [
    "#FAD7A0",  # Pale orange
    "#F5CBA7",  # Very light orange
    "#F0B27A",  # Lighter orange
    "#EB984E",  # Light orange
    "#E67E22",  # Base orange
    "#D35400",  # Dark orange
    "#BA4A00",  # Darker orange
    "#A04000",  # Very dark orange
    "#873600",  # Deep orange
    "#E67E22",  # Base orange again
]


def get_s3_key(start_date: datetime, end_date: datetime) -> str:
    """Generate a unique S3 key based on input parameters"""
    params = {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()}
    params_str = json.dumps(params, sort_keys=True)
    hash_obj = hashlib.md5(params_str.encode())
    return f"front/whatsapp_analysis/{hash_obj.hexdigest()}.parquet"


def get_events(start_date: datetime, end_date: datetime) -> pd.DataFrame:
    """Retrieve copilot events for a user."""
    logger.info("Pegando os eventos do usuário")

    query_copilot = f"""
        SELECT id, timestamp, session_id, metadata, name, user_id, tags, timestamp_partition
        FROM "silver_langfuse"."langfuse_traces"
        WHERE "session_id" IS NOT NULL
        AND "session_id" != ''
        AND "metadata" IS NOT NULL
        AND "name" LIKE '%whatsapp%'
        AND "timestamp" >= TIMESTAMP '{start_date.strftime('%Y-%m-%d %H:%M:%S')}'
        AND "timestamp" <= TIMESTAMP '{end_date.strftime('%Y-%m-%d %H:%M:%S')}'
    """
    print(query_copilot)
    df_copilot = wr.athena.read_sql_query(sql=query_copilot, database="silver_langfuse", ctas_approach=False)
    return df_copilot


def save_to_s3(df: pd.DataFrame, s3_key: str) -> bool:
    """Save dataframe to S3"""
    try:
        df.to_parquet(f"/tmp/{s3_key.split('/')[-1]}")
        with open(f"/tmp/{s3_key.split('/')[-1]}", "rb") as f:
            s3_client.upload_fileobj(f, cfg.BUCKET_ML_WORKER, s3_key)
        return True
    except Exception as e:
        logger.error(f"Failed to save to S3: {e}")
        return False


def load_from_s3(s3_key: str) -> pd.DataFrame:
    """Load dataframe from S3"""
    try:
        logger.info(f"Downloading file from S3: {s3_key}")
        s3_client.download_file(cfg.BUCKET_ML_WORKER, s3_key, f"/tmp/{s3_key.split('/')[-1]}")

        logger.info("Reading parquet file")
        df = pd.read_parquet(f"/tmp/{s3_key.split('/')[-1]}")
        logger.info(f"Loaded dataframe with {len(df)} rows")

        return df
    except Exception as e:
        logger.error(f"Failed to load from S3: {e}", exc_info=True)
        return None


def setup_date_inputs() -> tuple[datetime, datetime]:
    """Setup and handle date input widgets."""
    default_end_date = datetime.now()
    default_start_date = default_end_date - timedelta(days=7)

    st.subheader("Geração de Dataset")
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Data inicial", value=default_start_date.date(), max_value=default_end_date.date())
    with col2:
        end_date = st.date_input("Data final", value=default_end_date.date(), min_value=start_date, max_value=default_end_date.date())

    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())

    logger.info(f"Analyzing period from {start_date} to {end_date}")
    st.write(f"Período: {start_date} até {end_date}")

    return start_datetime, end_datetime


def check_dataset_exists(s3_key: str) -> bool:
    """Check if dataset exists in S3 and display appropriate message."""
    col2, col1 = st.columns([1, 8])
    try:
        s3_client.head_object(Bucket=cfg.BUCKET_ML_WORKER, Key=s3_key)
        col1.info("💡 Os dados já existem para este período. Use 'Atualizar Dataset' apenas se precisar recalcular.")
        return True
    except botocore.exceptions.ClientError:
        col1.warning("📊 Clique em 'Atualizar Dataset' para gerar a análise deste período.")
        return False


def update_dataset(start_datetime: datetime, end_datetime: datetime, s3_key: str) -> bool:
    """Handle dataset update process."""
    update_button = st.columns([1, 8])[0].button("Atualizar Dataset")
    if not update_button:
        return False

    with st.spinner("Atualizando dados para análise..."):
        df = get_events(start_datetime, end_datetime)
        if df is not None:
            if save_to_s3(df, s3_key):
                st.success("Dataset atualizado com sucesso!")
                return True
            else:
                st.error("Erro ao salvar dataset")
        else:
            st.warning("Nenhum dado encontrado para o período selecionado")

    logger.info("Dataset update process completed")
    st.rerun()
    return False


def extract_company_id(metadata):
    """Extract company_id from metadata JSON."""
    try:
        if isinstance(metadata, str):
            data = json.loads(metadata)
            if isinstance(data, dict):
                return data.get("company_id")
            elif isinstance(data, str):
                data = json.loads(data)
                if isinstance(data, dict):
                    return data.get("company_id")
        return None
    except json.JSONDecodeError:
        return None


def display_basic_stats(df: pd.DataFrame):
    """Display basic statistics and dataframes."""
    st.title("Análise de Eventos WhatsApp")

    st.subheader("Dados Completos")
    st.dataframe(df)

    st.subheader("Estatísticas por Empresa")
    company_stats = df.groupby("company_id").agg({"id": "count", "session_id": "nunique"}).reset_index()
    company_stats.columns = ["Company ID", "Total Traces", "Total Sessions"]
    st.dataframe(company_stats)


def plot_daily_messages(df: pd.DataFrame):
    """Plot daily message distribution."""
    traces_per_day = df.groupby("date").size().reset_index(name="count")

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.bar(range(len(traces_per_day)), traces_per_day["count"], color=SINGLE_COLOR, alpha=0.8)

    plt.title("Número de Mensagens do LLM por Dia", pad=20, fontsize=14)
    plt.xlabel("Data", fontsize=12)
    plt.ylabel("Número de Mensagens", fontsize=12)
    plt.xticks(range(len(traces_per_day)), traces_per_day["date"], rotation=45, ha="right")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    st.subheader("Distribuição de Mensagens do LLM por Dia")
    st.pyplot(fig)

    st.subheader("Estatísticas")
    st.write(f"Total de traces: {traces_per_day['count'].sum()}")
    st.write(f"Média de traces por dia: {traces_per_day['count'].mean():.2f}")
    st.write(f"Máximo de traces em um dia: {traces_per_day['count'].max()}")
    st.write(f"Mínimo de traces em um dia: {traces_per_day['count'].min()}")


def plot_daily_sessions(df: pd.DataFrame):
    """Plot daily session distribution."""
    sessions_per_day = df.groupby("date")["session_id"].nunique().reset_index()
    sessions_per_day.columns = ["date", "unique_sessions"]

    fig_sessions, ax_sessions = plt.subplots(figsize=(12, 6))
    ax_sessions.plot(range(len(sessions_per_day)), sessions_per_day["unique_sessions"], marker="o", color=SINGLE_COLOR, linewidth=2, markersize=8)

    y_min = sessions_per_day["unique_sessions"].min()
    y_max = sessions_per_day["unique_sessions"].max()
    y_padding = (y_max - y_min) * 0.1
    ax_sessions.set_ylim(y_min - y_padding, y_max + y_padding)

    x_padding = len(sessions_per_day) * 0.05
    ax_sessions.set_xlim(-x_padding, len(sessions_per_day) - 1 + x_padding)

    plt.title("Número de Sessões Únicas por Dia", pad=20, fontsize=14)
    plt.xlabel("Data", fontsize=12)
    plt.ylabel("Número de Sessões", fontsize=12)
    plt.xticks(range(len(sessions_per_day)), sessions_per_day["date"], rotation=45, ha="right")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    st.subheader("Sessões Únicas por Dia")
    st.pyplot(fig_sessions)

    st.write(f"Média de sessões por dia: {sessions_per_day['unique_sessions'].mean():.2f}")
    st.write(f"Máximo de sessões em um dia: {sessions_per_day['unique_sessions'].max()}")
    st.write(f"Mínimo de sessões em um dia: {sessions_per_day['unique_sessions'].min()}")


def plot_company_sessions(df: pd.DataFrame):
    """Plot sessions per company."""
    sessions_per_company = df.groupby("company_id")["session_id"].nunique().reset_index()
    sessions_per_company.columns = ["company_id", "unique_sessions"]
    sessions_per_company = sessions_per_company.sort_values("unique_sessions", ascending=True)

    fig_company, ax_company = plt.subplots(figsize=(12, 6))
    bars = ax_company.barh(range(len(sessions_per_company)), sessions_per_company["unique_sessions"], color=SINGLE_COLOR, alpha=0.8)

    x_max = sessions_per_company["unique_sessions"].max()
    x_padding = x_max * 0.1
    ax_company.set_xlim(0, x_max + x_padding)

    for i, bar in enumerate(bars):
        width = bar.get_width()
        ax_company.text(width, bar.get_y() + bar.get_height() / 2, f"{int(width)}", ha="left", va="center", fontsize=10)
        ax_company.text(0, bar.get_y() + bar.get_height() / 2, f'{sessions_per_company.iloc[i]["company_id"]}', ha="right", va="center", fontsize=8)

    plt.title("Número de Sessões Únicas por Company ID", pad=20, fontsize=14)
    plt.xlabel("Número de Sessões", fontsize=12)
    plt.yticks([])
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    st.subheader("Sessões Únicas por Empresa")
    st.pyplot(fig_company)

    st.write(f"Média de sessões por empresa: {sessions_per_company['unique_sessions'].mean():.2f}")
    st.write(f"Máximo de sessões em uma empresa: {sessions_per_company['unique_sessions'].max()}")
    st.write(f"Mínimo de sessões em uma empresa: {sessions_per_company['unique_sessions'].min()}")


def analyze_session_duration(df: pd.DataFrame):
    """Analyze and display session duration statistics."""
    session_times = df.groupby("session_id").agg({"timestamp": ["min", "max"]}).reset_index()
    session_times.columns = ["session_id", "start_time", "end_time"]
    session_times["duration_minutes"] = (session_times["end_time"] - session_times["start_time"]).dt.total_seconds() / 60

    st.subheader("Distribuição da Duração das Sessões")
    duration_percentiles = session_times["duration_minutes"].describe(percentiles=[0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.75, 0.90, 0.95, 0.99])

    st.write("Estatísticas da Distribuição:")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.write(f"Média: {duration_percentiles['mean']:.1f}")
        st.write(f"Desvio Padrão: {duration_percentiles['std']:.1f}")
        st.write(f"25º percentil: {duration_percentiles['25%']:.1f}")
        st.write(f"30º percentil: {duration_percentiles['30%']:.1f}")
        st.write(f"35º percentil: {duration_percentiles['35%']:.1f}")
    with col2:
        st.write(f"40º percentil: {duration_percentiles['40%']:.1f}")
        st.write(f"45º percentil: {duration_percentiles['45%']:.1f}")
        st.write(f"50º percentil: {duration_percentiles['50%']:.1f}")
        st.write(f"75º percentil: {duration_percentiles['75%']:.1f}")
        st.write(f"90º percentil: {duration_percentiles['90%']:.1f}")
    with col3:
        st.write(f"95º percentil: {duration_percentiles['95%']:.1f}")
        st.write(f"99º percentil: {duration_percentiles['99%']:.1f}")
        st.write(f"Máximo: {duration_percentiles['max']:.1f}")

    return session_times, duration_percentiles


def plot_session_duration(session_times: pd.DataFrame, duration_percentiles: pd.Series):
    """Plot session duration distribution."""
    fig_duration = plt.figure(figsize=(12, 6))
    main_max = duration_percentiles["75%"] * 2
    bins = np.linspace(0, main_max, 30)
    plt.hist(session_times["duration_minutes"].clip(upper=main_max), bins=bins, color=SINGLE_COLOR, alpha=0.8, edgecolor="black")
    plt.title("Distribuição da Duração das Sessões (até 2x IQR)", pad=20, fontsize=14)
    plt.xlabel("Duração (minutos)", fontsize=12)
    plt.ylabel("Número de Sessões", fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    st.pyplot(fig_duration)


def analyze_long_sessions(session_times: pd.DataFrame, df: pd.DataFrame, duration_percentiles: pd.Series):
    """Analyze and display long session statistics."""
    st.subheader("Análise de Sessões Mais Longas")
    long_sessions = session_times[session_times["duration_minutes"] > duration_percentiles["75%"] * 1.5].copy()
    long_sessions = long_sessions.merge(df[["session_id", "company_id"]].drop_duplicates(), on="session_id")
    long_sessions = long_sessions.sort_values("duration_minutes", ascending=False).head(10)
    long_sessions["duration_hours"] = long_sessions["duration_minutes"] / 60

    st.write("Top 10 Sessões Mais Longas:")
    st.dataframe(long_sessions[["session_id", "company_id", "duration_minutes", "duration_hours"]].round(2))


def analyze_events_per_session(df: pd.DataFrame):
    """Analyze and display events per session statistics."""
    events_per_session = df.groupby("session_id").size().reset_index(name="event_count")

    st.subheader("Distribuição de Eventos por Sessão")
    percentiles = events_per_session["event_count"].describe(percentiles=[0.25, 0.5, 0.75, 0.90, 0.95, 0.99])

    st.write("Estatísticas da Distribuição:")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.write(f"Média: {percentiles['mean']:.1f}")
        st.write(f"Mediana: {percentiles['50%']:.1f}")
        st.write(f"Desvio Padrão: {percentiles['std']:.1f}")
    with col2:
        st.write(f"25º percentil: {percentiles['25%']:.1f}")
        st.write(f"75º percentil: {percentiles['75%']:.1f}")
        st.write(f"90º percentil: {percentiles['90%']:.1f}")
    with col3:
        st.write(f"95º percentil: {percentiles['95%']:.1f}")
        st.write(f"99º percentil: {percentiles['99%']:.1f}")
        st.write(f"Máximo: {percentiles['max']:.1f}")

    return events_per_session, percentiles


def plot_events_distribution(events_per_session: pd.DataFrame, percentiles: pd.Series):
    """Plot events per session distribution."""
    fig_events = plt.figure(figsize=(12, 6))
    main_max = percentiles["75%"] * 2
    bins = np.linspace(0, main_max, 30)
    plt.hist(events_per_session["event_count"].clip(upper=main_max), bins=bins, color=SINGLE_COLOR, alpha=0.8, edgecolor="black")
    plt.title("Distribuição de Eventos por Sessão (até 2x IQR)", pad=20, fontsize=14)
    plt.xlabel("Número de Eventos", fontsize=12)
    plt.ylabel("Número de Sessões", fontsize=12)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    st.pyplot(fig_events)


def analyze_activity_patterns(df: pd.DataFrame):
    """Analyze and display activity patterns by hour and day."""
    st.subheader("Padrões de Atividade por Hora e Dia da Semana")

    df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour
    df["day_of_week"] = pd.to_datetime(df["timestamp"]).dt.dayofweek

    day_map = {0: "Segunda", 1: "Terça", 2: "Quarta", 3: "Quinta", 4: "Sexta", 5: "Sábado", 6: "Domingo"}
    df["day_name"] = df["day_of_week"].map(day_map)

    activity_matrix = pd.crosstab(df["day_name"], df["hour"])
    day_order = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
    activity_matrix = activity_matrix.reindex(day_order)

    fig_heatmap, ax_heatmap = plt.subplots(figsize=(15, 8))
    im = plt.imshow(activity_matrix, aspect="auto", cmap="YlOrRd")
    plt.colorbar(im, label="Número de Eventos")

    plt.title("Heatmap de Atividade por Hora e Dia da Semana", pad=20, fontsize=14)
    plt.xlabel("Hora do Dia", fontsize=12)
    plt.ylabel("Dia da Semana", fontsize=12)
    plt.xticks(range(24), range(24))
    plt.yticks(range(len(day_order)), day_order)

    for i in range(len(activity_matrix.index)):
        for j in range(len(activity_matrix.columns)):
            value = activity_matrix.iloc[i, j]
            if value > 0:
                text_color = "white" if value > activity_matrix.values.max() / 2 else "black"
                plt.text(j, i, str(int(value)), ha="center", va="center", color=text_color)

    plt.tight_layout()
    st.pyplot(fig_heatmap)

    return df, day_order


def display_peak_activity(df: pd.DataFrame, day_order: list):
    """Display peak activity times and days."""
    st.subheader("Horários de Pico")
    total_by_hour = df.groupby("hour").size()
    peak_hour = total_by_hour.idxmax()
    peak_count = total_by_hour.max()

    st.write(f"Hora com mais atividade: {peak_hour}h com {peak_count} eventos")
    st.write(f"Média de eventos por hora: {total_by_hour.mean():.1f}")

    total_by_day = df.groupby("day_name").size()
    total_by_day = total_by_day.reindex(day_order)
    peak_day = total_by_day.idxmax()
    peak_day_count = total_by_day.max()

    st.write(f"Dia mais movimentado: {peak_day} com {peak_day_count} eventos")
    st.write(f"Média de eventos por dia: {total_by_day.mean():.1f}")


def display_analysis(df: pd.DataFrame):
    """Display all analysis visualizations and statistics."""
    if df is None:
        st.error("Erro ao carregar dados do S3")
        return

    df["company_id"] = df["metadata"].apply(extract_company_id)
    df["date"] = pd.to_datetime(df["timestamp"]).dt.date

    display_basic_stats(df)
    plot_daily_messages(df)
    plot_daily_sessions(df)
    plot_company_sessions(df)

    session_times, duration_percentiles = analyze_session_duration(df)
    plot_session_duration(session_times, duration_percentiles)
    analyze_long_sessions(session_times, df, duration_percentiles)

    events_per_session, percentiles = analyze_events_per_session(df)
    plot_events_distribution(events_per_session, percentiles)

    df, day_order = analyze_activity_patterns(df)
    display_peak_activity(df, day_order)


def main(user: dict):
    """Main function orchestrating the WhatsApp analysis page."""
    logger.info(f"Starting WhatsApp chats analysis page for user {user.get('email')}")
    utils.title_ui(file)

    start_datetime, end_datetime = setup_date_inputs()
    s3_key = get_s3_key(start_datetime, end_datetime)

    dataset_exists = check_dataset_exists(s3_key)
    if update_dataset(start_datetime, end_datetime, s3_key):
        dataset_exists = True

    if dataset_exists:
        with st.spinner("Carregando análise..."):
            df = load_from_s3(s3_key)
            display_analysis(df)


def page(user: dict, authenticator: object):
    logger.debug("Starting WhatsApp chats analysis page wrapper")
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
