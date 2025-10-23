from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from boto3.dynamodb.conditions import Attr, Key

from lexter_copilot import enums, schemas
from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.schemas import keys


def try_upsert_session_and_messages(
    table,
    session_id: Optional[str],
    company_id: Optional[str],
    user_id: Optional[str],
    messages: List[schemas.Message],
) -> None:
    try:
        return upsert_session_and_messages(table, session_id, company_id, user_id, messages)
    except Exception as e:
        error_msg = f"Error while processing request. Error: {e}"
        logger.error(error_msg)
        return


def upsert_session_and_messages(
    table,
    session_id: Optional[str],
    company_id: Optional[str],
    user_id: Optional[str],
    messages: List[schemas.Message],
) -> None:
    """
    Upsert session and messages
    If session does not exist, insert session and messages
    If session exists, update session and insert new messages
    """
    if not session_id:
        return

    messages = _append_session_id_to_messages(messages, session_id)
    session = get_session(table, session_id)
    if not session:
        _insert_session_and_messages(table, session_id, company_id, user_id, messages)
    else:
        _update_session_and_insert_new_messages(table, session, messages)


def _append_session_id_to_messages(
    messages: List[schemas.Message],
    session_id: str,
) -> List[schemas.Message]:
    """Append session_id to messages."""
    for msg in messages:
        msg.set_session_id(session_id)
    return messages


def _insert_session_and_messages(
    table,
    session_id: str,
    company_id: Optional[str],
    user_id: Optional[str],
    messages: List[schemas.Message],
) -> None:
    """Insert session and messages."""
    session = schemas.Session(
        id=session_id,
        company_id=company_id or "unknown",
        user_id=user_id or "unknown",
        message_ids=[msg.id for msg in messages],
    )
    with table.batch_writer() as batch:
        base.batch_insert_items(batch, [session] + messages)


def _update_session_and_insert_new_messages(
    table,
    session: schemas.Session,
    messages: List[schemas.Message],
) -> None:
    """Update session and insert new messages."""
    new_messages = [msg for msg in messages if msg.id not in session.message_ids]
    session.message_ids = session.message_ids + [msg.id for msg in new_messages]
    with table.batch_writer() as batch:
        base.batch_insert_items(batch, [session] + new_messages)


# Session


def get_session(table, session_id: str) -> Optional[schemas.Session]:
    resp = table.get_item(Key=keys.session_key(session_id))
    if "Item" not in resp:
        return None
    return schemas.Session.model_validate(resp["Item"])


def get_sessions_raw(
    table,
    ids: List[str] = [],
    company_ids: List[str] = [],
    user_ids: List[str] = [],
    start_date: datetime = None,
    end_date: datetime = None,
    limit: int = 999999999,  # Limit applies before filtering
    columns_to_retrieve: List[str] = None,
    **kwargs,
) -> schemas.GetSessionsRaw:
    """Get sessions with specified columns, returning raw dictionary items"""
    if columns_to_retrieve is not None:
        if not columns_to_retrieve:
            raise ValueError("columns_to_retrieve cannot be empty")
        # Ensure required keys are included
        required_keys = [PK, SK, GSI1_PK, GSI1_SK, "id", "date", "user_id"]
        columns_to_retrieve = list(set(columns_to_retrieve + required_keys))
        proj_expr, expr_names = base.prepare_projection_expression_names(columns_to_retrieve)
        kwargs["ProjectionExpression"] = proj_expr
        kwargs["ExpressionAttributeNames"] = expr_names

    filter_expression = Attr("id").exists()
    if len(ids):
        filter_expression &= Attr("id").is_in(ids)
    if len(company_ids):
        filter_expression &= Attr("company_id").is_in(company_ids)
    if len(user_ids):
        filter_expression &= Attr("user_id").is_in(user_ids)
    if start_date:
        filter_expression &= Attr("date").gte(start_date)
    if end_date:
        filter_expression &= Attr("date").lte(end_date)

    items = []
    while limit > 0:
        resp = table.query(
            IndexName=GSI1,
            KeyConditionExpression=Key(GSI1_PK).eq(keys.session_gsi1_pk()),
            FilterExpression=filter_expression,
            Limit=min(limit, 10000),  # Limit applies after filtering
            **kwargs,
        )
        items.extend(resp["Items"])
        logger.info(f"Retrieved {len(items)} items")
        limit -= len(items)

        if "LastEvaluatedKey" not in resp or not resp["LastEvaluatedKey"]:
            break  # exit loop if all items have been fetched
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]

    # Construct final response
    final_resp = {"Items": items}
    if "LastEvaluatedKey" in resp:
        final_resp["LastEvaluatedKey"] = resp["LastEvaluatedKey"]

    return schemas.GetSessionsRaw(**final_resp)


def get_sessions(
    table,
    ids: List[str] = [],
    company_ids: List[str] = [],
    user_ids: List[str] = [],
    start_date: datetime = None,
    end_date: datetime = None,
    limit: int = 999999999,  # Limit applies before filtering
    **kwargs,
) -> schemas.GetSessions:
    """Get sessions returning Session model objects"""
    filter_expression = Attr("id").exists()
    if len(ids):
        filter_expression &= Attr("id").is_in(ids)
    if len(company_ids):
        filter_expression &= Attr("company_id").is_in(company_ids)
    if len(user_ids):
        filter_expression &= Attr("user_id").is_in(user_ids)
    if start_date:
        filter_expression &= Attr("date").gte(start_date)
    if end_date:
        filter_expression &= Attr("date").lte(end_date)

    items = []
    while limit > 0:
        resp = table.query(
            IndexName=GSI1,
            KeyConditionExpression=Key(GSI1_PK).eq(keys.session_gsi1_pk()),
            FilterExpression=filter_expression,
            Limit=min(limit, 10000),  # Limit applies after filtering
            **kwargs,
        )
        sessions = schemas.GetSessions(**resp)
        items.extend(sessions.Items)
        logger.info(f"Retrieved {len(items)} items")
        limit -= len(items)

        if "LastEvaluatedKey" not in resp or not resp["LastEvaluatedKey"]:
            break  # exit loop if all items have been fetched
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]

    # Construct final response
    final_resp = {"Items": items}
    if "LastEvaluatedKey" in resp:
        final_resp["LastEvaluatedKey"] = resp["LastEvaluatedKey"]

    return schemas.GetSessions(**final_resp)


def get_all_user_sessions(
    table,
    user_id: str,
) -> List[schemas.Session]:
    """
    Retrieves all sessions for a specific user.

    Args:
        table: The DynamoDB table object.
        user_id (str): The ID of the user.

    Returns:
        List[schemas.Session]: A list containing all of the user's sessions.
    """
    all_sessions = []
    last_evaluated_key = None

    while True:
        params = {
            "IndexName": GSI1,
            "KeyConditionExpression": Key(GSI1_PK).eq(keys.session_gsi1_pk()) & Key(GSI1_SK).begins_with(f"{user_id}#"),
            "ScanIndexForward": False,  # Sort in descending order (newest first)
        }

        if last_evaluated_key:
            params["ExclusiveStartKey"] = last_evaluated_key

        resp = table.query(**params)
        sessions = schemas.GetSessions(**resp)
        all_sessions.extend(sessions.Items)

        last_evaluated_key = sessions.LastEvaluatedKey
        if not last_evaluated_key:
            break

    return all_sessions


def insert_session(table, session: schemas.Session) -> schemas.Session:
    resp = table.put_item(Item=session.model_dump(exclude_none=True))
    if resp["ResponseMetadata"]["HTTPStatusCode"] != 200:
        raise Exception("Failed to insert session")
    return session


def update_session_message_ids(
    table,
    session_id: str,
    message_ids: List[str],
) -> dict:
    session_update_dict = {"message_ids": message_ids}
    return base.update_item(table, session_update_dict, keys.session_pk(session_id), keys.session_sk())


def delete_session(table, session_id: str) -> dict:
    result = table.delete_item(Key=keys.session_key(session_id))
    return result


# Message


def get_messages(
    table,
    message_ids: List[str],
    columns_to_retrieve: Optional[List[str]] = None,
) -> Union[schemas.GetMessages, schemas.GetMessagesRaw]:
    """
    Get multiple messages by their IDs.

    Args:
        table: DynamoDB table
        message_ids: List of message IDs to retrieve
        columns_to_retrieve: Optional list of column names to retrieve. If None, retrieves all columns.
            When specified, returns raw dictionary items instead of validated Message objects.

    Returns:
        If columns_to_retrieve is None: schemas.GetMessages
        If columns_to_retrieve is specified: schemas.GetMessagesRaw
    """
    if not message_ids:
        return schemas.GetMessagesRaw(Items=[]) if columns_to_retrieve else schemas.GetMessages(Items=[])

    # DynamoDB batch get has a limit of 100 items per request
    batch_size = 100
    all_items = []

    for i in range(0, len(message_ids), batch_size):
        batch_ids = message_ids[i : i + batch_size]
        keys_to_get = [keys.msg_key(msg_id) for msg_id in batch_ids]

        request_items = {table.name: {"Keys": keys_to_get}}

        if columns_to_retrieve is not None:
            if not columns_to_retrieve:
                raise ValueError("columns_to_retrieve cannot be empty")
            # Ensure required keys are included
            required_keys = [PK, SK, GSI1_PK, GSI1_SK, "id", "session_id", "date"]
            columns_to_retrieve = list(set(columns_to_retrieve + required_keys))
            proj_expr, expr_names = base.prepare_projection_expression_names(columns_to_retrieve)
            request_items[table.name]["ProjectionExpression"] = proj_expr
            request_items[table.name]["ExpressionAttributeNames"] = expr_names

        response = table.meta.client.batch_get_item(RequestItems=request_items)
        if table.name in response.get("Responses", {}):
            all_items.extend(response["Responses"][table.name])
        logger.info(f"Retrieved {len(all_items)} items")

    return schemas.GetMessagesRaw(Items=all_items) if columns_to_retrieve else schemas.GetMessages(Items=all_items)


def get_message(table, message_id: str) -> Optional[schemas.Message]:
    resp = table.get_item(Key=keys.msg_key(message_id))
    if "Item" not in resp:
        return None
    return schemas.Message.model_validate(resp["Item"])


def get_session_messages(
    table,
    session_id: str,
) -> schemas.GetMessages:
    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.msg_gsi1_pk(session_id)),
    }
    resp = table.query(**params)
    return schemas.GetMessages(**resp)


def get_all_action_messages(
    table,
    action: enums.Action,
    columns_to_retrieve: Optional[List[str]] = None,
) -> Union[List[Dict[str, Any]], List[schemas.Message]]:
    messages = get_all_messages(table, columns_to_retrieve=columns_to_retrieve)
    if columns_to_retrieve is not None:
        # For raw dictionaries, check the actions field directly
        return [msg for msg in messages if msg.get("actions") and any(act.get("id") == action for act in msg["actions"])]
    # For Message objects, use the existing check_message_has_action function
    return [msg for msg in messages if check_message_has_action(msg, action)]


def get_all_messages(table, columns_to_retrieve: Optional[List[str]] = None) -> Union[List[Dict[str, Any]], List[schemas.Message]]:
    """
    Get all messages. (sk == "MSG")

    Args:
        table: DynamoDB table
        columns_to_retrieve: Optional list of column names to retrieve. If None, retrieves all columns.
            When specified, returns raw dictionary items instead of validated Message objects.

    Returns:
        If columns_to_retrieve is None: List[schemas.Message]
        If columns_to_retrieve is specified: List[Dict[str, Any]]
    """
    params = {
        "FilterExpression": Key(SK).eq("MSG"),
    }

    # Add ProjectionExpression if specific columns are requested
    if columns_to_retrieve is not None:
        # Ensure required keys are included
        required_keys = [PK, SK, GSI1_PK, GSI1_SK, "id", "session_id", "date"]
        columns_to_retrieve = list(set(columns_to_retrieve + required_keys))
        proj_expr, expr_names = base.prepare_projection_expression_names(columns_to_retrieve)
        params["ProjectionExpression"] = proj_expr
        params["ExpressionAttributeNames"] = expr_names

    response = table.scan(**params)
    items = response["Items"]
    logger.info(f"Scanned {len(items)} items")

    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"], **params)
        items.extend(response["Items"])
        logger.info(f"Scanned {len(items)} items")

    # Return raw items if columns are filtered, otherwise return validated Message objects
    if columns_to_retrieve is not None:
        return items
    return [schemas.Message.model_validate(item) for item in items]


def check_message_has_action(message: schemas.Message, action: enums.Action) -> bool:
    """Check if message has the given action."""
    return any([action == act.id for act in message.actions])


def insert_message(table, message: schemas.Message) -> schemas.Message:
    resp = table.put_item(Item=message.model_dump(exclude_none=True))
    if resp["ResponseMetadata"]["HTTPStatusCode"] != 200:
        raise Exception("Failed to insert message")
    return message


def delete_message(table, message_id: str) -> dict:
    result = table.delete_item(Key=keys.msg_key(message_id))
    return result


if __name__ == "__main__":
    from lexter_copilot.core.database import get_table
    from tests import samples as smp

    table = get_table()
    body = smp.CREATE_INITIAL_PETITION_INPUT
    session_id = body.header_args.session_id
    company_id = body.header_args.company_id
    user_id = body.header_args.user_id
    messages = body.messages

    get_sessions_resp = get_sessions(table, limit=10)
    get_sessions_resp.Items[0]
    len(get_sessions_resp.Items)

    get_messages_resp = get_session_messages(table, body.header_args.session_id)

    # upsert_session_and_messages(table, session_id, company_id, user_id, messages)

    init_petition_messages = get_all_action_messages(table, enums.Action.CREATE_INITIAL_PETITION)
