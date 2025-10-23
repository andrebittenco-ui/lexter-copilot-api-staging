from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from lexter_copilot.external_services.bsp_server.schemas import message as msg_schemas


class ChatMode(str, Enum):
    AI = "ai"
    MANUAL = "manual"
    AI_PAUSED_FOR_CURRENT_TICKET = "ai_paused_for_current_ticket"


class ChatStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class LeadStage(str, Enum):
    TRIAGEM = "Triagem"
    EM_FECHAMENTO_COMERCIAL = "Em fechamento comercial"
    EM_INSTRUCAO_CASO_ADMINISTRATIVO = "Em instrução do caso administrativo"
    EM_PROTOCOLO_ADMINISTRATIVO = "Em protocolo administrativo"
    EM_PROCESSO_ADMINISTRATIVO = "Em processo administrativo"
    INDEFERIMENTO_ADMINISTRATIVO = "Indeferimento administrativo"
    RENEGOCIACAO_COMERCIAL = "Renegociação comercial"
    EM_INSTRUCAO_CASO_JUDICIAL = "Em instrução do caso judicial"
    EM_PROTOCOLO_JUDICIAL = "Em protocolo judicial"
    EM_PROCESSO_JUDICIAL = "Em processo judicial"
    INDEFERIMENTO_JUDICIAL = "Indeferimento judicial"
    EM_EXECUCAO_JUDICIAL = "Em execução judicial"
    EM_COBRANCA = "Em cobrança"
    ABANDONADO = "Abandonado"


class Chat(BaseModel):
    """
    Schema representing a chat from the BSP server.
    Based on the ChatProps interface from the frontend.
    """

    company_id: str = Field(alias="companyId")
    end_client_number: str = Field(alias="endClientNumber", description="End client phone number")
    status: ChatStatus = Field(description="Chat status")
    last_end_client_message_date: Optional[int] = Field(default=None, alias="lastEndClientMessageDate")
    last_lawyer_message_date: Optional[int] = Field(default=None, alias="lastLawyerMessageDate")
    last_agent_message_date: Optional[int] = Field(default=None, alias="lastAgentMessageDate")
    created_at: int = Field(alias="createdAt")
    applicant_name: Optional[str] = Field(default=None, alias="applicantName")
    case_summary_lawyer: Optional[str] = Field(default=None, alias="caseSummaryLawyer")
    last_agent_name: Optional[str] = Field(default=None, alias="lastAgentName")
    lawyer_chat: Optional[bool] = Field(default=None, alias="lawyerChat")
    chat_mode_changed_at: Optional[int] = Field(default=None, alias="chatModeChangedAt")
    chat_mode_changed_by_user_id: Optional[str] = Field(default=None, alias="chatModeChangedByUserId")
    chat_mode: ChatMode = Field(alias="chatMode")
    archived_status_changed_at: Optional[int] = Field(default=None, alias="archivedStatusChangedAt")
    archived_status_changed_by_user_id: Optional[str] = Field(default=None, alias="archivedStatusChangedByUserId")
    conversion_id: Optional[str] = Field(default=None, alias="conversionId")
    unanswered_messages_count: Optional[int] = Field(
        default=None, alias="unansweredMessagesCount", description="-1 means chat was manually marked as unanswered"
    )
    assigned_user_ids: Optional[List[str]] = Field(default=None, alias="assignedUserIds")
    lead_stage: Optional[str] = Field(default=None, alias="leadStage", description="Stage of the lead (e.g., Initial Contact, Signed Contract)")
    legal_matter_type: Optional[str] = Field(default=None, alias="legalMatterType", description="Type of legal matter")
    legal_matter_category: Optional[str] = Field(default=None, alias="legalMatterCategory", description="Category of legal matter")
    case_notes: Optional[str] = Field(default=None, alias="caseNotes")
    action_items: Optional[str] = Field(default=None, alias="actionItems")
    docs_to_ask: Optional[str] = Field(default=None, alias="docsToAsk")
    is_hidden: Optional[bool] = Field(default=None, alias="isHidden")
    last_message: Optional[msg_schemas.Message] = Field(default=None, alias="lastMessage")

    class Config:
        populate_by_name = True
        extra = "allow"  # Changed from "ignore" to "allow" to keep extra fields


class UpdateChatFields(BaseModel):
    """Schema for fields that can be updated in a chat."""

    status: Optional[ChatStatus] = None
    applicant_name: Optional[str] = Field(default=None, alias="applicantName")
    chat_mode: Optional[ChatMode] = Field(default=None, alias="chatMode")
    assigned_user_ids: Optional[List[str]] = Field(default=None, alias="assignedUserIds")
    lead_stage: Optional[str] = Field(default=None, alias="leadStage")
    legal_matter_type: Optional[str] = Field(default=None, alias="legalMatterType")
    legal_matter_category: Optional[str] = Field(default=None, alias="legalMatterCategory")
    case_notes: Optional[str] = Field(default=None, alias="caseNotes")
    action_items: Optional[str] = Field(default=None, alias="actionItems")
    tag_ids: Optional[List[str]] = Field(default=None, alias="tagIds")

    class Config:
        populate_by_name = True


class UpdateChatOptions(BaseModel):
    """Options for updating a chat."""

    reason: Optional[str] = None
    reason_details: Optional[str] = Field(default=None, alias="reasonDetails")

    class Config:
        populate_by_name = True


class UpdateChat(BaseModel):
    """Schema for updating a chat."""

    company_id: str = Field(alias="companyId")
    applicant_phone_number: str = Field(alias="applicantPhoneNumber")
    update_fields: UpdateChatFields = Field(alias="updateFields")
    options: Optional[UpdateChatOptions] = None

    class Config:
        populate_by_name = True


class UpdateLeadStage(BaseModel):
    """Schema for updating a chat's lead stage."""

    company_id: str = Field(alias="companyId")
    applicant_phone_number: str = Field(alias="applicantPhoneNumber")
    lead_stage: LeadStage = Field(alias="leadStage")
    options: UpdateChatOptions

    class Config:
        populate_by_name = True


class GetCompanyChatsParams(BaseModel):
    """Schema for getting chats by company with filters and pagination."""

    company_id: str = Field(alias="companyId", description="Company ID to filter chats")
    limit: Optional[int] = Field(default=None, ge=1, le=100, description="Maximum number of chats to return")
    last_evaluated_key: Optional[Dict[str, Any]] = Field(default=None, alias="lastEvaluatedKey", description="Pagination key")
    with_media_signed_url: Optional[bool] = Field(default=None, alias="withMediaSignedUrl", description="Include signed URLs for media")
    assigned_user_ids: Optional[List[str]] = Field(default=None, alias="assignedUserIds")
    exclude_assigned_user_ids: Optional[List[str]] = Field(default=None, alias="excludeAssignedUserIds")
    lead_stages: Optional[List[str]] = Field(default=None, alias="leadStages")
    chat_modes: Optional[List[ChatMode]] = Field(default=None, alias="chatModes")
    statuses: Optional[List[ChatStatus]] = Field(default=None, alias="statuses")
    tag_ids: Optional[List[str]] = Field(default=None, alias="tagIds")
    ignore_hidden: Optional[bool] = Field(default=None, alias="ignoreHidden")

    class Config:
        populate_by_name = True


class GetCompanyChatsResponse(BaseModel):
    """Response schema for getting chats by company."""

    chats: List[Chat] = Field(description="List of chats")
    last_evaluated_key: Optional[Dict[str, Any]] = Field(default=None, alias="lastEvaluatedKey", description="Pagination key for next page")
    count: Optional[int] = Field(default=None, description="Total number of chats returned")

    class Config:
        populate_by_name = True
