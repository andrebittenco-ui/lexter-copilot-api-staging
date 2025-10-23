import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import awswrangler as wr
import boto3
import pandas as pd

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import crud
from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.schemas import AgentInput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.settings import SRC_DIR

QUERIES_DIR = Path(SRC_DIR) / "scripts/20250630_laas_abandonment_timestamp_update/queries"
assistant_table = get_assistant_table()
stp_func_client = boto3.client("stepfunctions")


def update_abandonments_timestamp():
    """
    Update abandonment timestamp for abandonments that have a last_applicant_event_timestamp but no abandonment_timestamp
    """
    # Get all abandonments to migrate
    abandonment_dicts = _get_abandonments_to_update()
    logger.info(f"Found {len(abandonment_dicts)} abandonments to migrate")

    if len(abandonment_dicts) > 0:
        # Process each claim
        success_abandonments_update = []
        failed_abandonments_update = []

        # abandonment_dict=abandonment_dicts[0]
        for abandonment_dict in abandonment_dicts:
            agent_input = _prepare_agent_input_from_claim(abandonment_dict)

            # teste=input_.model_dump(exclude_none=True)
            try:
                # Insert abandonment classification
                crud.update_abandon_classification(
                    assistant_table,
                    agent_input.partner_id,
                    agent_input.claim_id,
                    update_data={
                        "abandonment_timestamp": agent_input.abandonment_timestamp.isoformat() if agent_input.abandonment_timestamp else None
                    },
                )

                success_abandonments_update.append(abandonment_dict["claim_id"])
                logger.info(f"Updated abandonment classification: partner_id={agent_input.partner_id}, claim_id={agent_input.claim_id}")
            except Exception as e:
                failed_abandonments_update.append(abandonment_dict["claim_id"])
                logger.error(
                    f"Failed to update abandonment classification: partner_id={agent_input.partner_id}, claim_id={agent_input.claim_id}, error={str(e)}"
                )

        return success_abandonments_update, failed_abandonments_update
    else:
        logger.info("No abandonments found to migrate")
        return [], []


def _get_abandonments_to_update() -> List[dict]:
    """
    Gets all claims that need to be updated for abandonment timestamp
    """
    query_fpath = QUERIES_DIR / f"abandonments_timestamp_to_update_{os.getenv('STAGE')}.sql"

    df = _execute_query(query_fpath)

    if df.empty:
        logger.info("No abandonments found to update")
        return []

    # Convert DataFrame records to list of dicts with proper datetime handling
    logger.info(f"Found {len(df)} abandonments to update")
    abandonment_dicts = []
    for record in df.to_dict("records"):
        # Handle timestamp and null value conversions
        for key, value in record.items():
            if isinstance(value, pd.Timestamp):
                record[key] = value.to_pydatetime()
            if pd.isna(value):
                record[key] = None
        abandonment_dicts.append(record)
    return abandonment_dicts


def _execute_query(
    query_fpath: Path,
    params: Optional[Dict[str, Any]] = None,
    database: str = "gold_data_eng_production",
) -> pd.DataFrame:
    """
    Executes a SQL query from a file path
    """
    with open(query_fpath, "r") as f:
        query = f.read()

    if params:
        for key, value in params.items():
            query = query.replace(f"{{{{{key}}}}}", str(value))

    try:
        df = wr.athena.read_sql_query(sql=query, database=database, ctas_approach=False)
        return df
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        return pd.DataFrame()


def _prepare_agent_input_from_claim(claim: dict) -> AgentInput:
    """
    Prepares input for abandonment classification process
    """
    return AgentInput(
        partner_id=claim["partner_id"],
        claim_id=claim["claim_id"],
        previous_lead_stage=claim["previous_lead_stage"].replace("_", " ") if claim["previous_lead_stage"] else None,
        abandonment_timestamp=claim["abandonment_timestamp"] if claim["abandonment_timestamp"] else None,
        last_applicant_event_timestamp=claim["last_applicant_event_timestamp"],
    )


if __name__ == "__main__":
    update_abandonments_timestamp()
