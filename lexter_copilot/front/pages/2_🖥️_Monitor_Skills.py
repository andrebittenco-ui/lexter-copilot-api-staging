import datetime
import json
import warnings
from pathlib import Path
from typing import Optional

import awswrangler as wr
import boto3
import pandas as pd
import streamlit as st

from lexter_copilot import schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import get_config_by_stage
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.front import auth, page_config, sidebar, utils
from lexter_copilot.front.components import documents as d_comp
from lexter_copilot.front.components import messages as m_comp
from lexter_copilot.front.utils import get_user_id_by_email

warnings.filterwarnings("ignore")

file = Path(__file__).resolve()
page_config.set_page_config(file, layout="wide")
qp = st.query_params
sfn_client = boto3.client("stepfunctions")


def page(user: dict, authenticator: object):
    main(user)
    sidebar.sidebar(file.stem, user, authenticator)


def main(user: dict):
    utils.title_ui(file)
    cfg = get_config_by_stage()
    arn_prefix = cfg.external_services.COPILOT_API_EXECUTION_ARN

    with st.expander("Input", expanded=True):
        st.header("Input do lexter-copilot")

        col1, _, col2, _ = st.columns([0.3, 0.025, 0.3, 0.375])

        with col1:
            email = st.text_input("Email", value="", placeholder="email@exemplo.com", key="email")

            col1_1, _, col1_2, _ = st.columns([0.35, 0.03, 0.35, 0.27])

            with col1_1:
                st.date_input("Data Mínima", datetime.date.today() - datetime.timedelta(days=90), min_value=datetime.date(2024, 1, 1), key="min_date")
                st.number_input(label="Limite de ações", min_value=1, max_value=9999, value=50, key="number_action")

            with col1_2:
                st.date_input("Data Máxima", datetime.date.today(), key="max_date")

        with col2:
            user_id = st.text_input("user_id", value="", placeholder="", key="user_id")

        if not user_id and not email:
            st.info("Para continuar insira um e-mail válido ou id do usuário.")
            st.stop()

        if email:
            user_id = get_user_id_by_email(email, cfg)
            if not user_id:
                st.error("Email não encontrado")
                st.stop()

    df_copilot = get_copilot_events(user_id, cfg)
    with st.expander("Output", expanded=True):
        st.header("Output do lexter-copilot")
        st.dataframe(df_copilot.sort_values("timestamp", ascending=False).reset_index(drop=True))
    show_user_requests(df_copilot, cfg.STAGE, arn_prefix)


def get_copilot_events(user_id: str, cfg) -> pd.DataFrame:
    """Retrieve copilot events for a user."""
    logger.info("Pegando os eventos do usuário")
    min_date = st.session_state["min_date"]
    max_date = st.session_state["max_date"]

    query_copilot = f"""
        SELECT
            user_id,
            product,
            source,
            cast(timestamp as timestamp) as timestamp,
            external_id,
            action,
            sub_action,
            payload,
            session_id,
            request_id,
            company_id,
            platform,
            device,
            date
        FROM "gold_lexter_events"."lexter_events_{cfg.STAGE}"
        WHERE user_id='{user_id}'
            AND date>='2024-01-01'
            AND cast(date as date) >= CAST('{min_date}' AS DATE)
            AND cast(date as date) <= CAST('{max_date}' AS DATE)
        ORDER BY "timestamp" DESC
    """
    df_copilot = wr.athena.read_sql_query(sql=query_copilot, database=f"lexter-events-{cfg.STAGE}", ctas_approach=False)
    return df_copilot


def pre_process(df: pd.DataFrame, stage: str) -> pd.DataFrame:
    """Pre-process the DataFrame."""
    df = df[(df["source"] == f"lexter-copilot-api-{stage}-chat_worker") & (df["action"] != "SENT_MSG")]
    df = df[(df["sub_action"] != "END") | (df["action"] == "legal_questions")]
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.tz_localize("utc").dt.tz_convert("America/Sao_Paulo")
    df = df.sort_values("timestamp", ascending=False).reset_index(drop=True)
    return df


def show_user_requests(df: pd.DataFrame, stage: str, arn_prefix: str):
    """Display the unique request_igds in the dataframe."""
    df = pre_process(df, stage)
    request_ids = df["request_id"].unique()
    max = st.session_state["number_action"]
    count = 0
    st.write("Request IDs encontrados:")
    for request_id in request_ids:
        if count == max:
            break
        logger.info(f"Coletando  informações do seguinte request_id: {request_id}")
        show_request(df, request_id, arn_prefix)
        count = count + 1


def show_request(df: pd.DataFrame, request_id: str, arn_prefix: str, disabled: bool = False):
    """Display the request details and render UI components."""
    df_request = df[df["request_id"] == request_id]
    df_request = df_request.copy()
    df_request["input_data"] = df_request["payload"].apply(json.loads)
    payload = df_request["input_data"].iloc[0]
    logger.info(f"Payload: {payload}")
    action = df_request["action"].iloc[0]
    entire_document = get_entire_output(request_id, arn_prefix)
    content = get_content(request_id, arn_prefix)
    text = get_text(request_id, arn_prefix)

    with st.expander(f"{action} - {request_id}", expanded=False):
        st.header(f"Request ID: {request_id}")
        st.write(f"Data da Requisição: {df_request['timestamp'].iloc[0].strftime('%d-%m-%Y %H:%M:%S GMT-3')}")
        if action == "legal_questions":
            df_start = df_request[df_request["sub_action"] == "START"]
            df_end = df_request[df_request["sub_action"] == "END"]
            render_dict_to_columns(df_start["input_data"].iloc[0], disabled)
            render_dict_to_columns(df_end["input_data"].iloc[0], disabled)
        elif "action" in payload:
            render_msg_action(df_request, disabled)
        elif "msg_text" in payload:
            st.text_area("Message", value=payload["msg_text"], key=get_uuid_str())
        else:
            st.text_area("Action", value=action, key=get_uuid_str())
            render_dict_to_columns(payload, disabled)
        if text:
            st.info("Confira se o 'text' realmente foi usado olhando os campos anteriores.")
            st.text_area("Case Breakdown text:", value=text, disabled=disabled, key=get_uuid_str())
        if content:
            st.info("Confira se o 'content' realmente foi usado olhando os campos anteriores.")
            st.subheader("Content:")
            st.markdown(content)
        if entire_document:
            logger.info("Começando renderização do documento por inteiro")
            st.subheader("Output Completo")
            st.write("")
            st.write("")
            m_comp.show_replace_entire_document_action_ui(entire_document)
            logger.info("Finalizando renderização do documento por finalizando")

        st.info("Request id finalizado.")


def get_content(request_id: str, arn_prefix: str) -> Optional[str]:
    """
    Retrieves the entire output document for a given request ID.
    Args:
        request_id (str): The ID of the request.
    Returns:
        Optional[schemas.ReplaceEntireDocumentActionFormatted]: The entire output document, or None if the execution does not exist.
    Raises:
        None
    """
    logger.info("Coletando o content do usuário.")
    exec_arn = arn_prefix[:-1] + request_id
    logger.info(f"Da seguinte execução: {exec_arn}")
    try:
        exec_resp = sfn_client.describe_execution(executionArn=exec_arn)
    except sfn_client.exceptions.ExecutionDoesNotExist:
        st.error("Execução não encontrada")
        return None

    if exec_resp["status"] != "SUCCEEDED":
        return None

    input = json.loads(exec_resp["input"])

    if "messages" in input:
        message = input["messages"][-1]

        if "content" in message:
            return message["content"]

    if "content" in input:
        return input["content"]

    return None


def get_text(request_id: str, arn_prefix: str) -> Optional[str]:
    """
    Retrieves the entire output document for a given request ID.
    Args:
        request_id (str): The ID of the request.
    Returns:
        Optional[schemas.ReplaceEntireDocumentActionFormatted]: The entire output document, or None if the execution does not exist.
    Raises:
        None
    """
    logger.info("Coletando o text do case breakdown.")
    exec_arn = arn_prefix[:-1] + request_id
    logger.info(f"Da seguinte execução: {exec_arn}")
    try:
        exec_resp = sfn_client.describe_execution(executionArn=exec_arn)
    except sfn_client.exceptions.ExecutionDoesNotExist:
        st.error("Execução não encontrada")
        return None

    if exec_resp["status"] != "SUCCEEDED":
        return None

    input = json.loads(exec_resp["input"])

    if "messages" in input:
        message = input["messages"][-1]

        if "actions" in message:
            action = message["actions"][0]

            if "case_breakdown" in action:
                case_breakdown = action["case_breakdown"]

                if "text" in case_breakdown:
                    return case_breakdown["text"]

    return None


def get_entire_output(request_id: str, arn_prefix: str) -> Optional[schemas.ReplaceEntireDocumentActionFormatted]:
    """Retrieve the entire output document for a given request ID."""
    logger.info("Coletando  informações do documnto de resultado")
    exec_arn = arn_prefix[:-1] + request_id
    logger.info(f"Da seguinte execução: {exec_arn}")
    try:
        exec_resp = sfn_client.describe_execution(executionArn=exec_arn)
    except sfn_client.exceptions.ExecutionDoesNotExist:
        st.error("Execução não encontrada")
        return None
    if exec_resp["status"] != "SUCCEEDED":
        return None
    output_dict = json.loads(exec_resp["output"])
    output = schemas.OutputBody.model_validate(output_dict["output_chat_worker"]["Payload"])
    if not output.messages:
        return None
    last_msg = output.messages[-1]
    entire_document = next((action for action in last_msg.actions if isinstance(action, schemas.ReplaceEntireDocumentActionFormatted)), None)
    logger.info(f"Concluido com sucesso, amostra: {str(entire_document)[0:500]}")
    return entire_document


def render_msg_action(df: pd.DataFrame, disabled: bool = False):
    """Render the message action."""
    action_data = df["input_data"].iloc[0].get("action")
    if not action_data:
        st.text_area("Action", value=df["action"].iloc[0], key=get_uuid_str())
        st.text_area("Message", value=df["input_data"].iloc[0].get("msg_text", ""), key=get_uuid_str())
        return
    col1, col2 = st.columns([1, 1])
    col1.text_area("Message", value=df["input_data"].iloc[0].get("msg_text", ""), key=get_uuid_str())
    render_dict_to_columns(action_data, disabled)
    render_references(action_data, col1, col2)


def render_references(action: dict, col1, col2):
    """Render reference_piece and case_breakdown if present."""
    logger.info("Começando criação do botão de download")
    if isinstance(action.get("reference_piece"), dict):
        document_id = action["reference_piece"].get("cortexId")
        logger.info(f"Document id: {document_id}")
        if document_id:
            try:
                col1.write("Peça de Referência")
                document = d_comp.get_document_cortex(col1, document_id)
                d_comp.download_document_button(col1, document)
            except Exception as e:
                col1.error(f"Documento não encontrado: {e}")
    if isinstance(action.get("case_breakdown"), dict):
        document_id = action["case_breakdown"].get("cortexId")
        logger.info(f"Document id: {document_id}")
        if document_id:
            try:
                col2.write("Case Breakdown")
                document = d_comp.get_document_cortex(col2, document_id)
                d_comp.download_document_button(col2, document)
            except Exception as e:
                col2.error(f"Documento não encontrado: {e}")
    logger.info("Finalizando criação do botão de download")


def render_dict_to_columns(data: dict, disabled: bool = False):
    """Render dictionary items into two Streamlit columns."""
    logger.info("action renderizando colunas")
    logger.info(f"dict: {data}")
    col1, col2 = st.columns([1, 1])
    items = [(k, v) for k, v in data.items() if v not in ("", None)]
    for i, (k, v) in enumerate(items):
        col = col1 if i % 2 == 0 else col2
        if isinstance(v, dict):
            for sub_k, sub_v in v.items():
                if sub_v not in ("", None):
                    col.text_area(f"{k}.{sub_k}", value=sub_v, disabled=disabled, key=get_uuid_str())
        else:
            col.text_area(k, value=v, disabled=disabled, key=get_uuid_str())


auth.auth_wrapper(page)
