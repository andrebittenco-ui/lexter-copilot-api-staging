from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field

from lexter_copilot.schemas.base import BaseModel_


class DocumentType(str, Enum):
    """Document type options"""

    IDENTIFICATION = "identification"
    MEDICAL_REPORT = "medical_report"
    SOCIAL_REGISTRY = "social_registry"
    PROOF_OF_RESIDENCE = "proof_of_residence"
    WORK_RECORD = "work_record"
    COURT_DECISION = "court_decision"


class RequiredDocumentStatus(str, Enum):
    """Required document status options"""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class DocumentEntryStatus(str, Enum):
    """Document entry status options"""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Author(BaseModel):
    """Author or assignee information"""

    id: str
    name: str


class DocumentEntry(BaseModel):
    """Document entry attached to a required document"""

    document_entry_id: str = Field(alias="documentEntryId")
    required_document_id: str = Field(alias="requiredDocumentId")
    document_id: str = Field(alias="documentId")
    status: DocumentEntryStatus
    author: Author
    assignee: Optional[Author] = None
    validated_at: Optional[str] = Field(alias="validatedAt", default=None)
    notes: Optional[str] = None
    created_at: str = Field(alias="createdAt")
    updated_at: str = Field(alias="updatedAt")


class RequiredDocument(BaseModel):
    """Required document model"""

    required_document_id: str = Field(alias="requiredDocumentId")
    claim_id: str = Field(alias="claimId")
    name: str
    document_type: DocumentType = Field(alias="documentType")
    is_mandatory: bool = Field(alias="isMandatory")
    status: RequiredDocumentStatus
    description: Optional[str] = None
    entries: List[DocumentEntry]
    notes: Optional[str] = None
    created_at: str = Field(alias="createdAt")
    updated_at: str = Field(alias="updatedAt")


class CreateRequiredDocumentRequest(BaseModel_):
    """Request model for creating a required document"""

    claim_id: str = Field(alias="claimId")
    name: str
    document_type: DocumentType = Field(alias="documentType")
    is_mandatory: bool = Field(alias="isMandatory", default=True)
    description: Optional[str] = None
    notes: Optional[str] = None


class UpdateNotesRequest(BaseModel_):
    """Request model for updating required document notes"""

    notes: Optional[str] = None


class CreateDocumentEntryRequest(BaseModel_):
    """Request model for creating a document entry"""

    document_id: str = Field(alias="documentId")
    notes: Optional[str] = None


class ValidateDocumentEntryRequest(BaseModel_):
    """Request model for validating a document entry"""

    notes: Optional[str] = None


class RequiredDocumentFilters(BaseModel):
    """Filters for required documents list"""

    status: Optional[RequiredDocumentStatus] = None
    document_type: Optional[DocumentType] = Field(alias="documentType", default=None)
    is_mandatory: Optional[bool] = Field(alias="isMandatory", default=None)


class RequiredDocumentPagination(BaseModel):
    """Pagination for required documents list"""

    page: int = Field(default=1)
    limit: int = Field(default=50)


class RequiredDocumentsPagination(BaseModel):
    """Pagination response for required documents list"""

    page: int
    limit: int
    total: int
    total_pages: int = Field(alias="totalPages")


class GetRequiredDocumentsParams(BaseModel):
    """Query parameters for listing required documents"""

    # Filters
    status: Optional[str] = None
    document_type: Optional[str] = Field(alias="documentType", default=None)
    is_mandatory: Optional[bool] = Field(alias="isMandatory", default=None)

    # Pagination
    page: Optional[str] = "1"
    limit: Optional[str] = "50"


class RequiredDocumentsListResponse(BaseModel):
    """Response model for required documents list"""

    items: List[RequiredDocument]
    pagination: RequiredDocumentsPagination
