import random
from pathlib import Path
from typing import Dict, List, Optional, Union
from uuid import UUID

import yaml
from boto3.dynamodb.conditions import Key

from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.schemas.base import DynamoDBResponse, DynamoItem
from lexter_copilot.services.benefits.schemas import BenefitClassificationItem
from lexter_copilot.services.claim_configs import keys
from lexter_copilot.services.claim_configs.functions.analyze_conversation import ConversationAnalysisResult
from lexter_copilot.services.claim_configs.functions.classify_applicant_persona import ApplicantPersonaResult
from lexter_copilot.services.claim_configs.functions.classify_legal_context import LegalContextResult
from lexter_copilot.services.claim_configs.schemas import AssistantPersona, AudioConfig, ClaimConfigDB, StageStatus, VoiceConfig

# ClaimConfig Operations - GETs


def _apply_search_filter(items: List[Dict], search_term: str) -> List[Dict]:
    """Apply search filtering to items."""
    if not search_term:
        return items

    search_lower = search_term.lower()
    return [
        item
        for item in items
        if (
            item.get("claim_id", "").lower().find(search_lower) != -1
            or (item.get("current_agent_name") and item.get("current_agent_name", "").lower().find(search_lower) != -1)
        )
    ]


def _get_sort_value(item: Dict, sort_field: str):
    """Get sort value for an item based on sort field."""
    if sort_field == "created_at":
        return item.get("created_at", 0)
    elif sort_field == "claim_id":
        return item.get("claim_id", "")
    elif sort_field == "current_agent_name":
        return item.get("current_agent_name", "")
    elif sort_field == "prefers_audio":
        return item.get("prefers_audio", False)
    else:
        return item.get(sort_field, "")


def _apply_sorting(items: List[Dict], sort_field: Optional[str], sort_direction: Optional[str]) -> List[Dict]:
    """Apply sorting to items."""
    if not sort_field or not sort_direction:
        return items

    reverse_sort = sort_direction.lower() == "desc"
    items.sort(key=lambda item: _get_sort_value(item, sort_field), reverse=reverse_sort)
    return items


def _build_last_evaluated_key(last_item: Dict) -> DynamoItem:
    """Build LastEvaluatedKey from the last item."""
    return DynamoItem(pk=last_item.get(PK), sk=last_item.get(SK), gsi1_pk=last_item.get(GSI1_PK), gsi1_sk=last_item.get(GSI1_SK))


def _collect_items_with_pagination(
    table, query_params: Dict, limit: int, search_term: Optional[str] = None
) -> tuple[List[Dict], Optional[DynamoItem], int]:
    """Collect items using pagination until limit is reached."""
    all_items = []
    last_key = None
    total_scanned_count = 0

    while len(all_items) < limit:
        # Set page size, but not larger than remaining items needed
        page_limit = min(100, limit - len(all_items))
        query_params["Limit"] = page_limit

        response = table.query(**query_params)
        items = response.get("Items", [])

        # Apply search filtering
        items = _apply_search_filter(items, search_term or "")

        # Check if adding these items would exceed our limit
        if len(all_items) + len(items) > limit:
            # Only take the items we need to reach the limit
            items_needed = limit - len(all_items)
            items = items[:items_needed]
            all_items.extend(items)

            # Build LastEvaluatedKey from the last item we're actually returning
            if items:
                last_key = _build_last_evaluated_key(items[-1])
            break
        else:
            all_items.extend(items)

        # Track scanned count
        total_scanned_count += response.get("ScannedCount", 0)

        # Get LastEvaluatedKey from response, but only use it if it's a Dict
        # (we'll convert it to DynamoItem if needed)
        response_last_key = response.get("LastEvaluatedKey")
        if not response_last_key:
            # No more items available
            break

        # Set up for next iteration
        query_params["ExclusiveStartKey"] = response_last_key

    return all_items, last_key, total_scanned_count


def get_claim_configs(
    table,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    fields_to_filter: Optional[List[str]] = None,
    search_term: Optional[str] = None,
    sort_field: Optional[str] = None,
    sort_direction: Optional[str] = None,
) -> DynamoDBResponse:
    """Get claim configs with pagination using GSI1, continues iterating until limit is reached."""
    # Build query parameters
    query_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.claim_config_gsi1_pk()),
        "FilterExpression": Key(PK).eq(keys.claim_config_new_pk()),  # Only get new method items
        "ScanIndexForward": False,  # Most recent first
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    if fields_to_filter:
        projection_expression, expr_names = base.prepare_projection_expression_names(fields_to_filter)
        query_params["ProjectionExpression"] = projection_expression
        query_params["ExpressionAttributeNames"] = expr_names

    # Collect items with pagination
    all_items, last_key, total_scanned_count = _collect_items_with_pagination(table, query_params, limit, search_term)

    # Apply sorting
    all_items = _apply_sorting(all_items, sort_field, sort_direction)

    return DynamoDBResponse(
        Items=all_items,
        Count=len(all_items),
        ScannedCount=total_scanned_count if total_scanned_count > 0 else len(all_items),
        LastEvaluatedKey=last_key.model_dump() if len(all_items) == limit and last_key else None,
    )


def get_claim_configs_by_partner(
    table,
    partner_id: str,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    fields_to_filter: Optional[List[str]] = None,
    search_term: Optional[str] = None,
    sort_field: Optional[str] = None,
    sort_direction: Optional[str] = None,
) -> DynamoDBResponse:
    """Get all claim configs for a partner with pagination, search, and sorting using new key structure."""
    # Build query parameters using GSI1 with new key structure
    query_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.claim_config_gsi1_pk()),
        "FilterExpression": Key(PK).eq(keys.claim_config_new_pk()) & Key("partner_id").eq(partner_id),  # Only get new method items for this partner
        "ScanIndexForward": False,  # Most recent first
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    if fields_to_filter:
        projection_expression, expr_names = base.prepare_projection_expression_names(fields_to_filter)
        query_params["ProjectionExpression"] = projection_expression
        query_params["ExpressionAttributeNames"] = expr_names

    # Collect items with pagination
    all_items, last_key, total_scanned_count = _collect_items_with_pagination(table, query_params, limit, search_term)

    # Apply sorting
    all_items = _apply_sorting(all_items, sort_field, sort_direction)

    return DynamoDBResponse(
        Items=all_items,
        Count=len(all_items),
        ScannedCount=total_scanned_count if total_scanned_count > 0 else len(all_items),
        LastEvaluatedKey=last_key.model_dump() if len(all_items) == limit and last_key else None,
    )


def get_all_claim_configs(
    table,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    fields_to_filter: Optional[List[str]] = None,
    search_term: Optional[str] = None,
    sort_field: Optional[str] = None,
    sort_direction: Optional[str] = None,
) -> DynamoDBResponse:
    """Get all claim configs chronologically with pagination."""
    return get_claim_configs(
        table=table,
        limit=limit,
        last_evaluated_key=last_evaluated_key,
        fields_to_filter=fields_to_filter,
        search_term=search_term,
        sort_field=sort_field,
        sort_direction=sort_direction,
    )


def get_claim_config(table, claim_id: Union[str, UUID], partner_id: str = "ANY_PARTNER_ID") -> Optional[ClaimConfigDB]:
    """Get a specific claim config by partner_id and claim_id with fallback to new keys."""
    try:
        # First try with new keys (claim_id only)
        response = table.get_item(Key=keys.claim_config_key_new(claim_id))
        item = response.get("Item")

        if item:
            return ClaimConfigDB(**item)

        # Fallback to old keys if not found
        response = table.get_item(Key=keys.claim_config_key(partner_id, claim_id))
        item = response.get("Item")

        if item:
            return ClaimConfigDB(**item)
        return None
    except Exception as e:
        logger.exception(f"Error retrieving claim config: {e}")
        raise


def get_or_create_claim_config(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
) -> ClaimConfigDB:
    """Get existing claim config or create a new one using new keys."""
    claim_config = get_claim_config(table, claim_id, partner_id=partner_id)
    if claim_config:
        logger.debug(f"Claim config found for {claim_id}")
        return claim_config

    logger.warning("Claim config not found for the claim.")

    # Get a random persona from available personas
    available_personas = get_available_assistant_personas()
    random_persona = random.choice(available_personas) if available_personas else DEFAULT_ASSISTANT_PERSONA

    claim_config = ClaimConfigDB(partner_id=partner_id, claim_id=claim_id, assistant_persona=random_persona)
    insert_claim_config(table, claim_config)
    return claim_config


# ClaimConfig Operations - POSTs


def insert_claim_config(table, claim_config: ClaimConfigDB) -> dict:
    """Insert a claim config into the database using new keys."""
    try:
        return base.insert_item(table, claim_config)
    except Exception as e:
        logger.exception(f"Error creating claim config: {e}")
        raise


# ClaimConfig Operations - PUTs


def update_claim_config(table, partner_id: str, claim_id: Union[str, UUID], update_data: dict) -> bool:
    """Update a claim config in the database with fallback to old keys."""
    try:
        # First check if the claim config exists with new keys
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Try to update with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # If new keys fail, try with old keys as fallback
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config: {e}")
        raise


def update_claim_config_dynamic_status(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    stage_status: StageStatus,
) -> bool:
    """Update the dynamic status for a specific stage in the claim config."""
    try:
        # First check if the claim config exists
        claim_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not claim_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Try to directly update the specific stage in the map
        update_expr = "SET dynamic_status_by_stage.#stage = :status"
        expr_attr_names = {"#stage": stage_status.stage}
        expr_attr_values = {":status": stage_status.model_dump()}

        try:
            # Try with new keys first
            table.update_item(
                Key=keys.claim_config_key_new(claim_id),
                UpdateExpression=update_expr,
                ExpressionAttributeNames=expr_attr_names,
                ExpressionAttributeValues=expr_attr_values,
                ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
            )
            return True
        except Exception as e:
            # If update fails due to missing map, handle it
            if "ValidationException" in str(e) and "document path provided in the update expression is invalid" in str(e):
                # The model validator in ClaimConfigDB will ensure dynamic_status_by_stage
                # is populated if dynamic_status exists
                if not claim_config.dynamic_status_by_stage:
                    claim_config.dynamic_status_by_stage = {}

                # Update with the new stage status
                claim_config.dynamic_status_by_stage[stage_status.stage] = stage_status

                # Update the entire dynamic_status_by_stage field
                update_expr = "SET dynamic_status_by_stage = :map"
                expr_attr_values = {":map": {k: v.model_dump() for k, v in claim_config.dynamic_status_by_stage.items()}}

                table.update_item(
                    Key=keys.claim_config_key_new(claim_id),
                    UpdateExpression=update_expr,
                    ExpressionAttributeValues=expr_attr_values,
                    ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
                )
                return True
            else:
                # Try with old keys as fallback
                try:
                    table.update_item(
                        Key=keys.claim_config_key(partner_id, claim_id),
                        UpdateExpression=update_expr,
                        ExpressionAttributeNames=expr_attr_names,
                        ExpressionAttributeValues=expr_attr_values,
                        ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
                    )
                    return True
                except Exception as e2:
                    if "ValidationException" in str(e2) and "document path provided in the update expression is invalid" in str(e2):
                        table.update_item(
                            Key=keys.claim_config_key(partner_id, claim_id),
                            UpdateExpression="SET dynamic_status_by_stage = :map",
                            ExpressionAttributeValues=expr_attr_values,
                            ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
                        )
                        return True
                    else:
                        raise e2
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config dynamic status: {e}")
        raise


def update_claim_config_current_agent(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    current_agent_name: str,
) -> bool:
    """Update the current agent name for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        update_data = {"current_agent_name": current_agent_name}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config current agent: {e}")
        raise


def update_claim_config_prefers_audio(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    prefers_audio: bool,
) -> bool:
    """Update the prefers_audio setting for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        update_data = {"prefers_audio": prefers_audio}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config prefers audio: {e}")
        raise


def update_claim_config_voice_config(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    voice_config_data: dict,
) -> bool:
    """Update the voice configuration for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Get existing voice config or create default
        current_voice_config = existing_config.voice_config or VoiceConfig.model_validate({})

        # Update voice config with new data
        if "language_code" in voice_config_data:
            current_voice_config.language_code = voice_config_data["language_code"]
        if "name" in voice_config_data:
            current_voice_config.name = voice_config_data["name"]

        # Update the entire voice_config field
        update_data = {"voice_config": current_voice_config.model_dump(by_alias=True)}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config voice config: {e}")
        raise


def update_claim_config_audio_config(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    audio_config_data: dict,
) -> bool:
    """Update the audio configuration for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Get existing audio config or create default
        current_audio_config = existing_config.audio_config or AudioConfig.model_validate({})

        # Update audio config with new data
        if "audio_encoding" in audio_config_data:
            current_audio_config.audio_encoding = audio_config_data["audio_encoding"]
        if "effects_profile_id" in audio_config_data:
            current_audio_config.effects_profile_id = audio_config_data["effects_profile_id"]

        # Update the entire audio_config field
        update_data = {"audio_config": current_audio_config.model_dump(by_alias=True)}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config audio config: {e}")
        raise


def update_claim_config_benefits(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    benefit_classifications: List[BenefitClassificationItem],
) -> bool:
    """Update the benefits list for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Convert benefits to dict format for DynamoDB storage
        benefits_data = [bc.model_dump() for bc in benefit_classifications]
        update_data = {"benefit_classifications": benefits_data}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config benefits: {e}")
        raise


def update_claim_config_conversation_analysis(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    conversation_analysis: ConversationAnalysisResult,
) -> bool:
    """Update the conversation analysis for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Store the entire conversation analysis object
        update_data = {"conversation_analysis": conversation_analysis.model_dump(exclude_none=True)}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config conversation analysis: {e}")
        raise


def update_claim_config_legal_context(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    legal_context: LegalContextResult,
) -> bool:
    """Update the legal context classification for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Store the entire legal context classification object
        update_data = {"legal_context_classification": legal_context.model_dump(exclude_none=True)}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config legal context: {e}")
        raise


def update_claim_config_applicant_persona(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    applicant_persona: ApplicantPersonaResult,
) -> bool:
    """Update the applicant persona classification for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Store the entire applicant persona classification object
        update_data = {"applicant_persona_classification": applicant_persona.model_dump(exclude_none=True)}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config applicant persona: {e}")
        raise


# ClaimConfig Operations - DELETEs


def delete_claim_config(table, partner_id: str, claim_id: Union[str, UUID]) -> bool:
    """Delete a claim config from the database with fallback to old keys."""
    try:
        # Try to delete with new keys first
        try:
            table.delete_item(Key=keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Delete with new keys failed, trying old keys: {e}")
            table.delete_item(Key=keys.claim_config_key(partner_id, claim_id))
            return True
    except Exception as e:
        logger.exception(f"Error deleting claim config: {e}")
        raise


# Assistant Persona Operations


PERSONAS_DIR = Path(__file__).parent / "assets" / "personas"
DEFAULT_ASSISTANT_PERSONA = "camila_acolhedora"


def load_assistant_persona(persona_id: str) -> Optional[AssistantPersona]:
    """
    Load an assistant persona configuration from YAML file.

    Args:
        persona_id: The ID of the persona to load (e.g., 'camila_acolhedora')

    Returns:
        AssistantPersona configuration object or None if not found
    """
    persona_file = PERSONAS_DIR / f"{persona_id}.yml"

    if not persona_file.exists():
        logger.warning(f"Assistant persona file not found: {persona_file}")
        return None

    try:
        with open(persona_file, "r", encoding="utf-8") as f:
            persona_data = yaml.safe_load(f)
        return AssistantPersona.model_validate(persona_data)
    except Exception as e:
        logger.error(f"Error loading assistant persona file {persona_file}: {e}")
        return None


def get_available_assistant_personas() -> List[str]:
    """
    Get list of available assistant persona IDs.

    Returns:
        List of persona IDs
    """
    if not PERSONAS_DIR.exists():
        return []

    personas = []
    for file_path in PERSONAS_DIR.glob("*.yml"):
        personas.append(file_path.stem)

    return sorted(personas)


def update_claim_config_assistant_persona(
    table,
    partner_id: str,
    claim_id: Union[str, UUID],
    assistant_persona: str,
) -> bool:
    """Update the assistant persona for a claim config."""
    try:
        # First check if the claim config exists
        existing_config = get_claim_config(table, claim_id, partner_id=partner_id)
        if not existing_config:
            raise ValueError(f"Claim config not found for claim_id: {claim_id}")

        # Validate persona exists
        persona_data = load_assistant_persona(assistant_persona)
        if not persona_data:
            raise ValueError(f"Invalid assistant persona ID: {assistant_persona}")

        update_data = {"assistant_persona": assistant_persona}

        # Try with new keys first
        try:
            base.update_item(table, update_data, **keys.claim_config_key_new(claim_id))
            return True
        except Exception as e:
            # Fallback to old keys
            logger.warning(f"Update with new keys failed, trying old keys: {e}")
            base.update_item(table, update_data, **keys.claim_config_key(partner_id, claim_id))
            return True
    except ValueError:
        # Re-raise ValueError without logging as exception
        raise
    except Exception as e:
        logger.exception(f"Error updating claim config assistant persona: {e}")
        raise


if __name__ == "__main__":
    from lexter_copilot.core.database import get_assistant_table
    from lexter_copilot.external_services.clients import laas_client

    claim_id = "68815eecccad8334e9757a70"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Get assistant table
    table = get_assistant_table()

    # Get claim config
    claim_config = get_claim_config(table, claim_id, partner_id=partner_id)
    print(claim_config)
