from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from lexter_copilot.external_services.laas_core.schemas.templates import MessageTemplate
from lexter_copilot.schemas.base import BaseModel_


class MessageType(str, Enum):
    TEXT = "TEXT"
    IMAGE = "IMAGE"
    STICKER = "STICKER"
    DOCUMENT = "DOCUMENT"
    AUDIO = "AUDIO"
    VIDEO = "VIDEO"
    LOCATION = "LOCATION"
    CONTACT = "CONTACT"
    UNSUPPORTED = "UNSUPPORTED"


class SenderType(str, Enum):
    """Enum for different types of message senders in conversations."""

    APPLICANT = "APPLICANT"  # Client/applicant sending messages
    USER = "USER"  # Lawyer/staff user sending messages
    AI = "AI"  # AI assistant sending messages


class RequestSenderType(str, Enum):
    """Enum for sender types in send message requests."""

    USER = "USER"
    AI = "AI"


class SourceType(str, Enum):
    """Enum for message source types."""

    PARTNER_CHANNEL = "partner_channel"
    TASK = "task"


class PaginationDirection(str, Enum):
    FORWARD = "forward"
    BACKWARD = "backward"


class StatusDates(BaseModel):
    sent: Optional[datetime] = None
    delivered: Optional[datetime] = None
    read: Optional[datetime] = None
    failed: Optional[datetime] = None


class Phone(BaseModel):
    wa_id: Optional[str] = Field(default=None, alias="waId")
    phone: str

    class Config:
        populate_by_name = True


class Contact(BaseModel):
    phones: List[Phone]
    name: str


class Location(BaseModel):
    latitude: float
    longitude: float


class Media(BaseModel):
    id: Optional[str] = None
    document_id: str = Field(alias="documentId")
    file_name: str = Field(alias="fileName")
    mime_type: Optional[str] = Field(default=None, alias="mimeType")
    size: Optional[float] = None

    class Config:
        populate_by_name = True


class Reaction(BaseModel):
    whatsapp_reaction_id: str = Field(alias="whatsappReactionId")
    emoji: str
    timestamp: int

    class Config:
        populate_by_name = True


class ErrorDetails(BaseModel):
    code: int
    message: str
    details: Optional[str] = None


class MessageBase(BaseModel):
    """Base schema for messages from the LAAS Core API."""

    id: str = Field(..., description="ID da mensagem")
    partner_id: str = Field(..., alias="partnerId", description="ID do parceiro")
    claim_id: str = Field(..., alias="claimId", description="ID da claim")
    user_id: Optional[str] = Field(default=None, alias="userId", description="ID do usuário que enviou a mensagem")
    sender: SenderType = Field(..., description="Tipo de remetente")
    body: Optional[str] = Field(default=None, description="Conteúdo da mensagem de texto")
    is_forwarded: Optional[bool] = Field(default=None, alias="isForwarded", description="Indica se a mensagem foi encaminhada")
    status_dates: StatusDates = Field(..., alias="statusDates", description="Histórico de status da mensagem com datas")
    type: MessageType = Field(..., description="Tipo de conteúdo da mensagem")
    reply_to_message_id: Optional[str] = Field(default=None, alias="replyToMessageId", description="ID da mensagem que está sendo respondida")
    agent_name: Optional[str] = Field(default=None, alias="agentName", description="Nome do agente de AI que enviou a mensagem")
    contacts: Optional[List[Contact]] = Field(default=None, description="Lista de contatos mencionados")
    location: Optional[Location] = Field(default=None, description="Coordenadas geográficas")
    reaction: Optional[Reaction] = Field(default=None, description="Informações da reação")
    error_details: Optional[ErrorDetails] = Field(default=None, alias="errorDetails", description="Detalhes do erro ocorrido")
    created_at: datetime = Field(..., alias="createdAt", description="Data de criação da mensagem")
    updated_at: datetime = Field(..., alias="updatedAt", description="Data da última atualização")
    transcription: Optional[str] = None
    timezone_name: str = Field(default="America/Sao_Paulo")
    skip_ai_trigger: Optional[bool] = Field(default=None, alias="skipAiTrigger", description="Indica se a mensagem deve pular o trigger de AI")
    langfuse_trace_id: Optional[str] = Field(default=None, alias="langfuseTraceId", description="ID da trace do Langfuse")

    @property
    def role(self) -> str:
        """Return the role of the message sender (user or assistant)."""
        if self.sender == SenderType.AI:
            return "assistant"
        elif self.sender == SenderType.USER:
            return "lawyer"
        else:
            return "user"

    @property
    def datetime_obj(self) -> datetime:
        """Return the timestamp as a datetime object in configured timezone."""
        import pytz

        tz = pytz.timezone(self.timezone_name)
        return self.created_at.astimezone(tz)

    @property
    def timestamp(self) -> int:
        """Return the timestamp as milliseconds since epoch."""
        return int(self.created_at.timestamp() * 1000)

    @property
    def timestamp_str(self) -> str:
        """Return the timestamp formatted with date and time in configured timezone."""
        return self.datetime_obj.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def content(self) -> str:
        """Return combined message content from body and transcription."""
        body = self.body or ""
        transcription = self.transcription or ""
        return (body + transcription).lower()

    def model_dump(self, **kwargs) -> Dict[str, Any]:
        """Override model_dump to include the role property."""
        data = super().model_dump(**kwargs)
        data["role"] = self.role
        data["timestamp_str"] = self.timestamp_str
        return data

    def model_dump_json(self, **kwargs) -> str:
        """Override model_dump_json to include the role property."""
        data = self.model_dump(**kwargs)
        import json

        return json.dumps(data, **{k: v for k, v in kwargs.items() if k != "exclude_none"})

    class Config:
        populate_by_name = True
        extra = "ignore"


class Message(MessageBase):
    """Schema representing a regular message."""

    media: Optional[Media] = None


class MediaMessage(MessageBase):
    """Schema representing a media message."""

    media: Media = Field(..., description="Media da mensagem")


class GetMessagesParams(BaseModel):
    claim_id: str = Field(..., alias="claimId", description="ID da claim para filtrar as mensagens")
    message_id: Optional[str] = Field(None, alias="messageId", description="ID da mensagem de referência para paginação")
    direction: PaginationDirection = Field(PaginationDirection.BACKWARD, description="Direção da paginação")
    limit: str = Field("20", description="Quantidade máxima de mensagens por página")

    class Config:
        populate_by_name = True


class GetMessagesResponse(BaseModel):
    messages: List[Message]
    next_message_id: Optional[str] = Field(default=None, alias="nextMessageId")

    class Config:
        populate_by_name = True


class SimulateRequesterMessageRequest(BaseModel_):
    """Schema for simulating a requester message request."""

    claim_id: str = Field(..., alias="claimId", description="ID da claim")
    reply_to_message_id: Optional[str] = Field(None, alias="replyToMessageId", description="ID da mensagem que esta sendo respondida")
    is_forwarded: Optional[bool] = Field(None, alias="isForwarded", description="Se a mensagem foi encaminhada")
    skip_ai_trigger: Optional[bool] = Field(True, alias="skipAiTrigger", description="Indica se a mensagem deve pular o trigger de AI")
    type: MessageType = Field(MessageType.TEXT, description="Tipo de mensagem")
    body: str = Field(..., description="Corpo da mensagem")


class SendMessageRequest(BaseModel_):
    """Schema for sending a message request."""

    claim_id: str = Field(..., alias="claimId", description="ID da claim")
    type: MessageType = Field(..., description="Tipo de mensagem")
    body: Optional[str] = Field(None, description="Corpo da mensagem se for do tipo TEXT")
    document_id: Optional[str] = Field(None, alias="documentId", description="ID do documento se for do tipo IMAGE, DOCUMENT, AUDIO ou VIDEO")
    reply_to_message_id: Optional[str] = Field(None, alias="replyToMessageId", description="ID da mensagem que esta sendo respondida")
    source_type: Optional[SourceType] = Field(SourceType.PARTNER_CHANNEL, alias="sourceType", description="Entidade de origem da mensagem")
    source_entity_id: Optional[str] = Field(
        None,
        alias="sourceEntityId",
        description="ID da entidade de origem da mensagem. Obrigatório quando sourceType for diferente de PARTNER_CHANNEL",
    )
    agent_name: Optional[str] = Field(None, alias="agentName", description="Nome do agente de AI que enviou a mensagem")
    template: Optional[MessageTemplate] = Field(None, description="Template da mensagem")
    skip_ai_trigger: Optional[bool] = Field(None, alias="skipAiTrigger", description="Indica se a mensagem deve pular o trigger de AI")
    skip_external_send: Optional[bool] = Field(
        False, alias="skipExternalSend", description="Indica se o envio real para o source externo deve ser pulado"
    )
    sender: Optional[RequestSenderType] = Field(RequestSenderType.AI, description="Remetente da mensagem")
    langfuse_trace_id: Optional[str] = Field(None, alias="langfuseTraceId", description="ID da trace do Langfuse")


class ResetClaimRequest(BaseModel_):
    """Schema for resetting a claim request."""

    claim_id: str = Field(..., alias="claimId", description="ID da claim")
