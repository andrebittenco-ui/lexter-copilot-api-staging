from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class ClaimFile(BaseModel):
    id: str
    claim_id: str = Field(alias="claimId")
    partner_id: str = Field(alias="partnerId")
    name: str = Field(alias="name")
    size: Optional[int] = Field(alias="size", default=None)
    message_id: Optional[str] = Field(alias="messageId", default=None)
    document_id: str = Field(alias="documentId")
    origin: str = Field(alias="origin")
    classification: Optional[str] = Field(alias="classification", default=None)
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class Pagination(BaseModel):
    page: int = Field(alias="page")
    limit: int = Field(alias="limit")
    total_items: int = Field(alias="totalItems")
    total_pages: int = Field(alias="totalPages")


class GetClaimFilesParams(BaseModel):
    page: Optional[str] = None
    limit: Optional[str] = None


class ClaimFilesListResponse(BaseModel):
    data: List[ClaimFile]
    pagination: Pagination
