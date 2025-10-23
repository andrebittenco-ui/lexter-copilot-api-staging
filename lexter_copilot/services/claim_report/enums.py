"""Enums for claim report service."""

from enum import Enum


class ReportDataType(Enum):
    """Types of data that can be included in claim reports."""

    CLAIM_CONFIG = "claim_config"
    CLAIM_DATA = "claim_data"
    CLAIM_MESSAGES = "claim_messages"
    CLAIM_NOTES = "claim_notes"


class ReportFormat(Enum):
    """Supported report output formats."""

    HTML = "html"
    JSON = "json"
    CSV = "csv"


class MessageRole(Enum):
    """Message roles for thread and claim messages."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    AI = "ai"
    APPLICANT = "applicant"


class TabStatus(Enum):
    """Status of data tabs in the report."""

    LOADED = "loaded"
    ERROR = "error"
    EMPTY = "empty"
    LOADING = "loading"
