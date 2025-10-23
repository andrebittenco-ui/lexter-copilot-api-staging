from datetime import datetime
from typing import List, Optional

from boto3.dynamodb.conditions import Key

from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.schemas import qa as qa_schemas
from lexter_copilot.schemas import qa_keys


def get_chat_classifications(
    qa_table,
    company_id: Optional[str] = None,
) -> List[qa_schemas.ChatClassificationDB]:
    """Get all chat classifications, with optional filtering by company ID."""
    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(qa_keys.chat_classification_gsi1_pk()),
    }

    if company_id:
        params["KeyConditionExpression"] = params["KeyConditionExpression"] & Key(GSI1_SK).begins_with(f"{company_id}#")

    classifications = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(classifications)} chat classifications for company_id={company_id}")

    return [qa_schemas.ChatClassificationDB(**classification) for classification in classifications]


def get_chat_classifications_by_ids(
    qa_table,
    chat_ids: List[str],
) -> List[qa_schemas.ChatClassificationDB]:
    """Get multiple chat classifications by their chat IDs.

    Args:
        qa_table: DynamoDB table
        chat_ids: List of chat IDs to retrieve classifications for

    Returns:
        List of chat classifications
    """
    if not chat_ids:
        return []

    # DynamoDB batch get has a limit of 100 items per request
    batch_size = 100
    all_items = []

    for i in range(0, len(chat_ids), batch_size):
        batch_ids = chat_ids[i : i + batch_size]
        keys_to_get = [qa_keys.chat_classification_key(chat_id) for chat_id in batch_ids]

        request_items = {qa_table.name: {"Keys": keys_to_get}}
        response = qa_table.meta.client.batch_get_item(RequestItems=request_items)

        if qa_table.name in response.get("Responses", {}):
            all_items.extend(response["Responses"][qa_table.name])

    logger.info(f"Retrieved {len(all_items)} chat classifications")
    return [qa_schemas.ChatClassificationDB(**item) for item in all_items]


def get_chat_classification(
    qa_table,
    chat_id: str,
) -> Optional[qa_schemas.ChatClassificationDB]:
    """Get a specific chat classification by chat_id."""
    try:
        key = qa_keys.chat_classification_key(chat_id)
        result = qa_table.get_item(Key=key).get("Item")

        if result:
            logger.info(f"Retrieved chat classification for chat {chat_id}")
            return qa_schemas.ChatClassificationDB(**result)
        else:
            logger.warning(f"No chat classification found for chat {chat_id}")
            return None

    except Exception as e:
        logger.error(f"Failed to get chat classification for {chat_id}: {str(e)}")
        raise


def insert_chat_classification(qa_table, classification: qa_schemas.ChatClassificationDB) -> None:
    """Insert a new chat classification into DynamoDB."""
    try:
        classification_dict = classification.model_dump(include=qa_schemas.ChatClassificationDB.model_fields.keys())
        classification_ = qa_schemas.ChatClassificationDB(**classification_dict)
        base.insert_item(qa_table, classification_)
        logger.info(f"Successfully inserted chat classification for chat {classification.chat_id}")
    except Exception as e:
        logger.error(f"Failed to insert chat classification for chat {classification.chat_id}: {str(e)}")
        raise


def delete_chat_classification(
    qa_table,
    chat_id: str,
) -> None:
    """Delete a chat classification."""
    try:
        key = qa_keys.chat_classification_key(chat_id)
        qa_table.delete_item(Key=key)
        logger.info(f"Successfully deleted chat classification for chat {chat_id}")
    except Exception as e:
        logger.error(f"Failed to delete chat classification for chat {chat_id}: {str(e)}")
        raise


# Classification Field Operations


def get_classification_fields(
    qa_table,
    company_id: Optional[str] = None,
) -> List[qa_schemas.ClassificationFieldDB]:
    """Get all classification fields, with optional filtering by company ID."""
    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(qa_keys.classification_field_gsi1_pk()),
    }

    if company_id:
        params["KeyConditionExpression"] = params["KeyConditionExpression"] & Key(GSI1_SK).begins_with(f"{company_id}#")

    fields = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(fields)} classification fields for company_id={company_id}")

    return [qa_schemas.ClassificationFieldDB(**field) for field in fields]


def get_classification_field(
    qa_table,
    field_id: str,
) -> Optional[qa_schemas.ClassificationFieldDB]:
    """Get a specific classification field by field_id."""
    try:
        key = qa_keys.classification_field_key(field_id)
        result = qa_table.get_item(Key=key).get("Item")

        if result:
            logger.info(f"Retrieved classification field {field_id}")
            return qa_schemas.ClassificationFieldDB(**result)
        else:
            logger.warning(f"No classification field found for {field_id}")
            return None

    except Exception as e:
        logger.error(f"Failed to get classification field {field_id}: {str(e)}")
        raise


def insert_classification_field(qa_table, field: qa_schemas.ClassificationFieldDB) -> None:
    """Insert a new classification field into DynamoDB."""
    try:
        field_dict = field.model_dump(include=qa_schemas.ClassificationFieldDB.model_fields.keys())
        field_ = qa_schemas.ClassificationFieldDB(**field_dict)
        base.insert_item(qa_table, field_)
        logger.info(f"Successfully inserted classification field {field.field_id}")
    except Exception as e:
        logger.error(f"Failed to insert classification field {field.field_id}: {str(e)}")
        raise


def update_classification_field(
    qa_table,
    field_id: str,
    update_fields: Optional[dict] = None,
) -> Optional[dict]:
    """Update a classification field by ID.

    Returns updated field values dict or None.
    """
    try:
        # Get the key for the update operation
        key = qa_keys.classification_field_key(field_id)

        # Perform the update
        result = base.update_item(qa_table, update_fields, key[PK], key[SK])

        logger.info(f"Successfully updated classification field {field_id}")
        return result

    except Exception as e:
        logger.error(f"Failed to update classification field {field_id}: {str(e)}")
        raise


def delete_classification_field(qa_table, field_id: str) -> None:
    """Delete a classification field if it has no associated values."""
    try:
        # Check if field has any values
        values = get_field_values_by_field(qa_table, field_id)
        if values:
            raise ValueError(f"Cannot delete field {field_id} - it has {len(values)} associated values")

        key = qa_keys.classification_field_key(field_id)
        qa_table.delete_item(Key=key)
        logger.info(f"Successfully deleted classification field {field_id}")
    except Exception as e:
        logger.error(f"Failed to delete classification field {field_id}: {str(e)}")
        raise


# Chat Field Value Operations


def get_chat_field_value(
    qa_table,
    chat_id: str,
    field_id: str,
) -> Optional[qa_schemas.ChatFieldValueDB]:
    """Get a specific field value for a chat.

    Args:
        qa_table: DynamoDB table
        chat_id: ID of the chat
        field_id: ID of the field

    Returns:
        ChatFieldValueDB object if found, None otherwise
    """
    try:
        key = qa_keys.chat_field_value_key(chat_id, field_id)
        result = qa_table.get_item(Key=key).get("Item")

        if result:
            return qa_schemas.ChatFieldValueDB(**result)
        return None

    except Exception as e:
        logger.error(f"Failed to get field value for chat {chat_id}, field {field_id}: {str(e)}")
        return None


def get_chat_field_values(
    qa_table,
    chat_id: str,
) -> List[qa_schemas.ChatFieldValueDB]:
    """Get all field values for a specific chat."""
    params = {"KeyConditionExpression": Key(PK).eq(qa_keys.chat_field_value_pk(chat_id)) & Key(SK).begins_with("FIELD#")}

    values = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(values)} field values for chat {chat_id}")

    return [qa_schemas.ChatFieldValueDB(**value) for value in values]


def get_field_values_by_field(
    qa_table,
    field_id: str,
    company_id: Optional[str] = None,
) -> List[qa_schemas.ChatFieldValueDB]:
    """Get all values for a specific field, optionally filtered by company."""
    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(qa_keys.chat_field_value_gsi1_pk(field_id)),
    }

    if company_id:
        params["KeyConditionExpression"] = params["KeyConditionExpression"] & Key(GSI1_SK).begins_with(f"{company_id}#")

    values = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(values)} values for field {field_id}")

    return [qa_schemas.ChatFieldValueDB(**value) for value in values]


def insert_chat_field_value(qa_table, value: qa_schemas.ChatFieldValueDB) -> None:
    """Insert a new chat field value into DynamoDB."""
    try:
        value_dict = value.model_dump(include=qa_schemas.ChatFieldValueDB.model_fields.keys())
        value_ = qa_schemas.ChatFieldValueDB(**value_dict)
        base.insert_item(qa_table, value_)
        logger.info(f"Successfully inserted field value for chat {value.chat_id}, field {value.field_id}")
    except Exception as e:
        logger.error(f"Failed to insert field value for chat {value.chat_id}, field {value.field_id}: {str(e)}")
        raise


def delete_chat_field_value(qa_table, chat_id: str, field_id: str) -> None:
    """Delete a chat field value."""
    try:
        key = qa_keys.chat_field_value_key(chat_id, field_id)
        qa_table.delete_item(Key=key)
        logger.info(f"Successfully deleted field value for chat {chat_id}, field {field_id}")
    except Exception as e:
        logger.error(f"Failed to delete field value for chat {chat_id}, field {field_id}: {str(e)}")
        raise


# Tag Definition Operations


def get_tag_definition_by_id(qa_table, tag_id: str) -> Optional[qa_schemas.TagDefinitionDB]:
    """Get a tag definition by tag ID."""
    try:
        params = {"IndexName": GSI1, "KeyConditionExpression": Key(GSI1_PK).eq("TAG_DEF") & Key(GSI1_SK).eq(tag_id)}
        response = qa_table.query(**params)
        if not response.get("Items"):
            return None
        return qa_schemas.TagDefinitionDB(**response["Items"][0])
    except Exception as e:
        logger.error(f"Failed to get tag definition for tag ID {tag_id}: {str(e)}")
        raise


def get_tag_definition_by_name(qa_table, company_id: str, tag_name: str) -> Optional[qa_schemas.TagDefinitionDB]:
    """Get a tag definition by company ID and tag name."""
    try:
        key = qa_keys.tag_definition_key(company_id, tag_name)
        response = qa_table.get_item(Key=key)
        if "Item" not in response:
            return None
        return qa_schemas.TagDefinitionDB(**response["Item"])
    except Exception as e:
        logger.error(f"Failed to get tag definition for company {company_id}, tag {tag_name}: {str(e)}")
        raise


def get_company_tags(qa_table, company_id: str) -> List[qa_schemas.TagDefinitionDB]:
    """Get all tags for a company."""
    params = {"KeyConditionExpression": Key(PK).eq(qa_keys.tag_definition_pk(company_id))}

    tags = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(tags)} tags for company {company_id}")

    return [qa_schemas.TagDefinitionDB(**tag) for tag in tags]


def insert_tag_definition(qa_table, tag: qa_schemas.TagDefinitionDB) -> None:
    """Insert a new tag definition into DynamoDB."""
    try:
        tag_dict = tag.model_dump(include=qa_schemas.TagDefinitionDB.model_fields.keys())
        tag_ = qa_schemas.TagDefinitionDB(**tag_dict)
        base.insert_item(qa_table, tag_)
        logger.info(f"Successfully inserted tag {tag.tag_name} for company {tag.company_id}")
    except Exception as e:
        logger.error(f"Failed to insert tag {tag.tag_name} for company {tag.company_id}: {str(e)}")
        raise


def update_tag_definition(
    qa_table,
    tag_id: str,
    update_fields: Optional[dict] = None,
) -> Optional[dict]:
    """Updates a tag definition by tag ID. Returns updated values or None."""
    try:
        # Get existing tag
        tag = get_tag_definition_by_id(qa_table, tag_id)
        if not tag:
            raise ValueError(f"Tag {tag_id} not found")

        if update_fields:
            update_fields["updated_at"] = datetime.now().isoformat()

            if "tag_name" in update_fields:
                # Create new tag with updated name
                new_tag_dict = tag.model_dump(exclude={PK, SK, GSI1_PK, GSI1_SK})
                new_tag_dict.update(update_fields)
                new_tag_dict = qa_schemas.TagDefinitionDB(**new_tag_dict).model_dump()

                qa_table.put_item(Item=new_tag_dict)
                qa_table.delete_item(Key={PK: tag.pk, SK: tag.sk})
                return new_tag_dict
            else:
                # Normal update
                result = base.update_item(qa_table, update_fields, tag.pk, tag.sk)
                logger.info(f"Successfully updated tag {tag_id}")
                return result
        else:
            # No updates, just return current tag
            return tag.model_dump()

    except Exception as e:
        logger.error(f"Failed to update tag {tag_id}: {str(e)}")
        raise


def delete_tag_definition(qa_table, company_id: str, tag_name: str) -> None:
    """Delete a tag definition if it has no associated chat or ticket tags."""
    try:
        # First get the tag to get its ID
        tag = get_tag_definition_by_name(qa_table, company_id, tag_name)
        if not tag:
            raise ValueError(f"Tag {tag_name} not found for company {company_id}")

        # Check if any chats are using this tag
        tag_id = tag.tag_id
        chats_with_tag = get_chats_by_tag(qa_table, tag_id, company_id)
        tickets_with_tag = get_tickets_by_tag(qa_table, tag_id, company_id)

        if chats_with_tag or tickets_with_tag:
            total_uses = len(chats_with_tag) + len(tickets_with_tag)
            raise ValueError(
                f"Cannot delete tag {tag_name} as it is being used by {total_uses} items ({len(chats_with_tag)} chats, {len(tickets_with_tag)} tickets)"
            )

        # If no chats or tickets are using it, delete the tag
        key = qa_keys.tag_definition_key(company_id, tag_name)
        qa_table.delete_item(Key=key)
        logger.info(f"Successfully deleted tag {tag_name} for company {company_id}")
    except ValueError as e:
        logger.error(str(e))
        raise
    except Exception as e:
        logger.error(f"Failed to delete tag {tag_name} for company {company_id}: {str(e)}")
        raise


# Chat Tag Operations


def get_chat_tags(qa_table, chat_id: str) -> List[qa_schemas.ChatTagDB]:
    """Get all tags for a specific chat."""
    params = {"KeyConditionExpression": Key(PK).eq(qa_keys.chat_tag_pk(chat_id)) & Key(SK).begins_with("TAG_DEF#")}

    tags = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(tags)} tags for chat {chat_id}")

    return [qa_schemas.ChatTagDB(**tag) for tag in tags]


def get_chats_by_tag(qa_table, tag_id: str, company_id: Optional[str] = None) -> List[qa_schemas.ChatTagDB]:
    """Get all chats with a specific tag, optionally filtered by company."""
    params = {"IndexName": GSI1, "KeyConditionExpression": Key(GSI1_PK).eq(qa_keys.chat_tag_gsi1_pk(tag_id))}

    if company_id:
        params["KeyConditionExpression"] = params["KeyConditionExpression"] & Key(GSI1_SK).begins_with(f"{company_id}#")

    tags = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(tags)} chats for tag {tag_id}")

    return [qa_schemas.ChatTagDB(**tag) for tag in tags]


def insert_chat_tag(qa_table, tag: qa_schemas.ChatTagDB) -> None:
    """Insert a new chat tag into DynamoDB."""
    try:
        tag_dict = tag.model_dump(include=qa_schemas.ChatTagDB.model_fields.keys())
        tag_ = qa_schemas.ChatTagDB(**tag_dict)
        base.insert_item(qa_table, tag_)
        logger.info(f"Successfully inserted tag {tag.tag_id} for chat {tag.chat_id}")
    except Exception as e:
        logger.error(f"Failed to insert tag {tag.tag_id} for chat {tag.chat_id}: {str(e)}")
        raise


def delete_chat_tag(qa_table, chat_id: str, tag_id: str) -> None:
    """Delete a chat tag."""
    try:
        key = qa_keys.chat_tag_key(chat_id, tag_id)
        qa_table.delete_item(Key=key)
        logger.info(f"Successfully deleted tag {tag_id} from chat {chat_id}")
    except Exception as e:
        logger.error(f"Failed to delete tag {tag_id} from chat {chat_id}: {str(e)}")
        raise


# Ticket Tag Operations


def get_ticket_tags(qa_table, ticket_id: str) -> List[qa_schemas.TicketTagDB]:
    """Get all tags for a specific ticket."""
    params = {"KeyConditionExpression": Key(PK).eq(qa_keys.ticket_tag_pk(ticket_id)) & Key(SK).begins_with("TAG_DEF#")}

    ticket_tags = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(ticket_tags)} tags for ticket {ticket_id}")

    return [qa_schemas.TicketTagDB(**ticket_tag) for ticket_tag in ticket_tags]


def get_tickets_by_tag(qa_table, tag_id: str, company_id: Optional[str] = None) -> List[qa_schemas.TicketTagDB]:
    """Get all tickets with a specific tag, optionally filtered by company."""
    params = {"IndexName": GSI1, "KeyConditionExpression": Key(GSI1_PK).eq(qa_keys.ticket_tag_gsi1_pk(tag_id))}

    if company_id:
        params["KeyConditionExpression"] = params["KeyConditionExpression"] & Key(GSI1_SK).begins_with(f"{company_id}#")

    ticket_tags = base.query_all(qa_table, params)
    logger.info(f"Retrieved {len(ticket_tags)} tickets for tag {tag_id}")

    return [qa_schemas.TicketTagDB(**ticket_tag) for ticket_tag in ticket_tags]


def get_ticket_tag(qa_table, ticket_id: str, tag_id: str) -> Optional[qa_schemas.TicketTagDB]:
    """Get a specific tag for a ticket."""
    try:
        key = qa_keys.ticket_tag_key(ticket_id, tag_id)
        response = qa_table.get_item(Key=key)
        if "Item" not in response:
            return None
        return qa_schemas.TicketTagDB(**response["Item"])
    except Exception as e:
        logger.error(f"Failed to get tag {tag_id} for ticket {ticket_id}: {str(e)}")
        raise


def insert_ticket_tag(qa_table, ticket_tag: qa_schemas.TicketTagDB) -> None:
    """Insert a new ticket tag into DynamoDB."""
    try:
        ticket_tag_dict = ticket_tag.model_dump(include=qa_schemas.TicketTagDB.model_fields.keys())
        ticket_tag_ = qa_schemas.TicketTagDB(**ticket_tag_dict)
        base.insert_item(qa_table, ticket_tag_)
        logger.info(f"Successfully inserted tag {ticket_tag.tag_id} for ticket {ticket_tag.ticket_id}")
    except Exception as e:
        logger.error(f"Failed to insert tag {ticket_tag.tag_id} for ticket {ticket_tag.ticket_id}: {str(e)}")
        raise


def update_ticket_tag(qa_table, ticket_tag: qa_schemas.TicketTagDB) -> None:
    """Update an existing ticket tag in DynamoDB."""
    try:
        ticket_tag_dict = ticket_tag.model_dump(exclude_none=True)
        resp = qa_table.put_item(Item=ticket_tag_dict)
        if resp["ResponseMetadata"]["HTTPStatusCode"] != 200:
            raise Exception("Failed to update ticket tag")
        logger.info(f"Successfully updated tag {ticket_tag.tag_id} for ticket {ticket_tag.ticket_id}")
    except Exception as e:
        logger.error(f"Failed to update tag {ticket_tag.tag_id} for ticket {ticket_tag.ticket_id}: {str(e)}")
        raise


def delete_ticket_tag(qa_table, ticket_id: str, tag_id: str) -> None:
    """Delete a ticket tag."""
    try:
        key = qa_keys.ticket_tag_key(ticket_id, tag_id)
        qa_table.delete_item(Key=key)
        logger.info(f"Successfully deleted tag {tag_id} from ticket {ticket_id}")
    except Exception as e:
        logger.error(f"Failed to delete tag {tag_id} from ticket {ticket_id}: {str(e)}")
        raise


if __name__ == "__main__":
    from lexter_copilot.core.database import get_qa_table
    from lexter_copilot.schemas.qa import TagDefinitionDB, TicketTagDB

    qa_table = get_qa_table()

    # Set test IDs
    test_tag_id = "ebee5e39-1db9-4a59-9b12-a1c490a7597a"
    test_company_id = "lexter"
    test_ticket_id = "01JKDPETHREZ6TBWVCPRVCP3A8"
    test_tagger_id = "test_tagger"
    test_tag_name = "Test Tag"

    ticket_tag = get_ticket_tag(qa_table, test_ticket_id, test_tag_id)
    ticket_tag.dict()
    logger.info(f"Retrieved ticket tag: {ticket_tag}")

    # Create test tag definition
    tag_def = TagDefinitionDB(tag_id=test_tag_id, tag_name=test_tag_name, company_id=test_company_id, description="A test tag")
    insert_tag_definition(qa_table, tag_def)
    logger.info(f"Inserted tag definition with id: {tag_def.tag_id}")

    # Get created tag definition
    tag_def = get_tag_definition_by_id(qa_table, tag_def.tag_id)
    assert tag_def is not None
    logger.info(f"Retrieved tag definition with id: {tag_def.tag_id}")

    # Add ticket tag
    ticket_tag = TicketTagDB(ticket_id=test_ticket_id, tag_id=tag_def.tag_id, company_id=tag_def.company_id, tagger_id=test_tagger_id)
    insert_ticket_tag(qa_table, ticket_tag)
    logger.info(f"Inserted tag for ticket {ticket_tag.ticket_id}, tag {ticket_tag.tag_id}")

    # Get ticket tags
    ticket_tags = get_ticket_tags(qa_table, test_ticket_id)
    logger.info(f"Retrieved {len(ticket_tags)} tags for ticket {test_ticket_id}")

    # Try delete tag definition (should fail due to existing ticket tag)
    try:
        delete_tag_definition(qa_table, tag_def.company_id, tag_def.tag_name)
        logger.error("Tag definition deletion should have failed!")
    except Exception as e:
        logger.info(f"Expected error when trying to delete tag {tag_def.tag_id} with ticket tags: {str(e)}")

    # Delete ticket tag
    delete_ticket_tag(qa_table, test_ticket_id, tag_def.tag_id)
    logger.info(f"Deleted ticket tag for ticket {test_ticket_id}, tag {tag_def.tag_id}")

    # Verify ticket tag was deleted
    ticket_tags = get_ticket_tags(qa_table, test_ticket_id)
    assert len(ticket_tags) == 0
    logger.info(f"Found {len(ticket_tags)} tags after deletion for ticket {test_ticket_id}")

    # Now delete tag definition (should succeed)
    delete_tag_definition(qa_table, tag_def.company_id, tag_def.tag_name)
    logger.info(f"Successfully deleted tag definition {tag_def.tag_id}")

    # Verify tag definition was deleted
    tag_def = get_tag_definition_by_id(qa_table, tag_def.tag_id)
    if tag_def is None:
        logger.info("Tag definition was successfully deleted")
    else:
        logger.error(f"Error: Tag definition {tag_def.tag_id} still exists!")
