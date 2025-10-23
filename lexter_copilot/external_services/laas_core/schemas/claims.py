from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, HttpUrl

from lexter_copilot.external_services.laas_core.schemas.conversations import Message
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.schemas.base import BaseModel_


class ClaimStatus(str, Enum):
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"
    PENDING_APPROVAL = "PENDING_APPROVAL"


class ClaimStage(str, Enum):
    SCREENING = "SCREENING"  # Triagem
    COMMERCIAL_CLOSURE = "COMMERCIAL_CLOSURE"  # Em fechamento comercial
    ADMINISTRATIVE_CASE_INSTRUCTION = "ADMINISTRATIVE_CASE_INSTRUCTION"  # Em instrução do caso administrativo
    ADMINISTRATIVE_FILING = "ADMINISTRATIVE_FILING"  # Protocolo administrativo (entrega do processo ao órgão responsável)
    IN_ADMINISTRATIVE_PROCESS = "IN_ADMINISTRATIVE_PROCESS"  # Em processo administrativo
    ADMINISTRATIVE_REJECTION = "ADMINISTRATIVE_REJECTION"  # Indeferimento administrativo
    COMMERCIAL_RENEGOTIATION = "COMMERCIAL_RENEGOTIATION"  # Renegociação comercial
    JUDICIAL_CASE_INSTRUCTION = "JUDICIAL_CASE_INSTRUCTION"  # Em instrução do caso judicial
    JUDICIAL_FILING = "JUDICIAL_FILING"  # Protocolo judicial (ajuizamento da ação)
    IN_JUDICIAL_PROCESS = "IN_JUDICIAL_PROCESS"  # Em processo judicial
    JUDICIAL_REJECTION = "JUDICIAL_REJECTION"  # Indeferimento judicial
    IN_JUDICIAL_EXECUTION = "IN_JUDICIAL_EXECUTION"  # Em execução judicial
    IN_COLLECTION = "IN_COLLECTION"  # Em cobrança
    ABANDONED = "ABANDONED"  # Abandonado


# Mapping of ClaimStage enum to human-readable descriptions
CLAIM_STAGE_DESCRIPTIONS = {
    ClaimStage.SCREENING: "Triagem",
    ClaimStage.COMMERCIAL_CLOSURE: "Em fechamento comercial",
    ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION: "Em instrução do caso administrativo",
    ClaimStage.ADMINISTRATIVE_FILING: "Protocolo administrativo (entrega do processo ao órgão responsável)",
    ClaimStage.IN_ADMINISTRATIVE_PROCESS: "Em processo administrativo",
    ClaimStage.ADMINISTRATIVE_REJECTION: "Indeferimento administrativo",
    ClaimStage.COMMERCIAL_RENEGOTIATION: "Renegociação comercial",
    ClaimStage.JUDICIAL_CASE_INSTRUCTION: "Em instrução do caso judicial",
    ClaimStage.JUDICIAL_FILING: "Protocolo judicial (ajuizamento da ação)",
    ClaimStage.IN_JUDICIAL_PROCESS: "Em processo judicial",
    ClaimStage.JUDICIAL_REJECTION: "Indeferimento judicial",
    ClaimStage.IN_JUDICIAL_EXECUTION: "Em execução judicial",
    ClaimStage.IN_COLLECTION: "Em cobrança",
    ClaimStage.ABANDONED: "Abandonado",
}


def get_stage_description(stage: ClaimStage) -> str:
    """Retorna a descrição legível da etapa do claim."""
    return CLAIM_STAGE_DESCRIPTIONS.get(stage, stage.value)


class ClaimType(str, Enum):
    ELDERLY = "ELDERLY"
    PCD = "PCD"
    OTHER = "OTHER"


class BenefitType(str, Enum):
    BPC_LOAS = "BPC_LOAS"
    AIRLINE_DISPUTE = "AIRLINE_DISPUTE"
    RETIREMENT_BY_CONTRIBUTION = "RETIREMENT_BY_CONTRIBUTION"
    RETIREMENT_BY_AGE = "RETIREMENT_BY_AGE"
    SPECIAL_RETIREMENT = "SPECIAL_RETIREMENT"
    MATERNITY_SALARY = "MATERNITY_SALARY"
    DEATH_PENSION = "DEATH_PENSION"
    RECLUSION_AID = "RECLUSION_AID"
    DISABILITY_AID = "DISABILITY_AID"
    ACCIDENT_AID = "ACCIDENT_AID"
    DISABILITY_RETIREMENT = "DISABILITY_RETIREMENT"
    OTHER = "OTHER"


class Requester(BaseModel):
    external_id: Optional[str] = Field(None, alias="externalId")
    name: str
    phone: Optional[str] = None
    marital_status: Optional[str] = Field(None, alias="maritalStatus")
    occupation: Optional[str] = None
    cpf: Optional[str] = None
    rg: Optional[str] = None
    email: Optional[EmailStr] = None
    street_name: Optional[str] = Field(None, alias="streetName")
    house_number: Optional[str] = Field(None, alias="houseNumber")
    neighborhood: Optional[str] = None
    zip_code: Optional[str] = Field(None, alias="zipCode")
    city: Optional[str] = None
    state: Optional[str] = None

    class Config:
        populate_by_name = True


class Assignee(BaseModel):
    id: str
    name: str


class NullableAssignee(BaseModel):
    """Assignee class that allows null values for singular assignee field."""
    id: Optional[str] = None
    name: Optional[str] = None


class Tag(BaseModel):
    name: str
    slug: str
    color: Optional[str] = None


class Abandonment(BaseModel):
    reason: str
    date: str
    previous_stage: ClaimStage = Field(alias="previousStage")

    class Config:
        populate_by_name = True


class Platform(str, Enum):
    META = "meta"
    GOOGLE = "google"
    NOSSODIREITO = "nossodireito"


class LeadSource(BaseModel):
    platform: Platform
    conversion_id: str = Field(alias="conversionId")
    utm_data: Optional[dict[str, str]] = Field(None, alias="utmData")
    reported_events: Optional[dict[str, str]] = Field(None, alias="reportedEvents")

    class Config:
        populate_by_name = True


class StageChangeReason(BaseModel):
    """Schema for stage change reasons tracking."""
    stage: ClaimStage
    date: str
    reasons: List[str]
    previous_stage: ClaimStage = Field(alias="previousStage")

    class Config:
        populate_by_name = True


class Claim(BaseModel):
    id: str
    partner_id: str = Field(alias="partnerId")
    stage: ClaimStage
    status: ClaimStatus
    type: Optional[ClaimType] = None
    benefit: Optional[BenefitType] = None
    requester: Requester
    assignee: Optional[NullableAssignee] = None
    assignees: List[Assignee] = []
    conversion_id: Optional[str] = Field(None, alias="conversionId")
    created_at: str = Field(alias="createdAt")
    first_contact: Optional[str] = Field(None, alias="firstContact")
    last_contact: Optional[str] = Field(None, alias="lastContact")
    last_received_message_at: Optional[str] = Field(None, alias="lastReceivedMessageAt")
    last_sent_message_at: Optional[str] = Field(None, alias="lastSentMessageAt")
    tags: List[Tag] = []
    unread_messages: bool = Field(False, alias="unreadMessages")
    unresponded_messages: bool = Field(False, alias="unrespondedMessages")
    unread_count: int = Field(0, alias="unreadCount")
    lead_source: Optional[LeadSource] = Field(None, alias="leadSource")
    partner_channel_id: Optional[str] = Field(None, alias="partnerChannelId")
    abandonment: Optional[Abandonment] = None
    stage_change_reasons: List[StageChangeReason] = Field([], alias="stageChangeReasons")
    ai_enabled: bool = Field(True, alias="aiEnabled")
    last_note_content: Optional[str] = Field(None, alias="lastNoteContent")
    last_message: Optional[Message] = Field(None, alias="lastMessage")
    current_agent: Optional[str] = Field(None, alias="currentAgent")
    stage_updated_at: Optional[str] = Field(None, alias="stageUpdatedAt")
    google_drive_link: Optional[HttpUrl] = Field(None, alias="googleDriveLink")
    medical_evaluation_date: Optional[str] = Field(None, alias="medicalEvaluationDate")
    social_evaluation_date: Optional[str] = Field(None, alias="socialEvaluationDate")
    signed_documents: Optional[Dict[str, str]] = Field(None, alias="signedDocuments")
    clickup_link: Optional[HttpUrl] = Field(None, alias="clickupLink")

    class Config:
        populate_by_name = True


class Pagination(BaseModel):
    page: int
    limit: int
    total_items: int = Field(alias="totalItems")
    total_pages: int = Field(alias="totalPages")

    class Config:
        populate_by_name = True


class GetClaimsParams(BaseModel):
    page: Optional[str] = None
    limit: Optional[str] = None
    sort_by: Optional[str] = Field(None, alias="sortBy")
    sort_order: Optional[str] = Field(None, alias="sortOrder")
    status: Optional[str] = None
    stage: Optional[str] = None
    type: Optional[str] = None
    benefit: Optional[str] = None
    assignee_id: Optional[str] = Field(None, alias="assigneeId")
    partner_id: Optional[str] = Field(None, alias="partnerId")
    tags: Optional[str] = None
    created_at_start: Optional[str] = Field(None, alias="createdAtStart")
    created_at_end: Optional[str] = Field(None, alias="createdAtEnd")
    last_contact_start: Optional[str] = Field(None, alias="lastContactStart")
    last_contact_end: Optional[str] = Field(None, alias="lastContactEnd")
    unresponded_messages: Optional[str] = Field(None, alias="unrespondedMessages")
    ai_enabled: Optional[str] = Field(None, alias="aiEnabled")
    search_term: Optional[str] = Field(None, alias="searchTerm")

    class Config:
        populate_by_name = True


class ClaimsListResponse(BaseModel):
    data: List[Claim]
    meta: Pagination


class UpdateRequesterRequest(BaseModel_):
    name: Optional[str] = None
    phone_number: Optional[str] = Field(None, alias="phoneNumber")
    marital_status: Optional[str] = Field(None, alias="maritalStatus")
    occupation: Optional[str] = None
    cpf: Optional[str] = None
    rg: Optional[str] = None
    email: Optional[EmailStr] = None
    street_name: Optional[str] = Field(None, alias="streetName")
    house_number: Optional[str] = Field(None, alias="houseNumber")
    neighborhood: Optional[str] = None
    zip_code: Optional[str] = Field(None, alias="zipCode")
    city: Optional[str] = None
    state: Optional[str] = None
    overwrite: Optional[bool] = None

    class Config:
        extra = "ignore"  # Allows additional fields without validation errors


class UpdateClaimStageRequest(BaseModel_):
    """Request schema for updating claim stage."""

    stage: ClaimStage


class AbandonClaimRequest(BaseModel_):
    """Request schema for abandoning a claim."""

    reason: str


class ClaimSignableDocumentType(str, Enum):
    CONTRACT = "CONTRACT"  # Contrato de prestação de serviços
    PROXY = "PROXY"  # Procuração


CLAIM_SIGNABLE_DOCUMENT_TYPE_LABELS: Dict[ClaimSignableDocumentType, str] = {
    ClaimSignableDocumentType.CONTRACT: "Contrato de prestação de serviços",
    ClaimSignableDocumentType.PROXY: "Procuração",
}


class SignableDocumentSignature(BaseModel):
    external_id: str = Field(..., alias="externalId")
    created_at: str = Field(..., alias="createdAt")
    signed_at: Optional[str] = Field(None, alias="signedAt")


class SignableDocument(BaseModel):
    name: str
    external_id: str = Field(..., alias="externalId")
    signature: SignableDocumentSignature
    type: ClaimSignableDocumentType = Field(..., alias="type")

    class Config:
        populate_by_name = True
        validate_by_name = True


class UpdateSignableDocumentNameRequest(BaseModel_):
    """Request schema for updating signable document name."""

    name: str


class CreateClaimRequester(BaseModel):
    """Requester schema for claim creation with external_id as required field."""

    external_id: str = Field(alias="externalId", default_factory=get_uuid_str)
    name: str
    phone_number: Optional[str] = Field(None, alias="phoneNumber")
    marital_status: Optional[str] = Field(None, alias="maritalStatus")
    occupation: Optional[str] = None
    cpf: Optional[str] = None
    rg: Optional[str] = None
    email: Optional[EmailStr] = None
    street_name: Optional[str] = Field(None, alias="streetName")
    house_number: Optional[str] = Field(None, alias="houseNumber")
    neighborhood: Optional[str] = None
    zip_code: Optional[str] = Field(None, alias="zipCode")
    city: Optional[str] = None
    state: Optional[str] = None

    class Config:
        populate_by_name = True


class CreateClaimRequest(BaseModel_):
    """Request schema for creating a new claim."""

    partner_id: str = Field(alias="partnerId")
    requester: CreateClaimRequester
    type: Optional[ClaimType] = None
    benefit: Optional[BenefitType] = None
    lead_source: Optional[LeadSource] = Field(None, alias="leadSource")
    partner_channel_id: Optional[str] = Field(None, alias="partnerChannelId")
    created_at: Optional[str] = Field(None, alias="createdAt")
    assignees: Optional[List[Assignee]] = None
