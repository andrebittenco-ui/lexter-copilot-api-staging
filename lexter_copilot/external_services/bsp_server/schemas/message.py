import json
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union

import pytz
from pydantic import BaseModel, Field


class UploadedMedia(BaseModel):
    """Schema representing uploaded media in a message."""

    filename: str
    url: Optional[str] = None
    mime_type: str = Field(alias="mimeType")
    document_id: str = Field(alias="documentId")
    key: Optional[str] = None
    location: Optional[str] = None

    class Config:
        populate_by_name = True


class MessageStatus(str, Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"


class PhoneContact(BaseModel):
    wa_id: Optional[str] = None
    phone: str
    type: Optional[str] = None


class Contact(BaseModel):
    phones: List[PhoneContact]
    name: str


class Location(BaseModel):
    latitude: float
    longitude: float


class Reaction(BaseModel):
    id: str
    from_: str = Field(alias="from")
    timestamp: int
    emoji: str


class SnippetInfo(BaseModel):
    """Schema for snippet information."""

    # Fields will be populated based on the server response

    class Config:
        extra = "ignore"


class Message(BaseModel):
    """Schema representing a message from the BSP server."""

    company_id: Optional[str] = Field(default=None, alias="companyId")
    lawyer_id: Optional[str] = Field(default=None, alias="lawyerId")
    from_lawyer: Optional[bool] = Field(default=False, alias="fromLawyer")
    from_assistant: Optional[bool] = Field(default=False, alias="fromAssistant")
    id: str
    from_: str = Field(alias="from")
    to: str
    applicant_phone_number: Optional[str] = Field(default=None, alias="applicantPhoneNumber")
    timestamp: int
    body: str
    is_forwarded: Optional[bool] = Field(default=None, alias="isForwarded")
    type: str
    media: Optional[UploadedMedia] = None
    chat_id: str = Field(alias="chatId")
    transcription: Optional[str] = None
    applicant_name: Optional[str] = Field(default=None, alias="applicantName")
    is_notification: Optional[bool] = Field(default=None, alias="isNotification")
    hide_of_assistant: Optional[bool] = Field(default=None, alias="hideOfAssistant")
    status_update_timestamp: Dict[str, int] = Field(default_factory=dict, alias="statusUpdateTimestamp")
    agent_name: Optional[str] = Field(default=None, alias="agentName")
    contacts: Optional[List[Contact]] = None
    location: Optional[Location] = None
    reactions: Optional[List[Reaction]] = None
    snippet_info: Optional[SnippetInfo] = Field(default=None, alias="snippetInfo")
    timezone_name: str = Field(default="America/Sao_Paulo")

    @property
    def role(self) -> str:
        """Return the role of the message sender (user or assistant)."""
        if self.type == "snippet" or self.is_notification:
            return "system"
        elif self.from_assistant:
            return "assistant"
        elif self.from_lawyer:
            return "lawyer"
        else:
            return "user"

    @property
    def datetime_obj(self) -> datetime:
        """Return the timestamp as a datetime object in configured timezone."""
        tz = pytz.timezone(self.timezone_name)
        return datetime.fromtimestamp(self.timestamp / 1000, tz=tz)

    @property
    def timestamp_str(self) -> str:
        """Return the timestamp formatted with date and time in configured timezone."""
        return self.datetime_obj.strftime("%Y-%m-%d %H:%M:%S")

    @property
    def content(self) -> str:
        """Return combined message content from body and transcription."""
        transcription = self.transcription or ""
        return (self.body + transcription).lower()

    def model_dump(self, **kwargs) -> Dict[str, Any]:
        """Override model_dump to include the role property."""
        data = super().model_dump(**kwargs)
        data["role"] = self.role
        data["timestamp_str"] = self.timestamp_str
        return data

    def model_dump_json(self, **kwargs) -> str:
        """Override model_dump_json to include the role property."""
        data = self.model_dump(**kwargs)
        return json.dumps(data, **{k: v for k, v in kwargs.items() if k != "exclude_none"})

    class Config:
        populate_by_name = True
        extra = "ignore"  # Allows additional fields without validation errors


class GetMessagesParams(BaseModel):
    """Parameters for getting messages from a chat."""

    company_id: str = Field(alias="companyId")
    applicant_phone_number: str = Field(alias="applicantPhoneNumber")
    limit: Optional[int] = None
    min_timestamp: Optional[int] = Field(default=None, alias="minTimestamp")
    max_timestamp: Optional[int] = Field(default=None, alias="maxTimestamp")
    with_media_signed_url: Optional[bool] = Field(default=True, alias="withMediaSignedUrl")
    page_token: Optional[str] = Field(default=None, alias="pageToken")

    class Config:
        populate_by_name = True


class GetMessagesResponse(BaseModel):
    """Response from getting messages from a chat."""

    messages: List[Message]
    page_token: Optional[str] = Field(default=None, alias="pageToken")

    class Config:
        populate_by_name = True


class MessageContent(BaseModel):
    """Base schema for different types of message content."""

    type: str
    reply_to_message_id: Optional[str] = Field(default=None, alias="replyToMessageId")

    class Config:
        populate_by_name = True


class TextMessageContent(MessageContent):
    """Schema for text-only message content."""

    type: str = "text"
    body: str

    class Config:
        populate_by_name = True


class MediaType(str, Enum):
    """Enum representing supported media types."""

    AUDIO = "audio"
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"


class MediaLocation(BaseModel):
    """Schema for media stored at a specific location."""

    mime_type: str = Field(alias="mimeType")
    filename: str
    location: str

    class Config:
        populate_by_name = True


class MediaDocument(BaseModel):
    """Schema for media referenced by document ID."""

    document_id: str = Field(alias="documentId")

    class Config:
        populate_by_name = True


class MediaMessageContent(MessageContent):
    """Schema for media message content."""

    type: MediaType
    body: Optional[str] = None
    media: Union[MediaLocation, MediaDocument]

    class Config:
        populate_by_name = True


class PostMessage(BaseModel):
    """Unified schema for posting any type of message to a chat."""

    company_id: str = Field(alias="companyId")
    user_id: str = Field(alias="userId")
    applicant_phone_number: str = Field(alias="applicantPhoneNumber")
    message: Union[TextMessageContent, MediaMessageContent]
    request_id: Optional[str] = Field(default=None, alias="requestId")

    class Config:
        populate_by_name = True


class SimulateRequesterTextMessage(BaseModel):
    """Schema for text message in simulate requester message."""

    type: str = "text"
    body: str
    is_forwarded: Optional[bool] = Field(default=None, alias="isForwarded")
    reply_to_message_id: Optional[str] = Field(default=None, alias="replyToMessageId")

    class Config:
        populate_by_name = True


class SimulateRequesterMediaMessage(BaseModel):
    """Schema for media message in simulate requester message."""

    type: MediaType
    body: Optional[str] = None
    is_forwarded: Optional[bool] = Field(default=None, alias="isForwarded")
    reply_to_message_id: Optional[str] = Field(default=None, alias="replyToMessageId")
    media: MediaDocument

    class Config:
        populate_by_name = True


class SimulateRequesterMessage(BaseModel):
    """Schema for simulating a requester (user) message."""

    company_id: str = Field(alias="companyId")
    applicant_phone_number: str = Field(alias="applicantPhoneNumber")
    message: Union[SimulateRequesterTextMessage, SimulateRequesterMediaMessage]
    start_ai: Optional[bool] = Field(default=False, alias="startAI")

    class Config:
        populate_by_name = True
