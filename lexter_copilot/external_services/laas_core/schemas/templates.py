from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class TemplateKey(str, Enum):
    """Enum for WhatsApp template keys."""

    REACTIVATE_CHAT = "reactivate_chat"


class MessageTemplate(BaseModel):
    """Schema for message template."""

    key: TemplateKey = Field(..., description="Template key")
    params: Optional[Dict[str, Any]] = Field(None, description="Template parameters")

    @property
    def message(self) -> str:
        """Get the message from params."""
        return self.params.get("message", "") if self.params else ""

    @property
    def full_message(self) -> str:
        """Get the complete message including prefix and message content.
        Used for WhatsApp template validation."""
        template = TEMPLATES_MAP.get(self.key)
        if not template:
            return self.message
        return f"{template.prefix} {self.message}"

    def __init__(self, **data):
        super().__init__(**data)
        if self.params and "message" in self.params:
            if "\n" in self.message:
                raise ValueError("Message cannot contain line breaks")
            if len(self.full_message) > 1024:
                raise ValueError("Total message length cannot exceed 1024 characters")

    class Config:
        populate_by_name = True


class Template(BaseModel):
    """Base schema for WhatsApp templates."""

    key: TemplateKey
    prefix: str

    def prepare_message_template(self, message: str) -> MessageTemplate:
        # Normalize message by replacing multiple spaces with single space
        normalized_message = " ".join(word.strip() for word in message.split())
        return MessageTemplate(key=self.key, params={"message": normalized_message})


REATIVATE_CHAT_TEMPLATE = Template(
    key=TemplateKey.REACTIVATE_CHAT,
    prefix="Não nos falamos faz algum tempo. Segue continuação da nossa conversa:",
)

TEMPLATES = [REATIVATE_CHAT_TEMPLATE]
TEMPLATES_MAP = {template.key: template for template in TEMPLATES}
