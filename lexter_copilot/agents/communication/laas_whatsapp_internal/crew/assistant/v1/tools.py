from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.bpc_complaint_generation import (
    BPC_COMPLAINT_GENERATION_TOOLS,
)
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.case_management import CASE_MANAGEMENT_TOOLS
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.claim_config import CLAIM_CONFIG_TOOLS
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.claim_conversation import CLAIMS_CONVERSATIONS_TOOLS
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.claim_execution import CLAIM_EXECUTION_TOOLS
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.dossie_generation import DOSSIE_GENERATION_TOOLS
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.task_creation import TASK_CREATION_TOOLS
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1.assistant_tools.transfer import TRANSFER_TOOLS

# Tool registry configuration
ALL_TOOLS = [
    # Agent transfer tools
    *TRANSFER_TOOLS,
    # Claims conversations tools
    *CLAIMS_CONVERSATIONS_TOOLS,
    # Claim config management tools
    *CLAIM_CONFIG_TOOLS,
    # Claim execution tools
    *CLAIM_EXECUTION_TOOLS,
    # Dossie generation tools
    *DOSSIE_GENERATION_TOOLS,
    # Case management tools
    *CASE_MANAGEMENT_TOOLS,
    # Task creation tools
    *TASK_CREATION_TOOLS,
    # BPC complaint generation tools
    *BPC_COMPLAINT_GENERATION_TOOLS,
]

# Create tool lookup map
TOOLS_MAP = {t.name: t for t in ALL_TOOLS}

# Get tool names with no arguments (simplified approach to avoid linter issues)
NO_ARGS_TOOL_NAMES = []
