"""Knowledge Blocks service for dynamic agent context enrichment."""

from lexter_copilot.services.knowledge_blocks.crud import (
    format_knowledge_blocks_for_prompt,
    format_knowledge_blocks_message,
    get_all,
    get_many,
    get_one,
    load_all_knowledge_blocks,
)
from lexter_copilot.services.knowledge_blocks.enums import KnowledgeBlockConfigType
from lexter_copilot.services.knowledge_blocks.schemas import (
    IntervalMessagesKnowledgeBlockConfig,
    KnowledgeBlock,
    KnowledgeBlockConfig,
    KnowledgeBlockConfigBase,
    NoUserEngagementKnowledgeBlockConfig,
    RandomKnowledgeBlockConfig,
    UserInactivityKnowledgeBlockConfig,
)

__all__ = [
    "KnowledgeBlock",
    "KnowledgeBlockConfigBase",
    "KnowledgeBlockConfigType",
    "UserInactivityKnowledgeBlockConfig",
    "NoUserEngagementKnowledgeBlockConfig",
    "IntervalMessagesKnowledgeBlockConfig",
    "RandomKnowledgeBlockConfig",
    "KnowledgeBlockConfig",
    "get_one",
    "get_many",
    "get_all",
    "load_all_knowledge_blocks",
    "format_knowledge_blocks_for_prompt",
    "format_knowledge_blocks_message",
]
