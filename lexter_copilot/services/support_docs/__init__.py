"""Support Docs service for document management and delivery."""

from lexter_copilot.services.support_docs.crud import get_all, get_many, get_one, load_all_support_docs, load_support_docs, reload_registry
from lexter_copilot.services.support_docs.enums import DocumentPosition, SupportDocType
from lexter_copilot.services.support_docs.logic import filter_docs_by_codes, format_support_docs_message, validate_doc_availability
from lexter_copilot.services.support_docs.schemas import SupportDoc

__all__ = [
    # Models
    "SupportDoc",
    # CRUD operations
    "load_support_docs",
    "load_all_support_docs",
    "get_one",
    "get_many",
    "get_all",
    "reload_registry",
    # Business logic
    "format_support_docs_message",
    "filter_docs_by_codes",
    "validate_doc_availability",
    # Enums
    "SupportDocType",
    "DocumentPosition",
]
