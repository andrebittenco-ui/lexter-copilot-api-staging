"""Pydantic models for Knowledge Blocks."""

from typing import List, Optional, Union

from pydantic import BaseModel, Field

from lexter_copilot.services.knowledge_blocks.enums import KnowledgeBlockConfigType


class KnowledgeBlock(BaseModel):
    """Model for a knowledge block."""

    code: str  # Identificador único
    name: str  # Nome legível
    description: str  # Descrição do conteúdo
    content: str  # Texto completo do conhecimento
    examples: List[str] = []  # Lista de exemplos para seleção aleatória
    file_source: Optional[str] = None  # Arquivo YAML de origem (para debug)
    alert_on_usage: bool = True  # Whether to alert when this block is used


## Knowledge Block Configs


class KnowledgeBlockConfigBase(BaseModel):
    """Base model for knowledge block configs."""

    codes: List[str] = []  # Lista de códigos de conhecimento para seleção aleatória
    min_hours_since_last_use: int = 24 * 3  # Minimum hours since last use
    min_messages_since_last_use: int = 10  # Minimum messages since last use


class UserInactivityKnowledgeBlockConfig(KnowledgeBlockConfigBase):
    """Model for a knowledge block config that triggers when user is inactive for some time."""

    type: KnowledgeBlockConfigType = KnowledgeBlockConfigType.USER_INACTIVITY
    hours_without_message: int = 24  # Trigger after 24h without user message


class NoUserEngagementKnowledgeBlockConfig(KnowledgeBlockConfigBase):
    """Model for a knowledge block config that triggers when office sends multiple messages without user engagement."""

    type: KnowledgeBlockConfigType = KnowledgeBlockConfigType.NO_USER_ENGAGEMENT
    office_messages_without_engagement: int = 2  # Trigger after 2 office messages without user engagement


class IntervalMessagesKnowledgeBlockConfig(KnowledgeBlockConfigBase):
    """Model for a knowledge block config that is triggered by the interval of messages."""

    type: KnowledgeBlockConfigType = KnowledgeBlockConfigType.INTERVAL_MESSAGES
    min_interval: int = 5  # Minimum messages since last use before activating
    max_interval: int = 10  # Maximum messages since last use to still activate
    min_agent_messages: int = 3  # Minimum number of messages from current agent before activating


class RandomKnowledgeBlockConfig(KnowledgeBlockConfigBase):
    """Model for a knowledge block config that is triggered randomly."""

    type: KnowledgeBlockConfigType = KnowledgeBlockConfigType.RANDOM
    probability: float = Field(default=0.5, ge=0.0, le=1.0)  # Probability of selecting this block


KnowledgeBlockConfig = Union[
    UserInactivityKnowledgeBlockConfig,
    NoUserEngagementKnowledgeBlockConfig,
    IntervalMessagesKnowledgeBlockConfig,
    RandomKnowledgeBlockConfig,
]
