import re
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Union

from pydantic import BaseModel, Field, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas import DynamoItem, qa_keys


class ChatClassificationDB(DynamoItem):
    """Chat classification model for database storage"""

    chat_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    company_id: str

    # Classification fields - all optional since analysis may fail or be partial
    subject_type: Optional[str] = None
    case_status: Optional[str] = None
    blocking_factors: Optional[str] = None
    summary: Optional[str] = None

    # Optional metadata
    metadata: Dict[str, str] = {}

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "ChatClassificationDB":
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)

        """Sets the pk and sk fields if they are not set."""
        chat_class_keys = qa_keys.chat_classification(chat_id=self.chat_id, company_id=self.company_id, timestamp=self.timestamp)

        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, chat_class_keys[k])
        return self

    @property
    def subject_type_list(self) -> List[str]:
        """Split subject_type by dash and clean non-alphanumeric chars from ends"""
        if not self.subject_type:
            return []
        # Split by dash and process each subject type
        subject_types = self.subject_type.split("-")

        # Clean and validate each subject
        cleaned_subjects = []
        for subject in subject_types:
            # Remove whitespace
            subject = subject.strip()
            # Remove non-alphanumeric chars from start/end
            subject = re.sub(r"^[^a-zA-Z0-9]+|[^a-zA-Z0-9]+$", "", subject)
            # Only keep non-empty subjects
            if subject:
                cleaned_subjects.append(subject)

        return cleaned_subjects

    @property
    def normalized_case_status(self) -> Optional[str]:
        """Normalize case status by cleaning and standardizing the format"""
        if not self.case_status:
            return None

        # Remove quotes and extra whitespace
        status = self.case_status.strip().replace('"', "").lower()
        # Remove leading dash if present
        status = status.lstrip("-").strip()

        # Extract stage number and description if present
        match = re.match(r"(?i)etapa\s*(\d+)\s*-\s*(.*)", status)

        if not match:
            print(f"No match found for status: {status}")
            return status

        stage_num, description = match.groups()
        description = description.strip().capitalize()

        return f"Etapa {stage_num} - {description}"


class ClassificationFieldDB(DynamoItem):
    """Classification field model for database storage"""

    field_id: str
    name: str
    description: str
    company_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    active: bool = True

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "ClassificationFieldDB":
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at)

        """Sets the pk and sk fields if they are not set."""
        field_keys = qa_keys.classification_field(field_id=self.field_id, company_id=self.company_id)

        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, field_keys[k])
        return self


class ChatFieldValueDB(DynamoItem):
    """Chat field value model for database storage"""

    chat_id: str
    field_id: str
    value: Union[str, List[str]]
    company_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    classifier_id: str

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "ChatFieldValueDB":
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)

        """Sets the pk and sk fields if they are not set."""
        value_keys = qa_keys.chat_field_value(chat_id=self.chat_id, field_id=self.field_id, company_id=self.company_id, timestamp=self.timestamp)

        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, value_keys[k])
        return self


class TagDefinitionDB(DynamoItem):
    """Tag definition model for database storage"""

    tag_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tag_name: str = Field(..., max_length=200)
    company_id: str
    description: Optional[str] = None
    color: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "TagDefinitionDB":
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at)
        if isinstance(self.updated_at, str):
            self.updated_at = datetime.fromisoformat(self.updated_at)

        """Sets the pk and sk fields if they are not set."""
        tag_keys = qa_keys.tag_definition(company_id=self.company_id, tag_name=self.tag_name, tag_id=self.tag_id)

        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, tag_keys[k])
        return self


class TagDefinition(BaseModel):
    """Tag definition model for API responses"""

    tag_id: str
    tag_name: str
    description: Optional[str] = None
    color: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ChatTagDB(DynamoItem):
    """Chat tag model for database storage"""

    chat_id: str
    tag_id: str
    company_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    tagger_id: str
    value: Optional[bool] = True
    reason: Optional[str] = None

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "ChatTagDB":
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)

        """Sets the pk and sk fields if they are not set."""
        tag_keys = qa_keys.chat_tag(chat_id=self.chat_id, tag_id=self.tag_id, company_id=self.company_id, timestamp=self.timestamp)

        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, tag_keys[k])
        return self


class ChatTag(BaseModel):
    """Chat tag model for API responses"""

    chat_id: str
    tag_id: str
    timestamp: datetime
    tagger_id: str
    value: Optional[bool] = True
    reason: Optional[str] = None


class TicketTagDB(DynamoItem):
    """Ticket tag model for database storage"""

    ticket_id: str
    tag_id: str
    company_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    tagger_id: str
    value: Optional[bool] = True
    reason: Optional[str] = None

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "TicketTagDB":
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)

        """Sets the pk and sk fields if they are not set."""
        tag_keys = qa_keys.ticket_tag(ticket_id=self.ticket_id, tag_id=self.tag_id, company_id=self.company_id, timestamp=self.timestamp)

        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, tag_keys[k])
        return self


class TicketTag(BaseModel):
    """Ticket tag model for API responses"""

    ticket_id: str
    tag_id: str
    timestamp: datetime
    tagger_id: str
    value: Optional[bool] = True
    reason: Optional[str] = None
