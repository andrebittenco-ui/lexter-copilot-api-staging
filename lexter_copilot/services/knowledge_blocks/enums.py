"""Enums for Knowledge Blocks."""

from enum import Enum


class KnowledgeBlockConfigType(str, Enum):
    """Types of knowledge block configurations."""

    USER_INACTIVITY = "user_inactivity"
    NO_USER_ENGAGEMENT = "no_user_engagement"
    INTERVAL_MESSAGES = "interval_messages"
    RANDOM = "random"
