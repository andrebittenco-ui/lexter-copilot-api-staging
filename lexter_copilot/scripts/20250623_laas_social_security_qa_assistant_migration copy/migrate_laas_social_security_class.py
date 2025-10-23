import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import awswrangler as wr
import boto3
import pandas as pd

from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import crud
from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1.schemas import SocialSecurityClassificationDB
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.settings import SRC_DIR

QUERIES_DIR = Path(SRC_DIR) / "scripts/20250623_laas_social_security_qa_assistant_migration/queries"
assistant_table = get_assistant_table()
stp_func_client = boto3.client("stepfunctions")


def migrate_social_security_classifications():
    """
    Migrate social security classifications from Lexter Copilot QA to Lexter Copilot Assistant
    """
    # Get all social security classifications to migrate
    ss_class_dicts = _get_social_security_classifications_to_migrate()
    logger.info(f"Found {len(ss_class_dicts)} social security classifications to migrate")

    if len(ss_class_dicts) > 0:
        # Process each claim
        success_social_security_classifications_migrated = []
        failed_social_security_classifications = []

        # ss_class_dict=ss_class_dicts[0]
        for ss_class_dict in ss_class_dicts:
            input_ = SocialSecurityClassificationDB.model_validate(ss_class_dict)
            # teste=input_.model_dump(exclude_none=True)
            try:
                # Insert social security classification
                crud.insert_social_security_classification(assistant_table, input_)

                success_social_security_classifications_migrated.append(ss_class_dict["claim_id"])
                logger.info(f"Inserted social security classification: partner_id={input_.partner_id}, claim_id={input_.claim_id}")
            except Exception as e:
                failed_social_security_classifications.append(ss_class_dict["claim_id"])
                logger.error(
                    f"Failed to insert social security classification: partner_id={input_.partner_id}, claim_id={input_.claim_id}, error={str(e)}"
                )

        return success_social_security_classifications_migrated, failed_social_security_classifications
    else:
        logger.info("No social security classifications found to migrate")
        return [], []


def _get_social_security_classifications_to_migrate() -> List[dict]:
    """
    Gets all claims that need to be processed for social security classification
    """
    query_path = QUERIES_DIR / f"laas_social_sec_class_migration_qa_to_assistant_{os.getenv('STAGE')}.sql"

    df = _execute_query(query_path)

    if df.empty:
        logger.info("No social security classifications found to process")
        return []

    # Convert DataFrame records to list of dicts with proper datetime handling
    logger.info(f"Found {len(df)} social security classifications to process")
    ss_class_dicts = []
    for record in df.to_dict("records"):
        # Handle timestamp and null value conversions
        for key, value in record.items():
            if isinstance(value, pd.Timestamp):
                record[key] = value.to_pydatetime()
            if pd.isna(value):
                record[key] = None
        ss_class_dicts.append(record)
    return ss_class_dicts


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
    migrate_social_security_classifications()
