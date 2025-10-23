from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

import pandas as pd

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import keys
from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.schemas import AbandonClassification, AbandonClassificationDB
from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import DATA_DIR
from lexter_copilot.crud import base


def insert_abandon_classification(assistant_table, abandon_classification: AbandonClassificationDB) -> dict:
    """Inserts an abandonment classification into the database."""
    try:
        return base.insert_item(assistant_table, abandon_classification)
    except Exception as e:
        logger.exception(f"Error creating abandonment classification: {e}")
        raise


def get_abandon_classification(assistant_table, partner_id: str, claim_id: str) -> Optional[AbandonClassificationDB]:
    """Retrieves an abandonment classification from the database."""
    try:
        response = assistant_table.get_item(Key=keys.abandon_classification_key(partner_id, claim_id))
        item = response.get("Item")

        if item:
            return AbandonClassificationDB(**item)
        return None
    except Exception as e:
        logger.exception(f"Error retrieving abandonment classification: {e}")
        raise


def update_previous_lead_stage(assistant_table, partner_id: str, claim_id: str, previous_lead_stage: str) -> bool:
    """Updates the previous lead stage of an abandonment classification."""
    try:
        update_data = {"previous_lead_stage": previous_lead_stage}
        base.update_item(assistant_table, update_data, **keys.abandon_classification_key(partner_id, claim_id))
        return True
    except Exception as e:
        logger.exception(f"Error updating previous lead stage: {e}")
        raise


def update_abandon_classification(assistant_table, partner_id: str, claim_id: str, update_data: dict) -> bool:
    """Updates an abandonment classification in the database."""
    try:
        base.update_item(assistant_table, update_data, **keys.abandon_classification_key(partner_id, claim_id))
        return True
    except Exception as e:
        logger.exception(f"Error updating abandonment classification: {e}")
        raise


def delete_abandon_classification(assistant_table, partner_id: str, claim_id: str) -> bool:
    """Deletes an abandonment classification from the database."""
    try:
        assistant_table.delete_item(Key=keys.abandon_classification_key(partner_id, claim_id))
        return True
    except Exception as e:
        logger.exception(f"Error deleting abandonment classification: {e}")
        raise


def get_all_abandon_classifications(assistant_table) -> List[AbandonClassificationDB]:
    """Gets all abandonment classifications from the database."""
    try:
        all_items = []
        last_key = None

        while True:
            items, last_key = get_abandon_classifications(assistant_table, last_evaluated_key=last_key)
            all_items.extend(items)

            if not last_key:
                break

        return all_items
    except Exception as e:
        logger.exception(f"Error retrieving all abandonment classifications: {e}")
        raise


def get_abandon_classifications(
    assistant_table,
    reason: Optional[str] = None,
    limit: int = 100,
    last_evaluated_key: Optional[dict] = None,
) -> Tuple[List[AbandonClassificationDB], Optional[dict]]:
    """Gets abandonment classifications by reason using GSI1 with pagination."""
    try:
        query_params = {
            "IndexName": GSI1,
            "KeyConditionExpression": "#gsi1_pk = :gsi1_pk",
            "ExpressionAttributeNames": {"#gsi1_pk": GSI1_PK},
            "ExpressionAttributeValues": {":gsi1_pk": keys.abandon_classification_gsi1_pk()},
            "Limit": limit,
        }

        if reason:
            query_params["KeyConditionExpression"] += " AND begins_with(#gsi1_sk, :reason)"
            query_params["ExpressionAttributeNames"]["#gsi1_sk"] = GSI1_SK
            query_params["ExpressionAttributeValues"][":reason"] = f"{reason}#"

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = assistant_table.query(**query_params)

        items = [AbandonClassificationDB(**item) for item in response.get("Items", [])]
        next_key = response.get("LastEvaluatedKey")

        return items, next_key
    except Exception as e:
        logger.exception(f"Error retrieving abandonment classifications: {e}")
        raise


def get_partner_abandon_classifications_by_partner(
    assistant_table,
    partner_id: str,
    limit: int = 100,
    last_evaluated_key: Optional[dict] = None,
) -> Tuple[List[AbandonClassificationDB], Optional[dict]]:
    """Gets abandonment classifications for a partner with pagination."""
    try:
        pk = keys.abandon_classification_pk(partner_id)
        query_params = {
            "KeyConditionExpression": "#pk = :pk",
            "ExpressionAttributeNames": {"#pk": PK},
            "ExpressionAttributeValues": {":pk": pk},
            "Limit": limit,
        }

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = assistant_table.query(**query_params)

        items = [AbandonClassificationDB(**item) for item in response.get("Items", [])]
        next_key = response.get("LastEvaluatedKey")

        return items, next_key
    except Exception as e:
        logger.exception(f"Error retrieving all abandonment classifications for partner {partner_id}: {e}")
        raise


def export_abandon_classifications(assistant_table, output_fpath: Optional[Path] = None):
    """Exports abandonment classifications to a CSV file."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        items = get_all_abandon_classifications(assistant_table)
        abandon_classifications = [
            AbandonClassification(**{k: v for k, v in item.model_dump().items() if k in AbandonClassification.model_fields}) for item in items
        ]
        df = pd.DataFrame([item.model_dump() for item in abandon_classifications])

        if output_fpath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_fpath = DATA_DIR / f"abandon_classifications_{timestamp}.csv"

        df.to_csv(output_fpath, index=False)

        print_abandon_classifications_by_reason(abandon_classifications)

        return output_fpath
    except Exception as e:
        logger.exception(f"Error exporting abandonment classifications: {e}")
        raise


def print_abandon_classifications_by_reason(abandon_classifications: List[AbandonClassification]) -> List[Tuple[str, int]]:
    """Prints the count of abandonment classifications ordered by most common reason."""
    try:
        reasons = [item.reason for item in abandon_classifications if item.reason]

        reason_counts = {}
        for reason in reasons:
            reason_counts[reason] = reason_counts.get(reason, 0) + 1

        sorted_reasons = sorted(reason_counts.items(), key=lambda x: x[1], reverse=True)

        print("\nAbandonment Classifications by Reason:")
        print("--------------------------------------")
        for reason, count in sorted_reasons:
            print(f"{reason}: {count}")
        print(f"Total: {len(abandon_classifications)}")

        return sorted_reasons
    except Exception as e:
        logger.exception(f"Error printing abandonment classifications by reason: {e}")
        raise


if __name__ == "__main__":
    from lexter_copilot.core.database import get_assistant_table

    assistant_table = get_assistant_table()
    items, next_key = get_abandon_classifications(assistant_table)
    logger.info(f"Found {len(items)} abandonment classifications")

    all_items = get_all_abandon_classifications(assistant_table)
    logger.info(f"Found {len(all_items)} abandonment classifications")

    export_abandon_classifications(assistant_table)
