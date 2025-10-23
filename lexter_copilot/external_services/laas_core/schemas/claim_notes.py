from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ClaimNoteStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class Author(BaseModel):
    id: str
    name: str


class ClaimNote(BaseModel):
    id: str
    claim_id: str = Field(alias="claimId")
    content: str
    author: Author
    in_summary: bool = Field(alias="inSummary")
    status: ClaimNoteStatus
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class ClaimNotesMeta(BaseModel):
    total_items: int = Field(alias="totalItems")
    total_pages: int = Field(alias="totalPages")
    current_page: int = Field(alias="currentPage")
    items_per_page: int = Field(alias="itemsPerPage")
    has_next_page: bool = Field(alias="hasNextPage")
    has_previous_page: bool = Field(alias="hasPreviousPage")


class GetClaimNotesParams(BaseModel):
    author_id: Optional[str] = Field(None, alias="authorId")
    status: Optional[ClaimNoteStatus] = None
    in_summary: Optional[bool] = Field(None, alias="inSummary")
    search: Optional[str] = Field(None, alias="search")
    page: Optional[str] = Field(None, alias="page")
    limit: Optional[str] = Field(None, alias="limit")


class ClaimNotesListResponse(BaseModel):
    data: List[ClaimNote]
    meta: ClaimNotesMeta


class CreateClaimNoteRequest(BaseModel):
    content: str
    author: Author


class UpdateClaimNoteContentRequest(BaseModel):
    content: str
