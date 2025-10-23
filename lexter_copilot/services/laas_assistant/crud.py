from datetime import datetime
from typing import Dict, List, Optional, Union, cast

from boto3.dynamodb.conditions import Attr, Key

from lexter_copilot.constants import GSI1, GSI1_PK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.crud import base
from lexter_copilot.external_services.clients import laas_documents_pipeline_client
from lexter_copilot.schemas.base import DynamoDBResponse
from lexter_copilot.services.laas_assistant import keys
from lexter_copilot.services.laas_assistant.schemas import (
    ExecutionStatus,
    FeedbackType,
    FileReference,
    LLMStepOperation,
    MessageFeedback,
    MessageResultData,
    MessageRole,
    StepOperation,
    StepOperationDB,
    StepOperationsResponse,
    Thread,
    ThreadDB,
    ThreadMessage,
    ThreadMessageDB,
    ThreadMessageEnhanced,
    ThreadMessagesResponse,
    ThreadStatus,
    ToolResult,
    ToolStepOperation,
)

# Thread Operations


def get_all_threads(table) -> DynamoDBResponse:
    """Get all threads regardless of user using scan with pagination"""
    scan_params = {
        "FilterExpression": Attr(SK).begins_with("THREAD#"),
    }

    # Get initial response
    response = table.scan(**scan_params)
    items = response["Items"]

    # Keep scanning if there are more items
    while "LastEvaluatedKey" in response:
        scan_params["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        response = table.scan(**scan_params)
        items.extend(response["Items"])

    # Return full response with all items
    return DynamoDBResponse(Items=items, Count=len(items))


def get_threads(
    table,
    user_id: str,
    status: Optional[ThreadStatus] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    fields_to_filter: Optional[List[str]] = None,
) -> DynamoDBResponse:
    """Get threads for a user with optional filters"""
    key_condition = Key(GSI1_PK).eq(keys.thread_gsi1_pk(user_id))
    filter_expression = None

    if status:
        filter_expression = Attr("status").eq(status.value)
    if start_date:
        filter_expr = Attr("created_at").gte(start_date.timestamp())
        filter_expression = filter_expr if filter_expression is None else filter_expression & filter_expr
    if end_date:
        filter_expr = Attr("updated_at").lte(end_date.timestamp())
        filter_expression = filter_expr if filter_expression is None else filter_expression & filter_expr

    query_params = {
        "KeyConditionExpression": key_condition,
        "Limit": limit,
        "ScanIndexForward": False,  # most recent first
    }

    if filter_expression:
        query_params["FilterExpression"] = filter_expression

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    if fields_to_filter:
        projection_expression, expr_names = base.prepare_projection_expression_names(fields_to_filter)
        query_params["ProjectionExpression"] = projection_expression
        query_params["ExpressionAttributeNames"] = expr_names

    response = table.query(IndexName=GSI1, **query_params)
    return DynamoDBResponse(**response)


def get_thread(
    table,
    user_id: str,
    thread_id: str,
) -> Optional[Thread]:
    """Retrieve a specific thread"""
    response = table.get_item(Key=keys.thread_key(user_id, thread_id))
    if "Item" not in response:
        return None
    return ThreadDB.model_validate(response["Item"])


def get_thread_or_raise(
    table,
    user_id: str,
    thread_id: str,
) -> Thread:
    """Get thread by ID and user ID, raising ValueError if not found."""
    thread = get_thread(table, user_id, thread_id)
    if not thread:
        raise ValueError("Thread not found")
    return thread


def create_thread(
    table,
    user_id: str,
    title: Optional[str] = None,
    status: ThreadStatus = ThreadStatus.ACTIVE,
) -> Thread:
    """Create a new thread"""
    thread = ThreadDB(
        user_id=user_id,
        title=title,
        status=status,
    )
    base.insert_item(table, thread)
    return thread


def create_thread_if_not_exists(
    table,
    user_id: str,
    thread_id: str,
    title: Optional[str] = None,
    status: ThreadStatus = ThreadStatus.ACTIVE,
) -> Thread:
    """Create a new thread if it doesn't exist"""
    thread = get_thread(table, user_id, thread_id)
    if thread:
        return thread

    thread = ThreadDB(
        user_id=user_id,
        thread_id=thread_id,
        title=title,
        status=status,
    )
    base.insert_item(table, thread)
    return thread


def update_thread(
    table,
    user_id: str,
    thread_id: str,
    title: Optional[str] = None,
    status: Optional[ThreadStatus] = None,
    current_agent: Optional[str] = None,
) -> Optional[Thread]:
    """Update thread properties"""
    thread = get_thread(table, user_id, thread_id)
    if not thread:
        return None

    update_data = {}
    if title is not None:
        update_data["title"] = title
    if status is not None:
        update_data["status"] = status.value
    if current_agent is not None:
        update_data["current_agent"] = current_agent
    if update_data:
        update_data["updated_at"] = datetime.now().isoformat()
        base.update_item(table, update_data, keys.thread_pk(user_id), keys.thread_sk(thread_id))

        # Return updated thread
        return get_thread(table, user_id, thread_id)

    return thread


def delete_thread(
    table,
    user_id: str,
    thread_id: str,
) -> Dict:
    """Delete a thread"""
    return table.delete_item(Key=keys.thread_key(user_id, thread_id))


# ThreadMessage Operations


def get_thread_message(
    table,
    thread_id: str,
    message_id: str,
    populate_urls: bool = True,
) -> Optional[ThreadMessageEnhanced]:
    """Retrieve a specific message"""
    response = table.get_item(Key=keys.thread_message_key(thread_id, message_id))
    if "Item" not in response:
        return None
    message = ThreadMessageDB.model_validate(response["Item"])

    step_operations = get_all_step_operations_by_message(table, message.message_id)
    enhanced_message = ThreadMessageEnhanced.model_validate(
        {
            **message.model_dump(exclude_none=True),
            "step_operations": step_operations,
        }
    )

    # Populate URLs for FileReferences if result contains files
    if enhanced_message.result and enhanced_message.result.files:
        _populate_file_reference_urls(enhanced_message.result.files, populate_urls=populate_urls)
    return enhanced_message


def get_thread_messages(
    table,
    user_id: str,
    thread_id: str,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    scan_index_forward: bool = False,
    populate_urls: bool = True,
) -> ThreadMessagesResponse:
    """Retrieve messages in a thread, ordered by most recent first (reverse chronological order)"""
    query_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.thread_message_gsi1_pk(user_id, thread_id)),
        "Limit": limit,
        "ScanIndexForward": scan_index_forward,
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    response = table.query(**query_params)
    result = ThreadMessagesResponse(**response)
    enhanced_messages = []
    file_references = []
    for message in result.Items:
        step_operations = get_all_step_operations_by_message(table, message.message_id)
        enhanced_message = ThreadMessageEnhanced.model_validate(
            {
                **message.model_dump(exclude_none=True),
                "step_operations": step_operations,
            }
        )
        enhanced_messages.append(enhanced_message)
        if enhanced_message.result and enhanced_message.result.files:
            file_references.extend(enhanced_message.result.files)

    if populate_urls and file_references:
        _populate_file_reference_urls(file_references, populate_urls=populate_urls)

    result.Items = enhanced_messages
    return result


def get_all_thread_messages(
    table,
    user_id: str,
    thread_id: str,
    populate_urls: bool = True,
) -> List[ThreadMessageEnhanced]:
    """Retrieve all messages in a thread with pagination"""
    query_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.thread_message_gsi1_pk(user_id, thread_id)),
        "ScanIndexForward": False,  # most recent first
    }

    # Use pagination logic similar to base.query_all
    response = table.query(**query_params)
    raw_items = response["Items"]

    while "LastEvaluatedKey" in response:
        query_params["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        response = table.query(**query_params)
        raw_items.extend(response["Items"])

    # Convert to ThreadMessage objects
    messages = [ThreadMessage.model_validate(item) for item in raw_items]
    enhanced_messages: List[ThreadMessageEnhanced] = []
    for message in messages:
        step_operations = get_all_step_operations_by_message(table, message.message_id)
        enhanced_messages.append(
            ThreadMessageEnhanced.model_validate(
                {
                    **message.model_dump(exclude_none=True),
                    "step_operations": step_operations,
                }
            )
        )

    # Populate URLs for all file references
    if populate_urls:
        file_references = []
        for message in enhanced_messages:
            if message.result and message.result.files:
                file_references.extend(message.result.files)
        _populate_file_reference_urls(file_references, populate_urls=populate_urls)

    return enhanced_messages


def create_thread_message(
    table,
    thread_id: str,
    role: MessageRole,
    user_id: str,
    content: str,
    document_ids: Optional[List[str]] = None,
    metadata: dict = {},
    execution_status: ExecutionStatus = ExecutionStatus.QUEUED,
) -> ThreadMessage:
    """Create a new message in a thread"""
    message = ThreadMessageDB(
        thread_id=thread_id,
        role=role,
        user_id=user_id,
        content=content,
        document_ids=document_ids,
        metadata=metadata,
        execution_status=execution_status,
    )
    base.insert_item(table, message)
    return message


def create_thread_message_if_not_exists(
    table,
    thread_id: str,
    message_id: str,
    user_id: str,
    content: str,
    role: MessageRole = MessageRole.USER,
    document_ids: Optional[List[str]] = None,
    metadata: dict = {},
    execution_status: ExecutionStatus = ExecutionStatus.QUEUED,
) -> ThreadMessage:
    """Create a new message in a thread if it doesn't exist"""
    message = get_thread_message(table, thread_id, message_id)
    if message:
        return message

    message = ThreadMessageDB(
        thread_id=thread_id,
        message_id=message_id,
        role=role,
        user_id=user_id,
        content=content,
        document_ids=document_ids,
        metadata=metadata,
        execution_status=execution_status,
    )
    base.insert_item(table, message)
    return message


def update_message_execution_status(
    table,
    thread_id: str,
    message_id: str,
    execution_status: ExecutionStatus,
) -> ThreadMessage:
    """Update message execution status"""
    update_data = {"execution_status": execution_status.value}
    update_result = base.update_item(
        table,
        update_data,
        keys.thread_message_pk(thread_id),
        keys.thread_message_sk(message_id),
        return_values="ALL_NEW",
    )
    return ThreadMessageDB.model_validate(update_result["Attributes"])


def update_message_result(
    table,
    thread_id: str,
    message_id: str,
    result: MessageResultData,
) -> ThreadMessage:
    """Updates message result data"""
    update_data = {"result": result.model_dump(exclude_none=True)}
    update_result = base.update_item(
        table,
        update_data,
        keys.thread_message_pk(thread_id),
        keys.thread_message_sk(message_id),
        return_values="ALL_NEW",
    )
    return ThreadMessageDB.model_validate(update_result["Attributes"])


def mark_message_processed_with_result(
    table,
    thread_id: str,
    message_id: str,
    result: MessageResultData,
    execution_status: ExecutionStatus = ExecutionStatus.COMPLETED,
) -> Optional[ThreadMessage]:
    """Mark message as processed with result data in a single operation"""
    update_data = {
        "execution_status": execution_status.value,
        "result": result.model_dump(exclude_none=True),
    }
    update_result = base.update_item(
        table,
        update_data,
        keys.thread_message_pk(thread_id),
        keys.thread_message_sk(message_id),
        return_values="ALL_NEW",
    )
    return ThreadMessageDB.model_validate(update_result["Attributes"])


def add_message_feedback(
    table,
    thread_id: str,
    message_id: str,
    feedback_type: FeedbackType,
    user_id: str,
    comment: Optional[str] = None,
) -> ThreadMessage:
    """Add feedback to a message"""
    feedback = MessageFeedback(
        type=feedback_type,
        user_id=user_id,
        comment=comment,
    )
    update_data = {"feedback": feedback.model_dump(exclude_none=True)}
    update_result = base.update_item(
        table,
        update_data,
        keys.thread_message_pk(thread_id),
        keys.thread_message_sk(message_id),
        return_values="ALL_NEW",
    )
    return ThreadMessageDB.model_validate(update_result["Attributes"])


def delete_thread_message(
    table,
    thread_id: str,
    message_id: str,
) -> Dict:
    """Delete a message"""
    return table.delete_item(Key=keys.thread_message_key(thread_id, message_id))


# Batch Operations


def create_thread_with_first_message(
    table,
    user_id: str,
    content: str,
    title: Optional[str] = None,
    document_ids: Optional[List[str]] = None,
    metadata: dict = {},
) -> Dict[str, Union[Thread, ThreadMessage]]:
    """Create thread with initial user message"""
    thread = create_thread(
        table,
        user_id=user_id,
        title=title,
    )

    message = create_thread_message(
        table,
        thread_id=thread.thread_id,
        role=MessageRole.USER,
        user_id=user_id,
        content=content,
        document_ids=document_ids,
        metadata=metadata,
    )

    return {
        "thread": thread,
        "message": message,
    }


def delete_thread_and_messages(
    table,
    user_id: str,
    thread_id: str,
) -> Dict:
    """Delete a thread and all its messages"""
    messages_result = get_thread_messages(table, user_id, thread_id)

    with table.batch_writer() as batch:
        # Delete the thread
        batch.delete_item(Key=keys.thread_key(user_id, thread_id))

        # Delete all messages in the thread
        for message in messages_result.Items:
            batch.delete_item(Key=keys.thread_message_key(message.thread_id, message.message_id))

    return {"status": "success"}


def _populate_file_reference_urls(file_references: List[FileReference], populate_urls: bool = True) -> None:
    """Populate the URL field in FileReferences using the documents pipeline."""
    if not file_references or not populate_urls:
        return

    # Get all document IDs, filtering out None values
    document_ids = [file_ref.document_id for file_ref in file_references if file_ref.document_id is not None]

    # Fetch documents with URLs
    try:
        docs_response = laas_documents_pipeline_client.get_documents_by_ids(ids=document_ids)
        # Handle the response properly - it should be a dict with Items
        if isinstance(docs_response, dict) and "Items" in docs_response:
            docs_by_id = {doc["document_id"]: doc for doc in docs_response["Items"]}
        else:
            logger.warning("Unexpected response format from documents API")
            return

        # Update URLs in file references
        for file_ref in file_references:
            if file_ref.document_id in docs_by_id:
                file_ref.url = docs_by_id[file_ref.document_id].get("location_get_url")
    except Exception as e:
        logger.error(f"Error fetching document URLs: {e}")


# Step Operation CRUD Functions


def get_step_operations_by_message(
    table,
    message_id: str,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    scan_index_forward: bool = True,
) -> "StepOperationsResponse":
    """Get all step operations for a specific message"""
    query_params = {
        "KeyConditionExpression": Key(PK).eq(keys.step_operation_pk(message_id)),
        "Limit": limit,
        "ScanIndexForward": scan_index_forward,
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    response = table.query(**query_params)

    # Convert DB items to StepOperation objects
    step_operations = []
    for item in response["Items"]:
        step_op_db = StepOperationDB.model_validate(item)
        step_operations.append(step_op_db.to_step_operation())

    # Create response with converted items
    result = StepOperationsResponse(Items=step_operations, Count=response["Count"], ScannedCount=response.get("ScannedCount", response["Count"]))

    if "LastEvaluatedKey" in response:
        result.LastEvaluatedKey = response["LastEvaluatedKey"]

    return result


def get_step_operation(
    table,
    message_id: str,
    step_operation_id: str,
) -> Optional["StepOperation"]:
    """Retrieve a specific step operation"""
    response = table.get_item(Key=keys.step_operation_key(message_id, step_operation_id))
    if "Item" not in response:
        return None

    step_op_db = StepOperationDB.model_validate(response["Item"])
    return step_op_db.to_step_operation()


def get_step_operations_chronologically(
    table,
    limit: int = 100,
    last_evaluated_key: Optional[Dict] = None,
    scan_index_forward: bool = False,
) -> "StepOperationsResponse":
    """Get step operations in chronological order using GSI1"""
    query_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.step_operation_gsi1_pk()),
        "Limit": limit,
        "ScanIndexForward": scan_index_forward,  # False = most recent first
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    response = table.query(**query_params)

    # Convert DB items to StepOperation objects
    step_operations = []
    for item in response["Items"]:
        step_op_db = StepOperationDB.model_validate(item)
        step_operations.append(step_op_db.to_step_operation())

    # Create response with converted items
    result = StepOperationsResponse(Items=step_operations, Count=response["Count"], ScannedCount=response.get("ScannedCount", response["Count"]))

    if "LastEvaluatedKey" in response:
        result.LastEvaluatedKey = response["LastEvaluatedKey"]

    return result


def create_llm_step_operation(
    table,
    message_id: str,
    current_agent_name: str,
    generation_name: str,
    langfuse_url: Optional[str] = None,
    knowledge_blocks_codes: List[str] = [],
    support_docs_codes: List[str] = [],
) -> "LLMStepOperation":
    """Create a new LLM step operation"""
    step_operation_db = StepOperationDB(
        message_id=message_id,
        current_agent_name=current_agent_name,
        type="llm",
        generation_name=generation_name,
        langfuse_url=langfuse_url,
        knowledge_blocks_codes=knowledge_blocks_codes,
        support_docs_codes=support_docs_codes,
    )

    base.insert_item(table, step_operation_db)
    return cast(LLMStepOperation, step_operation_db.to_step_operation())


def create_tool_step_operation(
    table,
    message_id: str,
    current_agent_name: str,
    tool_name: str,
    tool_args: Dict,
    tool_result: "ToolResult",
) -> "ToolStepOperation":
    """Create a new tool step operation"""
    step_operation_db = StepOperationDB(
        message_id=message_id,
        current_agent_name=current_agent_name,
        type="tool",
        tool_name=tool_name,
        tool_args=tool_args,
        tool_result=tool_result,
    )

    base.insert_item(table, step_operation_db)
    return cast(ToolStepOperation, step_operation_db.to_step_operation())


def delete_step_operation(
    table,
    message_id: str,
    step_operation_id: str,
) -> Dict:
    """Delete a step operation"""
    return table.delete_item(Key=keys.step_operation_key(message_id, step_operation_id))


def delete_step_operations_by_message(
    table,
    message_id: str,
) -> Dict:
    """Delete all step operations for a message"""
    # First get all step operations for the message
    step_operations_response = get_step_operations_by_message(table, message_id)

    # Delete them in batch
    with table.batch_writer() as batch:
        for step_operation in step_operations_response.Items:
            batch.delete_item(Key=keys.step_operation_key(message_id, step_operation.step_operation_id))

    return {"status": "success", "deleted_count": len(step_operations_response.Items)}


def get_all_step_operations_by_message(
    table,
    message_id: str,
) -> List["StepOperation"]:
    """Retrieve all step operations for a message with pagination"""
    query_params = {
        "KeyConditionExpression": Key(PK).eq(keys.step_operation_pk(message_id)),
        "ScanIndexForward": True,  # chronological order
    }

    # Use pagination logic similar to base.query_all
    response = table.query(**query_params)
    raw_items = response["Items"]

    while "LastEvaluatedKey" in response:
        query_params["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        response = table.query(**query_params)
        raw_items.extend(response["Items"])

    # Convert to StepOperation objects
    step_operations = []
    for item in raw_items:
        step_op_db = StepOperationDB.model_validate(item)
        step_operations.append(step_op_db.to_step_operation())

    return step_operations


if __name__ == "__main__":
    from lexter_copilot.core.database import get_assistant_table

    table = get_assistant_table()
    user_id = "system"
    thread_id = "68815eecccad8334e9757a70"

    # Get the thread
    thread = get_thread(table, user_id, thread_id)
    print("Thread:", thread)

    # Get thread messages
    thread_messages_response = get_thread_messages(table, user_id, thread_id)
    print("Thread Messages:")
    for msg in thread_messages_response.Items:
        print(msg)
