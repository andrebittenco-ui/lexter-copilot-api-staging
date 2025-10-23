import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import awswrangler as wr
import boto3
import pandas as pd

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import crud
from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.schemas import AbandonClassificationDB
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.settings import SRC_DIR

QUERIES_DIR = Path(SRC_DIR) / "scripts/20250623_laas_abandonment_qa_assistant_migration/queries"
assistant_table = get_assistant_table()
stp_func_client = boto3.client("stepfunctions")


def migrate_abandonments():
    """
    Migrate abandonments from Lexter Copilot QA to Lexter Copilot Assistant
    """
    # Get all abandonments to migrate
    abandonment_dicts = _get_abandonments_to_migrate()
    logger.info(f"Found {len(abandonment_dicts)} abandonments to migrate")

    if len(abandonment_dicts) > 0:
        # Process each claim
        success_abandonments_migrated = []
        failed_abandonments = []

        # abandonment_dict=abandonment_dicts[0]
        for abandonment_dict in abandonment_dicts:
            input_ = AbandonClassificationDB.model_validate(abandonment_dict)
            # teste=input_.model_dump(exclude_none=True)
            try:
                # Insert abandonment classification
                crud.insert_abandon_classification(assistant_table, input_)

                success_abandonments_migrated.append(abandonment_dict["claim_id"])
                logger.info(f"Inserted abandonment classification: partner_id={input_.partner_id}, claim_id={input_.claim_id}")
            except Exception as e:
                failed_abandonments.append(abandonment_dict["claim_id"])
                logger.error(
                    f"Failed to insert abandonment classification: partner_id={input_.partner_id}, claim_id={input_.claim_id}, error={str(e)}"
                )

        return success_abandonments_migrated, failed_abandonments
    else:
        logger.info("No abandonments found to migrate")
        return [], []


def _get_abandonments_to_migrate() -> List[dict]:
    """
    Gets all claims that need to be processed for abandonment classification
    """
    query_fpath = QUERIES_DIR / f"laas_abandonment_migration_qa_to_assistant_{os.getenv('STAGE')}.sql"

    df = _execute_query(query_fpath)

    if df.empty:
        logger.info("No abandonments found to migrate")
        return []

    # Convert DataFrame records to list of dicts with proper datetime handling
    logger.info(f"Found {len(df)} abandonments to migrate")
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


if __name__ == "__main__":
    migrate_abandonments()
