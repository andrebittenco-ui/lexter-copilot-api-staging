import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import boto3
import botocore
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.external_services.users_api import users_api
from lexter_copilot.front import auth, page_config, sidebar, utils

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
    return f"front/petition_analysis/{hash_obj.hexdigest()}.parquet"


def prepare_dataframe(start_datetime: datetime, end_datetime: datetime) -> pd.DataFrame:
    """Prepare analysis dataframe from database data"""
    logger.info(f"Preparing dataframe for period {start_datetime} to {end_datetime}")

    sessions = m_crud.get_sessions(table, start_date=start_datetime.isoformat(), end_date=end_datetime.isoformat()).Items

    if not sessions:
        logger.warning("No sessions found for the given period")
        return None

    logger.info(f"Found {len(sessions)} sessions")

    # Create mapping of message_id to session
    message_session_mapping = {msg_id: session for session in sessions if session.message_ids for msg_id in session.message_ids}
    all_message_ids = list(message_session_mapping.keys())
    logger.info(f"Extracted {len(all_message_ids)} message IDs")

    messages = m_crud.get_messages(table, all_message_ids).Items
    logger.info(f"Retrieved {len(messages)} messages")
    one_piece_actions = []
    for msg in messages:
        if msg.actions:
            for action in msg.actions:
                if action.id == "CREATE_ONE_PIECE":
                    action_obj = action.model_dump(exclude_none=True)
                    # Add message_id, session_id, user_id and company_id
                    action_obj["message_id"] = msg.id
                    action_obj["created_at"] = msg.date
                    session = message_session_mapping.get(msg.id)
                    if session:
                        action_obj["session_id"] = session.id
                        action_obj["user_id"] = session.user_id
                        action_obj["company_id"] = session.company_id

                    # Get pages count list from evidence documents if they exist
                    if action.evidence_documents:
                        pages_count = []
                        for file_user_input in action.evidence_documents:
                            try:
                                if file_user_input.file.cortexId:
                                    doc_info_ = documents_pipeline_client.backoffice_api_get_document(file_user_input.file.cortexId)
                                    documents_pipeline_document_id = doc_info_.get("documents_pipeline_document_id")
                                    doc_info = documents_pipeline_client.get_document(documents_pipeline_document_id)
                                else:
                                    doc_info = documents_pipeline_client.get_document(file_user_input.file.documentId)
                                pages_count.append(doc_info.get("count_pages"))
                            except Exception as e:
                                logger.warning(f"Error getting document info: {e}")
                                pages_count.append(None)
                        action_obj["evidence_pages_count"] = pages_count

                    one_piece_actions.append(action_obj)

    if not one_piece_actions:
        logger.warning("No CREATE_ONE_PIECE actions found in messages")
        return None

    logger.info(f"Found {len(one_piece_actions)} CREATE_ONE_PIECE actions")

    df = pd.DataFrame(one_piece_actions)

    logger.info(f"Created dataframe with {len(df)} rows")
    return df


def group_length(length: int) -> str:
    """Group length of case breakdown into categories"""
    if length <= 250:
        return "01. 0-250"
    elif length <= 500:
        return "02. 251-500"
    elif length <= 1000:
        return "03. 501-1000"
    elif length <= 2000:
        return "04. 1001-2000"
    elif length <= 5000:
        return "05. 2001-5000"
    else:
        return "06. 5000+"


def group_evidence_count(count: int) -> str:
    """Group evidence count into categories"""
    if count == 0:
        return "01. 0"
    elif count == 1:
        return "02. 1"
    elif count <= 5:
        return "03. 2-5"
    elif count <= 10:
        return "04. 6-10"
    else:
        return "05. +10"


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

        # Filter out blacklisted companies
        df = df[~df["company_id"].isin(COMPANY_BLACKLIST)]
        logger.info(f"Filtered dataframe has {len(df)} rows after removing blacklisted companies")

        # Calculate derived fields after loading
        logger.info("Calculating derived fields")

        logger.info("Calculating case breakdown length groups")
        df["case_breakdown_length_group"] = df.apply(
            lambda x: group_length(len(str(x.case_breakdown))) if pd.notna(x.case_breakdown) else None, axis=1
        )

        logger.info("Calculating evidence counts")
        raw_evidence_count = df["evidence_documents"].apply(lambda x: len(x) if isinstance(x, np.ndarray) else 0)
        df["evidence_count_group"] = raw_evidence_count.apply(group_evidence_count)

        logger.info("Calculating has_evidence flag")
        df["has_evidence"] = df["evidence_documents"].apply(lambda x: len(x) > 0 if isinstance(x, np.ndarray) else False)

        logger.info("Successfully processed dataframe")
        return df

    except Exception as e:
        logger.error(f"Failed to load from S3: {e}", exc_info=True)
        return None


def display_analysis(actions_df: pd.DataFrame):
    """Display analysis visualizations"""
    logger.info(f"Found {len(actions_df)} initial petitions")
    st.markdown("---")

    filtered_df = apply_filters(actions_df)
    display_metrics(filtered_df)

    # First row - Types and Areas
    col1, col2 = st.columns(2)
    with col1:
        plot_piece_types(filtered_df)
    with col2:
        plot_areas(filtered_df)

    # Second row - Evidence and Case Length
    col1, col2 = st.columns(2)
    with col1:
        plot_evidence_distribution(filtered_df)
    with col2:
        plot_evidence_pages_distribution(filtered_df)

    # Third row - Company analysis
    col1, col2 = st.columns(2)
    company_data = get_company_data(filtered_df)
    with col1:
        plot_company_percentages(company_data, filtered_df)
    with col2:
        plot_case_length_distribution(filtered_df)

    # Raw data download
    st.subheader("Dados Brutos")
    utils.save_df_as_csv_button(filtered_df, fname="peticoes_iniciais.csv")


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Apply user-selected filters to the dataframe"""
    st.subheader("Filtros")
    col1, col2 = st.columns(2)

    with col1:
        selected_types = st.multiselect("Filtrar por Tipo de Peça", options=sorted(df["legal_piece_macro_type"].unique()), default=[])
    with col2:
        selected_areas = st.multiselect("Filtrar por Área", options=sorted(df["area"].unique()), default=[])

    filtered_df = df.copy()
    if selected_areas:
        filtered_df = filtered_df[filtered_df["area"].isin(selected_areas)]
    if selected_types:
        filtered_df = filtered_df[filtered_df["legal_piece_macro_type"].isin(selected_types)]

    return filtered_df


def display_metrics(df: pd.DataFrame):
    """Display key metrics"""
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total de Petições", len(df))
    with col2:
        st.metric("Com Documentos de Evidência", df["has_evidence"].sum())
    with col3:
        evidence_percentage = df["has_evidence"].mean() * 100
        st.metric("% com Evidências", f"{evidence_percentage:.1f}%")


def plot_piece_types(df: pd.DataFrame):
    """Plot legal piece types distribution by day"""
    st.subheader("Tipos de Peça por Dia")

    # Convert timestamp to datetime if not already
    df["created_at"] = pd.to_datetime(df["created_at"]).dt.date

    # Group by date and piece type
    daily_type_counts = df.groupby(["created_at", "legal_piece_macro_type"]).size().unstack(fill_value=0)

    # Sort by date
    daily_type_counts = daily_type_counts.sort_index()

    # Use colors in original order (lighter to darker)
    colors = MULTI_COLORS[: len(daily_type_counts.columns)]

    fig, ax = plt.subplots(figsize=(12, 6))
    _ = daily_type_counts.plot(kind="bar", stacked=True, ax=ax, color=colors)

    ax.set_xlabel("Data")
    ax.set_ylabel("Quantidade")
    ax.legend(title="Tipo de Peça", bbox_to_anchor=(1.05, 1), loc="upper left")

    # Add total count labels on top of each bar
    totals = daily_type_counts.sum(axis=1)
    for i, total in enumerate(totals):
        ax.text(i, total, f"{total}", ha="center", va="bottom")

    # Add value labels for each segment
    for c in daily_type_counts.columns:
        for i, val in enumerate(daily_type_counts[c]):
            if val > 0:  # Only show label if value is greater than 0
                # Find the bottom of current segment
                bottom = 0
                for other_c in daily_type_counts.columns:
                    if other_c == c:
                        break
                    bottom += daily_type_counts[other_c].iloc[i]  # Use iloc to avoid deprecation warning
                # Place text in middle of segment
                ax.text(i, bottom + val / 2, str(int(val)), ha="center", va="center")

    plt.xticks(rotation=45)
    plt.tight_layout()
    st.pyplot(fig)


def plot_areas(df: pd.DataFrame):
    """Plot area distribution"""
    st.subheader("Análise por Área")
    area_counts = df["area"].value_counts()
    area_pcts = (area_counts / len(df)) * 100

    top_areas = area_pcts.head(5)
    others_sum = area_pcts[5:].sum()
    others_count = area_counts[5:].sum()

    plot_data = pd.concat([top_areas, pd.Series({"Outros": others_sum})]) if len(area_pcts) > 5 else area_pcts
    plot_counts = pd.concat([area_counts.head(5), pd.Series({"Outros": others_count})]) if len(area_counts) > 5 else area_counts

    fig, ax = plt.subplots(figsize=(10, 6))
    _ = plot_data.plot(kind="bar", ax=ax, color=MULTI_COLORS[: len(plot_data)])
    ax.set_xlabel("Área")
    ax.set_ylabel("Porcentagem (%)")

    for i, v in enumerate(plot_data.iloc):
        count = plot_counts.iloc[i]
        ax.text(i, v, f"{v:.1f}% ({count})", ha="center", va="bottom")
    plt.xticks(rotation=45)
    plt.tight_layout()
    st.pyplot(fig)


def plot_evidence_distribution(df: pd.DataFrame):
    """Plot evidence documents distribution"""
    st.subheader("Distribuição de Documentos de Evidência")

    # Document count distribution
    evidence_counts = df["evidence_count_group"].value_counts()
    evidence_pcts = (evidence_counts / len(df)) * 100

    fig, ax = plt.subplots(figsize=(10, 6))

    # Plot number of documents
    _ = evidence_pcts.sort_index().plot(kind="bar", ax=ax, color=MULTI_COLORS[: len(evidence_pcts)])
    ax.set_xlabel("Número de Documentos")
    ax.set_ylabel("Porcentagem (%)")

    for i, v in enumerate(evidence_pcts.sort_index().iloc):
        count = evidence_counts.sort_index().iloc[i]
        ax.text(i, v, f"{v:.1f}% ({count})", ha="center", va="bottom")
    ax.tick_params(axis="x", rotation=45)

    plt.tight_layout()
    st.pyplot(fig)


def plot_evidence_pages_distribution(df: pd.DataFrame):
    """Plot distribution of evidence document page counts"""
    st.subheader("Distribuição de Páginas dos Documentos")

    # Add filter for evidence count groups
    available_groups = sorted(df["evidence_count_group"].unique())
    selected_groups = st.multiselect(
        "Filtrar por grupos de quantidade de evidências",
        options=available_groups,
        default=available_groups,
        help="Selecione um ou mais grupos de quantidade de evidências para análise",
    )

    # Filter dataframe based on selected evidence count groups
    filtered_df = df[df["evidence_count_group"].isin(selected_groups)]

    # Get all page counts and flatten the list of lists
    all_pages = []
    for pages in filtered_df["evidence_pages_count"].dropna():
        if isinstance(pages, (list, np.ndarray)):
            all_pages.extend([p for p in pages if p is not None])

    if not all_pages:
        st.warning("Nenhum documento com contagem de páginas encontrado")
        return

    # Define custom bins for legal documents
    bins = [0, 1, 5, 10, 20, 50, 100, float("inf")]
    labels = ["1 página", "2-5 páginas", "6-10 páginas", "11-20 páginas", "21-50 páginas", "51-100 páginas", "Mais de 100 páginas"]

    # Group pages into meaningful bins
    pages_series = pd.Series(all_pages)
    pages_bins = pd.cut(pages_series, bins=bins, labels=labels, right=True)
    pages_counts = pages_bins.value_counts().sort_index()
    pages_pcts = (pages_counts / len(all_pages)) * 100

    fig, ax = plt.subplots(figsize=(10, 6))
    _ = pages_pcts.plot(kind="bar", ax=ax, color=MULTI_COLORS[: len(pages_pcts)])
    ax.set_xlabel("Número de Páginas")
    ax.set_ylabel("Porcentagem (%)")

    # Add value labels on top of each bar
    for i, v in enumerate(pages_pcts):
        count = pages_counts.iloc[i]
        ax.text(i, v, f"{v:.1f}% ({int(count)})", ha="center", va="bottom")

    plt.xticks(rotation=45)
    plt.tight_layout()
    st.pyplot(fig)


def plot_case_length_distribution(df: pd.DataFrame):
    """Plot case length distribution"""
    st.subheader("Distribuição do Tamanho dos Casos")
    length_counts = df["case_breakdown_length_group"].value_counts()
    length_pcts = (length_counts / len(df)) * 100

    fig, ax = plt.subplots(figsize=(10, 6))
    _ = length_pcts.sort_index().plot(kind="bar", ax=ax, color=MULTI_COLORS[: len(length_pcts)])
    ax.set_xlabel("Tamanho do Caso")
    ax.set_ylabel("Porcentagem (%)")

    for i, v in enumerate(length_pcts.sort_index().iloc):
        count = length_counts.sort_index().iloc[i]
        ax.text(i, v, f"{v:.1f}% ({count})", ha="center", va="bottom")
    plt.xticks(rotation=45)
    plt.tight_layout()
    st.pyplot(fig)


def get_company_data(df: pd.DataFrame) -> tuple:
    """Get company data and labels"""
    company_counts = df["company_id"].value_counts().head(5)
    company_names = {}

    for company_id in company_counts.index:
        try:
            company_dict = users_api.get_company(company_id)
            company_names[company_id] = company_dict["name"] if company_dict else company_id
        except Exception as e:
            logger.error(f"Error getting company name for {company_id}: {e}")
            company_names[company_id] = company_id

    labels = [f"{company_id}\n{company_names[company_id]}" for company_id in company_counts.index]
    return company_counts, labels


def plot_company_percentages(company_data: tuple, df: pd.DataFrame):
    """Plot company percentages"""
    company_counts, labels = company_data
    st.subheader("Top 5 Empresas por Volume de Petições")
    company_pcts = (company_counts / len(df)) * 100

    # Create new labels with percentage and count
    labels_with_values = [f"{pct:.1f}% ({count})" for pct, count in zip(company_pcts, company_counts)]

    fig, ax = plt.subplots(figsize=(10, 6))
    _ = company_pcts.plot(kind="bar", ax=ax, color=MULTI_COLORS[: len(company_pcts)])
    ax.set_xticklabels(labels)
    ax.set_ylabel("Porcentagem (%)")

    # Add value labels on top of each bar
    for i, v in enumerate(company_pcts.iloc):
        ax.text(i, v, labels_with_values[i], ha="center", va="bottom")

    plt.xticks(rotation=45)
    plt.tight_layout()
    st.pyplot(fig)


def main(user: dict):
    logger.info(f"Starting initial petition analysis page for user {user.get('email')}")
    utils.title_ui(file)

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

    s3_key = get_s3_key(start_datetime, end_datetime)

    # Verifica se já existe um dataset para o período selecionado
    dataset_exists = False
    col2, col1 = st.columns([1, 8])  # Cria colunas para layout consistente
    try:
        # Tenta acessar o arquivo no S3
        s3_client.head_object(Bucket=cfg.BUCKET_ML_WORKER, Key=s3_key)
        dataset_exists = True
        col1.info("💡 Os dados já existem para este período. " "Use 'Atualizar Dataset' apenas se precisar recalcular.")
    except botocore.exceptions.ClientError:
        col1.warning("📊 Clique em 'Atualizar Dataset' para gerar a análise deste período.")

    update_button = col2.button("Atualizar Dataset")
    if update_button:
        with st.spinner("Atualizando dados para análise..."):
            df = prepare_dataframe(start_datetime, end_datetime)
            if df is not None:
                if save_to_s3(df, s3_key):
                    st.success("Dataset atualizado com sucesso!")
                    dataset_exists = True
                else:
                    st.error("Erro ao salvar dataset")
            else:
                st.warning("Nenhum dado encontrado para o período selecionado")
        logger.info("Dataset update process completed")
        st.rerun()

    if dataset_exists:
        with st.spinner("Carregando análise..."):
            df = load_from_s3(s3_key)
            if df is not None:
                display_analysis(df)
            else:
                st.error("Erro ao carregar dados do S3")


def page(user: dict, authenticator: object):
    logger.debug("Starting initial petition analysis page wrapper")
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


auth.auth_wrapper(page)
