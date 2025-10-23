import base64
import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi import status as http_status

from lexter_copilot.auth import schemas as auth_schemas
from lexter_copilot.auth.middleware import LaasUserAuthMiddleware
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.router import LoggerRouteHandler
from lexter_copilot.core.security import check_auth
from lexter_copilot.services.claim_execution import crud as execution_crud
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import (
    ClaimExecutionResponse,
    CreateClaimExecutionRequest,
    GetClaimExecutionsResponse,
    UpdateClaimExecutionStatusRequest,
)

router = APIRouter(
    route_class=LoggerRouteHandler,
    tags=["Claim Execution"],
)
auth_middleware = LaasUserAuthMiddleware()

assistant_table = get_assistant_table()


def validate_auth_context(auth_context: auth_schemas.AuthorizedLaasUserContext) -> None:
    """Validate authentication context has required fields"""
    if not auth_context.user_id:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Invalid User ID")


@router.post(
    "/claim-execution",
    response_model=ClaimExecutionResponse,
    status_code=http_status.HTTP_201_CREATED,
)
async def create_claim_execution(
    request: Request,
    execution_request: CreateClaimExecutionRequest,
    _=Depends(auth_middleware),
) -> ClaimExecutionResponse:
    """Create a new claim execution"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        from lexter_copilot.services.claim_execution.schemas import ClaimExecutionDB

        # Create ClaimExecutionDB for database storage
        execution_db = ClaimExecutionDB(
            claim_id=execution_request.claim_id,
            execution_id=execution_request.input.execution_id,
            status=ClaimExecutionStatus.ACCEPTED,
            input=execution_request.input,
        )

        execution_crud.insert_claim_execution(assistant_table, execution_db)

        return ClaimExecutionResponse(
            claim_id=execution_db.claim_id,
            execution_id=execution_db.execution_id,
            status=execution_db.status,
            timestamp=execution_db.timestamp,
            error=execution_db.error,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating claim execution: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create claim execution",
        )


@router.get(
    "/claim-executions/claim/{claim_id}",
    response_model=GetClaimExecutionsResponse,
    status_code=http_status.HTTP_200_OK,
)
async def get_claim_executions_by_claim(
    request: Request,
    claim_id: str,
    limit: int = Query(default=100, ge=1, le=1000),
    encoded_last_evaluated_key: Optional[str] = Query(default=None, description="Base64 encoded last evaluated key for pagination"),
    _=Depends(auth_middleware),
) -> GetClaimExecutionsResponse:
    """Get all executions for a specific claim"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Decode last_evaluated_key if provided
        last_evaluated_key = None
        if encoded_last_evaluated_key:
            try:
                last_evaluated_key = json.loads(base64.b64decode(encoded_last_evaluated_key).decode("utf-8"))
            except Exception:
                raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Invalid last_evaluated_key format")

        response = execution_crud.get_claim_executions_by_claim(
            table=assistant_table, claim_id=claim_id, limit=limit, last_evaluated_key=last_evaluated_key
        )

        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting claim executions for claim {claim_id}: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim executions",
        )


@router.get(
    "/claim-executions/status/{status}",
    response_model=GetClaimExecutionsResponse,
    status_code=http_status.HTTP_200_OK,
)
async def get_claim_executions_by_status(
    request: Request,
    status: ClaimExecutionStatus,
    limit: int = Query(default=100, ge=1, le=1000),
    last_evaluated_key: Optional[str] = Query(default=None, description="Base64 encoded last evaluated key for pagination"),
    _=Depends(auth_middleware),
) -> GetClaimExecutionsResponse:
    """Get all executions by status"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Decode last_evaluated_key if provided
        decoded_key = None
        if last_evaluated_key:
            try:
                decoded_key = json.loads(base64.b64decode(last_evaluated_key).decode("utf-8"))
            except Exception:
                raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail="Invalid last_evaluated_key format")

        response = execution_crud.get_claim_executions_by_status(table=assistant_table, status=status, limit=limit, last_evaluated_key=decoded_key)

        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting claim executions by status {status}: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim executions",
        )


@router.get(
    "/claim-execution/{claim_id}/{execution_id}",
    response_model=Optional[ClaimExecutionResponse],
    status_code=http_status.HTTP_200_OK,
)
async def get_claim_execution(
    request: Request,
    claim_id: str,
    execution_id: str,
    _=Depends(auth_middleware),
) -> Optional[ClaimExecutionResponse]:
    """Get a specific claim execution"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        execution = execution_crud.get_claim_execution(assistant_table, claim_id, execution_id)

        if not execution:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Claim execution not found",
            )

        return ClaimExecutionResponse(
            claim_id=execution.claim_id,
            execution_id=execution.execution_id,
            status=execution.status,
            timestamp=execution.timestamp,
            error=execution.error,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting claim execution {execution_id} for claim {claim_id}: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim execution",
        )


@router.patch(
    "/claim-execution/{claim_id}/{execution_id}/status",
    response_model=bool,
    status_code=http_status.HTTP_200_OK,
)
async def update_claim_execution_status(
    request: Request,
    claim_id: str,
    execution_id: str,
    update_data: UpdateClaimExecutionStatusRequest,
    _=Depends(auth_middleware),
) -> bool:
    """Update the status of a claim execution"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        success = execution_crud.update_claim_execution_status(
            table=assistant_table,
            claim_id=claim_id,
            execution_id=execution_id,
            status=update_data.status,
            error=update_data.error,
        )

        if not success:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Claim execution not found or update failed",
            )

        return success
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating claim execution status: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update claim execution status",
        )


@router.delete(
    "/claim-execution/{claim_id}/{execution_id}",
    response_model=bool,
    status_code=http_status.HTTP_200_OK,
)
async def delete_claim_execution(
    request: Request,
    claim_id: str,
    execution_id: str,
    _=Depends(auth_middleware),
) -> bool:
    """Delete a claim execution"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        success = execution_crud.delete_claim_execution(assistant_table, claim_id, execution_id)

        if not success:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Claim execution not found or delete failed",
            )

        return success
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting claim execution: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete claim execution",
        )


@router.delete(
    "/claim-executions/claim/{claim_id}",
    response_model=bool,
    status_code=http_status.HTTP_200_OK,
)
async def delete_claim_executions_by_claim(
    request: Request,
    claim_id: str,
    _=Depends(auth_middleware),
) -> bool:
    """Delete all executions for a specific claim"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        success = execution_crud.delete_claim_executions_by_claim(assistant_table, claim_id)

        if not success:
            raise HTTPException(
                status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete claim executions",
            )

        return success
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting claim executions for claim {claim_id}: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete claim executions",
        )


# Basic auth endpoints for internal use


@router.get(
    "/basic-auth/claim-execution/{claim_id}/{execution_id}",
    response_model=Optional[ClaimExecutionResponse],
    status_code=http_status.HTTP_200_OK,
)
async def get_claim_execution_basic_auth(
    claim_id: str,
    execution_id: str,
    _=Depends(check_auth),
) -> Optional[ClaimExecutionResponse]:
    """Get a specific claim execution with basic auth"""
    try:
        execution = execution_crud.get_claim_execution(assistant_table, claim_id, execution_id)

        if not execution:
            return None

        return ClaimExecutionResponse(
            claim_id=execution.claim_id,
            execution_id=execution.execution_id,
            status=execution.status,
            timestamp=execution.timestamp,
            error=execution.error,
        )
    except Exception as e:
        logger.error(f"Error getting claim execution with basic auth: {str(e)}")
        return None


@router.get(
    "/basic-auth/claim-executions/status/{status}",
    response_model=GetClaimExecutionsResponse,
    status_code=http_status.HTTP_200_OK,
)
async def get_claim_executions_by_status_basic_auth(
    status: ClaimExecutionStatus,
    limit: int = Query(default=100, ge=1, le=1000),
    _=Depends(check_auth),
) -> GetClaimExecutionsResponse:
    """Get all executions by status with basic auth"""
    try:
        response = execution_crud.get_claim_executions_by_status(table=assistant_table, status=status, limit=limit)

        return response
    except Exception as e:
        logger.error(f"Error getting claim executions by status with basic auth: {str(e)}")
        return GetClaimExecutionsResponse(Items=[], Count=0, ScannedCount=0)
