from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

import pandas as pd

from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import keys
from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1.schemas import SocialSecurityClassificationDB
from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import DATA_DIR
from lexter_copilot.crud import base


def insert_social_security_classification(assistant_table, social_security_classification: SocialSecurityClassificationDB) -> bool:
    """Inserts an social security classification into the database."""
    try:
        return base.insert_item(assistant_table, social_security_classification)
    except Exception as e:
        logger.exception(f"Error creating social security classification: {e}")
        raise


def get_social_security_classification(assistant_table, partner_id: str, claim_id: str) -> Optional[SocialSecurityClassificationDB]:
    """Retrieves an social security classification from the database."""
    try:
        response = assistant_table.get_item(Key=keys.social_security_classification_key(partner_id, claim_id))
        item = response.get("Item")

        if item:
            return SocialSecurityClassificationDB(**item)
        return None
    except Exception as e:
        logger.exception(f"Error retrieving social security classification: {e}")
        raise


def update_social_security_classification(assistant_table, partner_id: str, claim_id: str, update_data: dict) -> bool:
    """Updates an social security classification in the database."""
    try:
        base.update_item(assistant_table, update_data, **keys.social_security_classification_key(partner_id, claim_id))
        return True
    except Exception as e:
        logger.exception(f"Error updating social security classification: {e}")
        raise


def delete_social_security_classification(assistant_table, partner_id: str, claim_id: str) -> bool:
    """Deletes an social security classification from the database."""
    try:
        assistant_table.delete_item(Key=keys.social_security_classification_key(partner_id, claim_id))
        return True
    except Exception as e:
        logger.exception(f"Error deleting social security classification: {e}")
        raise


def get_all_social_security_classifications(assistant_table, legal_matter_type: Optional[str] = None) -> List[SocialSecurityClassificationDB]:
    """Gets all social security classifications from the database."""
    try:
        # Use the get_social_security_classifications function with pagination to retrieve all classifications
        all_items = []
        last_key = None

        # Continue fetching until we've retrieved all items
        while True:
            items, last_key = get_social_security_classifications(assistant_table, legal_matter_type=legal_matter_type, last_evaluated_key=last_key)
            all_items.extend(items)

            # Break if there are no more items to fetch
            if not last_key:
                break

        return all_items
    except Exception as e:
        logger.exception(f"Error retrieving all social security classifications: {e}")
        raise


def get_social_security_classifications(
    assistant_table,
    legal_matter_type: Optional[str] = None,
    limit: int = 100,
    last_evaluated_key: Optional[dict] = None,
) -> Tuple[List[SocialSecurityClassificationDB], Optional[dict]]:
    """Gets social security classifications by legal matter type using GSI1 with pagination."""
    try:
        query_params = {
            "IndexName": GSI1,
            "KeyConditionExpression": "#gsi1_pk = :gsi1_pk",
            "ExpressionAttributeNames": {"#gsi1_pk": GSI1_PK},
            "ExpressionAttributeValues": {":gsi1_pk": keys.social_security_classification_gsi1_pk()},
            "Limit": limit,
        }

        if legal_matter_type:
            query_params["KeyConditionExpression"] += " AND begins_with(#gsi1_sk, :legal_matter_type)"
            query_params["ExpressionAttributeNames"]["#gsi1_sk"] = GSI1_SK
            query_params["ExpressionAttributeValues"][":legal_matter_type"] = f"{legal_matter_type}#"

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = assistant_table.query(**query_params)

        items = [SocialSecurityClassificationDB(**item) for item in response.get("Items", [])]
        next_key = response.get("LastEvaluatedKey")

        return items, next_key
    except Exception as e:
        logger.exception(f"Error retrieving social security classifications: {e}")
        raise


def get_partner_social_security_classifications_by_partner(
    assistant_table,
    partner_id: str,
    limit: int = 100,
    last_evaluated_key: Optional[dict] = None,
) -> Tuple[List[SocialSecurityClassificationDB], Optional[dict]]:
    """Gets social security classifications for a partner with pagination."""
    try:
        pk = keys.social_security_classification_pk(partner_id)
        query_params = {
            "KeyConditionExpression": "#pk = :pk",
            "ExpressionAttributeNames": {"#pk": PK},
            "ExpressionAttributeValues": {":pk": pk},
            "Limit": limit,
        }

        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        response = assistant_table.query(**query_params)

        items = [SocialSecurityClassificationDB(**item) for item in response.get("Items", [])]
        next_key = response.get("LastEvaluatedKey")

        return items, next_key
    except Exception as e:
        logger.exception(f"Error retrieving all social security classifications for partner {partner_id}: {e}")
        raise


def export_social_security_classifications(assistant_table, output_fpath: Optional[Path] = None):
    """Exports social security classifications to a CSV file."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)

        ss_classifications = get_all_social_security_classifications(assistant_table)

        df = pd.DataFrame([item.model_dump() for item in ss_classifications])

        if output_fpath is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_fpath = DATA_DIR / f"social_security_classifications_{timestamp}.csv"

        df.to_csv(output_fpath, index=False)

        # Print counts by reason
        print_social_security_classifications_by_legal_matter_type(ss_classifications)

        return output_fpath
    except Exception as e:
        logger.exception(f"Error exporting social security classifications: {e}")
        raise


def print_social_security_classifications_by_legal_matter_type(
    social_security_classifications: List[SocialSecurityClassificationDB],
) -> List[Tuple[str, int]]:
    """Prints the count of social security classifications ordered by most common legal_matter_type."""
    try:
        # Extract reasons from all items
        legal_matter_types = [item.legal_matter_type for item in social_security_classifications if item.legal_matter_type]

        # Count occurrences of each reason
        legal_matter_types_counts = {}
        for legal_matter_type in legal_matter_types:
            legal_matter_types_counts[legal_matter_type] = legal_matter_types_counts.get(legal_matter_type, 0) + 1

        # Sort by count in descending order
        sorted_legal_matter_types = sorted(legal_matter_types_counts.items(), key=lambda x: x[1], reverse=True)

        # Print the results
        print("\nsocial security Classifications by legal matter type:")
        print("--------------------------------------")
        for legal_matter_type, count in sorted_legal_matter_types:
            print(f"{legal_matter_type}: {count}")
        print(f"Total: {len(social_security_classifications)}")

        return sorted_legal_matter_types
    except Exception as e:
        logger.exception(f"Error printing social security classifications by legal matter type: {e}")
        raise


if __name__ == "__main__":
    from lexter_copilot.core.database import get_assistant_table

    assistant_table = get_assistant_table()
    items, next_key = get_social_security_classifications(assistant_table)
    logger.info(f"Found {len(items)} social security classifications")

    all_items = get_all_social_security_classifications(assistant_table)
    logger.info(f"Found {len(all_items)} social security classifications")

    export_social_security_classifications(assistant_table)
