import uuid
from datetime import datetime
from typing import Dict, List, Optional, Union

import boto3
from fastapi import APIRouter, Depends, HTTPException, Request, status

from lexter_copilot.auth import schemas as auth_schemas
from lexter_copilot.auth.middleware import LaasUserAuthMiddleware
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.router import LoggerRouteHandler
from lexter_copilot.external_services.clients import laas_documents_pipeline_client
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput, StartProcessSkillInput
from lexter_copilot.services.laas_assistant import crud
from lexter_copilot.services.laas_assistant.schemas import (
    AssistantAgentPayload,
    CreateMessageFeedbackInput,
    CreateMessageInput,
    CreateThreadInput,
    ExecutionStatus,
    MessageRole,
    PaginationParams,
    Thread,
    ThreadMessage,
    ThreadMessageEnhanced,
    ThreadStatus,
    UpdateMessageResultInput,
    UpdateMessageStatusInput,
    UpdateThreadInput,
)

router = APIRouter(
    route_class=LoggerRouteHandler,
    tags=["LaaS Assistant"],
    prefix="/laas",
)
auth_middleware = LaasUserAuthMiddleware()


def prepare_execution_id(request_id: Optional[str]) -> str:
    """Prepare execution ID for step function"""
    execution_id = request_id or uuid.uuid4().hex
    return execution_id


def validate_auth_context(auth_context: auth_schemas.AuthorizedLaasUserContext) -> None:
    """Validate authentication context has required fields"""
    if not auth_context.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid User ID")


def _ensure_file_reference_urls(message: ThreadMessage, populate_urls: bool = True) -> None:
    """Ensure that FileReference objects have URLs populated.

    This is a safety check in case the crud layer didn't populate them.
    """
    if not message.result or not message.result.files or not populate_urls:
        return

    # Check if any FileReference is missing URL
    missing_urls = [file_ref for file_ref in message.result.files if file_ref.url is None]

    if missing_urls:
        # Get document IDs for ones with missing URLs
        document_ids = [file_ref.document_id for file_ref in missing_urls if file_ref.document_id is not None]

        try:
            # Fetch documents with URLs
            docs_response = laas_documents_pipeline_client.get_documents_by_ids(ids=document_ids)
            # Handle response as dict-like object
            if isinstance(docs_response, dict):
                docs_by_id = {doc["document_id"]: doc for doc in docs_response.get("Items", [])}
            else:
                # Handle case where docs_response is not a dict-like object
                docs_by_id = {}

            # Update URLs in file references
            for file_ref in missing_urls:
                if file_ref.document_id in docs_by_id:
                    file_ref.url = docs_by_id[file_ref.document_id].get("location_get_url")
        except Exception as e:
            logger.error(f"Error ensuring document URLs: {str(e)}")


# Message Endpoints


@router.post(
    "/threads/{thread_id}/messages/{message_id}/feedback",
    response_model=ThreadMessage,
    status_code=status.HTTP_201_CREATED,
)
async def add_message_feedback(
    request: Request,
    thread_id: str,
    message_id: str,
    feedback_data: CreateMessageFeedbackInput,
    _=Depends(auth_middleware),
) -> ThreadMessage:
    """Add feedback to a specific message"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        result = crud.add_message_feedback(
            table,
            thread_id=thread_id,
            message_id=message_id,
            feedback_type=feedback_data.type,
            user_id=auth_context.user_id,
            comment=feedback_data.comment,
        )

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding message feedback: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to add message feedback",
        )


@router.put(
    "/threads/{thread_id}/messages/{message_id}/status",
    response_model=ThreadMessage,
    status_code=status.HTTP_200_OK,
)
async def update_message_status(
    request: Request,
    thread_id: str,
    message_id: str,
    status_data: UpdateMessageStatusInput,
    _=Depends(auth_middleware),
) -> ThreadMessage:
    """Update execution status of a message"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        result = crud.update_message_execution_status(
            table,
            thread_id=thread_id,
            message_id=message_id,
            execution_status=status_data.execution_status,
        )

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating message status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update message status",
        )


@router.put(
    "/threads/{thread_id}/messages/{message_id}/result",
    response_model=ThreadMessage,
    status_code=status.HTTP_200_OK,
)
async def update_message_result(
    request: Request,
    thread_id: str,
    message_id: str,
    result_data: UpdateMessageResultInput,
    _=Depends(auth_middleware),
) -> ThreadMessage:
    """Update result of a message"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        result = crud.update_message_result(
            table,
            thread_id=thread_id,
            message_id=message_id,
            result=result_data.result,
        )

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating message result: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update message result",
        )


@router.get(
    "/threads/{thread_id}/messages/{message_id}",
    response_model=ThreadMessage,
    status_code=status.HTTP_200_OK,
)
async def get_message(
    request: Request,
    thread_id: str,
    message_id: str,
    _=Depends(auth_middleware),
) -> ThreadMessageEnhanced:
    """Get specific message by ID"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        msg = crud.get_thread_message(
            table,
            thread_id=thread_id,
            message_id=message_id,
            populate_urls=True,
        )

        if not msg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        # Ensure FileReference URLs are populated
        _ensure_file_reference_urls(msg, populate_urls=True)

        return msg
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve message",
        )


@router.get(
    "/threads/{thread_id}/messages",
    response_model=List[ThreadMessageEnhanced],
    status_code=status.HTTP_200_OK,
)
async def list_thread_messages(
    request: Request,
    thread_id: str,
    pagination: PaginationParams = Depends(),
    _=Depends(auth_middleware),
) -> List[ThreadMessageEnhanced]:
    """List all messages in a thread"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        last_evaluated_key = None
        if pagination.last_evaluated_key:
            try:
                import json

                last_evaluated_key = json.loads(pagination.last_evaluated_key)
            except Exception as e:
                logger.error(f"Error parsing last_evaluated_key: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid last_evaluated_key format",
                )
        result = crud.get_thread_messages(
            table,
            user_id=auth_context.user_id,
            thread_id=thread_id,
            limit=pagination.limit,
            last_evaluated_key=last_evaluated_key,
            scan_index_forward=pagination.scan_index_forward,
            populate_urls=True,
        )
        return result.Items
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing thread messages: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list thread messages",
        )


@router.post(
    "/threads/{thread_id}/messages",
    response_model=ThreadMessage,
    status_code=status.HTTP_201_CREATED,
)
async def create_message(
    request: Request,
    thread_id: str,
    message_data: CreateMessageInput,
    _=Depends(auth_middleware),
) -> ThreadMessage:
    """Create a new message in a thread and start step function processing"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # First check if thread exists and belongs to user
        table = get_assistant_table()
        thread = crud.get_thread(table, auth_context.user_id, thread_id)
        if not thread:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")
        # Create message
        msg = crud.create_thread_message(
            table,
            thread_id=thread_id,
            role=MessageRole.USER,
            user_id=auth_context.user_id,
            content=message_data.content,
            document_ids=message_data.document_ids,
            metadata=message_data.metadata,
        )

        try:
            # Prepare header args with metadata from message if available
            header_args = HeaderArgs.model_validate(
                {
                    "x-user-id": auth_context.user_id,
                    "x-partner-id": message_data.metadata.get("partner_id") if message_data.metadata else None,
                    "x-claim-id": message_data.metadata.get("claim_id") if message_data.metadata else None,
                    "x-lexter-origin": "laas-assistant",
                    "x-session-id": str(thread_id),
                    "x-request-id": str(msg.message_id),
                    "x-platform": "web",
                    "x-company-product": "LAAS",
                    "x-device": "web",
                    "x-source": "laas-assistant-api",
                }
            )

            # Prepare payload with agent configuration
            payload = AssistantAgentPayload(user_id=auth_context.user_id, thread_id=msg.thread_id, thread_message_id=msg.message_id).model_dump()

            # Start the skill process directly with step function
            skill_input = StartProcessSkillInput(
                skill_id="laas_assistant",
                payload=payload,
            )

            # Prepare execution_id and ProcessSkillInput
            execution_id = prepare_execution_id(header_args.get("x-request-id"))
            process_input = ProcessSkillInput(
                **skill_input.model_dump(),
                execution_id=execution_id,
                header_args=header_args,
            )

            # Start step function directly
            sfn_client = boto3.client("stepfunctions")
            logger.info(f"Starting step function execution for message {msg.message_id} in thread {thread_id}")

            response = sfn_client.start_execution(
                name=execution_id,
                stateMachineArn=cfg.external_services.CHAT_WORKER_STT_MCH_ARN,
                input=process_input.model_dump_json(exclude_none=True),
            )

            if not response.get("executionArn"):
                raise Exception("Failed to start step function execution")
        except Exception as e:
            logger.error(f"Failed to start process skill for message {msg.message_id}: {str(e)}")
            # Update message status to FAILED if skill processing fails
            crud.update_message_execution_status(
                table,
                thread_id=thread_id,
                message_id=str(msg.message_id),
                execution_status=ExecutionStatus.FAILED,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to process message",
            )

        return msg
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating message: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create message",
        )


# Thread Endpoints


@router.get(
    "/threads/system/{thread_id}",
    response_model=Thread,
    status_code=status.HTTP_200_OK,
)
async def get_system_thread(
    request: Request,
    thread_id: str,
    _=Depends(auth_middleware),
) -> Thread:
    """Get a system thread by ID"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        result = crud.get_thread(
            table,
            user_id="system",
            thread_id=thread_id,
        )

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting system thread: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system thread",
        )


@router.get(
    "/threads/{thread_id}",
    response_model=Thread,
    status_code=status.HTTP_200_OK,
)
async def get_thread(
    request: Request,
    thread_id: str,
    _=Depends(auth_middleware),
) -> Thread:
    """Get a specific thread by ID"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        result = crud.get_thread(
            table,
            user_id=auth_context.user_id,
            thread_id=thread_id,
        )

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting thread: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve thread",
        )


@router.put(
    "/threads/{thread_id}",
    response_model=Thread,
    status_code=status.HTTP_200_OK,
)
async def update_thread(
    request: Request,
    thread_id: str,
    thread_data: UpdateThreadInput,
    _=Depends(auth_middleware),
) -> Thread:
    """Update a thread's properties"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        result = crud.update_thread(
            table,
            user_id=auth_context.user_id,
            thread_id=thread_id,
            title=thread_data.title,
            status=thread_data.status,
            current_agent=thread_data.current_agent,
        )

        if not result:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")

        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating thread: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update thread",
        )


@router.delete(
    "/threads/{thread_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_thread(
    request: Request,
    thread_id: str,
    _=Depends(auth_middleware),
) -> None:
    """Delete a thread and all its messages"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        # Check if thread exists and belongs to user
        thread = crud.get_thread(table, auth_context.user_id, thread_id)
        if not thread:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thread not found")

        crud.delete_thread_and_messages(
            table,
            user_id=auth_context.user_id,
            thread_id=thread_id,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting thread: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete thread",
        )


@router.get(
    "/threads",
    response_model=List[Thread],
    status_code=status.HTTP_200_OK,
)
async def list_threads(
    request: Request,
    pagination: PaginationParams = Depends(),
    status_filter: Optional[ThreadStatus] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    claim_id: Optional[str] = None,
    _=Depends(auth_middleware),
) -> List[Thread]:
    """
    List all threads for the authenticated user with optional filtering.
    If claim_id is provided, the claim thread is inserted at the beginning of the list.
    """
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        last_evaluated_key = None
        if pagination.last_evaluated_key:
            try:
                import json

                last_evaluated_key = json.loads(pagination.last_evaluated_key)
            except Exception as e:
                logger.error(f"Error parsing last_evaluated_key: {str(e)}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid last_evaluated_key format",
                )

        result = crud.get_threads(
            table,
            user_id=auth_context.user_id,
            status=status_filter,
            start_date=start_date,
            end_date=end_date,
            limit=pagination.limit,
            last_evaluated_key=last_evaluated_key,
        )
        threads = [Thread.model_validate(thread_dict) for thread_dict in result.Items]

        if claim_id:
            claim_thread = crud.get_thread(table, "system", claim_id)
            if claim_thread:
                # Insert the claim thread at the beginning of the list
                threads.insert(0, claim_thread)

        return threads
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing threads: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list threads",
        )


@router.post(
    "/threads",
    response_model=Union[Thread, Dict[str, Union[Thread, ThreadMessage]]],
    status_code=status.HTTP_201_CREATED,
)
async def create_thread(
    request: Request,
    thread_data: CreateThreadInput,
    _=Depends(auth_middleware),
) -> Union[Thread, Dict[str, Union[Thread, ThreadMessage]]]:
    """Create a new thread, optionally with a first message"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()

        # If first message is provided, create thread with first message
        if thread_data.first_message:
            result = crud.create_thread_with_first_message(
                table,
                user_id=auth_context.user_id,
                content=thread_data.first_message,
                title=thread_data.title,
                document_ids=thread_data.document_ids,
                metadata=thread_data.metadata,
            )
            return result
        else:
            # Otherwise just create the thread
            result = crud.create_thread(
                table,
                user_id=auth_context.user_id,
                title=thread_data.title,
            )
            return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating thread: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create thread",
        )
