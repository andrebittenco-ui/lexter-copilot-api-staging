"""Enums for Support Docs."""

from enum import Enum


class SupportDocType(str, Enum):
    """Types of support documents."""

    GUIDE = "guide"
    VIDEO = "video"
    FORM = "form"
    FAQ = "faq"
    WELCOME = "welcome"
    PROCESS = "process"


class DocumentPosition(str, Enum):
    """Position when sending support documents."""

    BEFORE = "before"
    AFTER = "after"
    STANDALONE = "standalone"
