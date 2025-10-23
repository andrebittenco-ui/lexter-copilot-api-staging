from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel

from lexter_copilot.auth import schemas as auth_schemas
from lexter_copilot.auth.middleware import AdminAuthMiddleware
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.core.router import LoggerRouteHandler
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.schemas import qa as qa_schemas

router = APIRouter(prefix="/qa", route_class=LoggerRouteHandler)
auth_middleware = AdminAuthMiddleware()

LEXTER_COMPANY_ID = "lexter"


class TagUpdateRequest(BaseModel):
    """Request model for tag updates"""

    update_fields: dict


def validate_auth_context(auth_context: auth_schemas.AuthorizedAdminContext) -> None:
    """Validate authentication context has required fields"""
    if not auth_context.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid User ID")


@router.get(
    "/tags/{tag_id}",
    response_model=Optional[qa_schemas.TagDefinition],
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def get_tag(request: Request, tag_id: str, _=Depends(auth_middleware)) -> qa_schemas.TagDefinition:
    """Get a tag by ID"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        tag = qa_crud.get_tag_definition_by_id(qa_table, tag_id)
        if not tag:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag not found")
        return tag
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tag {tag_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve tag")


@router.get(
    "/tags",
    response_model=List[qa_schemas.TagDefinition],
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def get_company_tags(request: Request, _=Depends(auth_middleware)) -> List[qa_schemas.TagDefinition]:
    """Get all tags"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        return qa_crud.get_company_tags(qa_table, LEXTER_COMPANY_ID)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting company tags: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve tags")


@router.post(
    "/tags",
    tags=["QA"],
    status_code=status.HTTP_201_CREATED,
)
async def create_tag(request: Request, tag: qa_schemas.TagDefinitionDB, _=Depends(auth_middleware)) -> dict:
    """Create a new tag"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        tag.company_id = LEXTER_COMPANY_ID
        qa_table = get_qa_table()
        qa_crud.insert_tag_definition(qa_table, tag)
        return {"message": "Tag created successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating tag: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to create tag")


@router.put(
    "/tags/{tag_id}",
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def update_tag(request: Request, tag_id: str, body: TagUpdateRequest, _=Depends(auth_middleware)) -> dict:
    """Update an existing tag"""
    try:
        logger.info(f"Request body: {body}")
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        result = qa_crud.update_tag_definition(qa_table, tag_id, body.update_fields)
        return {"message": "Tag updated successfully", "updated_fields": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating tag {tag_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to update tag")


@router.delete(
    "/tags/{tag_name}",
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def delete_tag(request: Request, tag_name: str, _=Depends(auth_middleware)) -> dict:
    """Delete a tag"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        try:
            qa_crud.delete_tag_definition(qa_table, LEXTER_COMPANY_ID, tag_name)
            return {"message": "Tag deleted successfully"}
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        except Exception as e:
            logger.error(f"Error deleting tag {tag_name}: {str(e)}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to delete tag")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in delete_tag: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred")


# Ticket Tag Operations


@router.get(
    "/tickets/{ticket_id}/tags",
    response_model=List[qa_schemas.TicketTag],
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def get_ticket_tags(request: Request, ticket_id: str, _=Depends(auth_middleware)) -> List[qa_schemas.TicketTag]:
    """Get all tags for a ticket"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        return qa_crud.get_ticket_tags(qa_table, ticket_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tags for ticket {ticket_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve ticket tags")


@router.get(
    "/tickets/tags/{tag_id}",
    response_model=List[qa_schemas.TicketTag],
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def get_tickets_by_tag(request: Request, tag_id: str, _=Depends(auth_middleware)) -> List[qa_schemas.TicketTag]:
    """Get all tickets with a specific tag"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        return qa_crud.get_tickets_by_tag(qa_table, tag_id, LEXTER_COMPANY_ID)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting tickets for tag {tag_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to retrieve tickets by tag")


@router.post(
    "/tickets/{ticket_id}/tags",
    tags=["QA"],
    status_code=status.HTTP_201_CREATED,
)
async def create_ticket_tag(request: Request, ticket_id: str, tag: qa_schemas.TicketTagDB, _=Depends(auth_middleware)) -> dict:
    """Add a tag to a ticket"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        tag.ticket_id = ticket_id
        tag.company_id = LEXTER_COMPANY_ID
        tag.tagger_id = auth_context.user_id

        qa_table = get_qa_table()
        qa_crud.insert_ticket_tag(qa_table, tag)
        return {"message": "Tag added to ticket successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding tag to ticket {ticket_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to add tag to ticket")


@router.delete(
    "/tickets/{ticket_id}/tags/{tag_id}",
    tags=["QA"],
    status_code=status.HTTP_200_OK,
)
async def delete_ticket_tag(request: Request, ticket_id: str, tag_id: str, _=Depends(auth_middleware)) -> dict:
    """Remove a tag from a ticket"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        qa_table = get_qa_table()
        qa_crud.delete_ticket_tag(qa_table, ticket_id, tag_id)
        return {"message": "Tag removed from ticket successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing tag {tag_id} from ticket {ticket_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to remove tag from ticket")
