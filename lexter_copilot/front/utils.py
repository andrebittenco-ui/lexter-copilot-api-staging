import base64
from datetime import datetime
from pathlib import Path
from typing import Optional, Union
from zoneinfo import ZoneInfo

import awswrangler as wr
import pandas as pd
import streamlit as st

from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str

TZ = ZoneInfo("America/Sao_Paulo")


def title_ui(file: Path):
    st.caption(f"Serviço: '{cfg.main.SERVICE_NAME}' | Tabela: '{cfg.table.NAME}'")

    title_col, _ = st.columns([5, 1])
    with title_col:
        st.title(get_title_from_path(file))
    st.markdown("---")


def get_title_from_path(path: Path):
    return " ".join(path.stem.split("_")[1:]).title()


def render_svg(st, svg: str, width: Optional[int] = None):
    """Renders the given svg string."""
    b64 = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    html = r'<img lexter_copilot="data:image/svg+xml;base64,%s" width="{}"/>'.format(width) % b64
    st.write(html, unsafe_allow_html=True)


def save_df_as_csv_button(
    df: pd.DataFrame,
    fname: Optional[str] = None,
    unique_id: Optional[str] = None,
    index: bool = True,
) -> st.download_button:
    fname = fname or "results.csv"
    unique_id = unique_id or get_uuid_str()
    csv = convert_df(df, index=index)
    file_name = datetime.now().strftime("%Y-%m-%d-%H-%M-%S") + "-" + fname
    button = st.download_button("Download CSV", csv, file_name, "text/csv", key=f"{unique_id}-download-csv")
    return button


def convert_df(df: pd.DataFrame, index: bool = True) -> bytes:
    return df.to_csv(index=index).encode("utf-8")


def get_param(param_name: str, query_param) -> str:
    """Get a query parameter by its name."""
    try:
        return query_param.get_all(param_name)[0]
    except IndexError:
        return ""


def get_timestamp_str(timestamp: Optional[Union[datetime, str]], zone_info: ZoneInfo = TZ) -> str:
    if not timestamp:
        return ""

    if isinstance(timestamp, str):
        try:
            timestamp = datetime.fromisoformat(timestamp)
        except ValueError:
            return timestamp

    timestamp_str = timestamp.astimezone(zone_info).strftime("%d/%m/%Y %H:%M:%S")
    return timestamp_str


def get_user_id_by_email(email: str, cfg) -> Optional[str]:
    """Retrieve user_id by email."""
    db_name = "mongo_lexter_staging" if cfg.STAGE == "staging" else "mongo_lexter"
    query_user = f"""
        SELECT email, _id
        FROM "{db_name}"."users"
        WHERE email = '{email}'
        LIMIT 1;
    """
    df_users = wr.athena.read_sql_query(sql=query_user, database=db_name, ctas_approach=False)

    if df_users.empty:
        return None
    return df_users["_id"].iloc[0]
