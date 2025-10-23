from typing import Optional

from lexter_copilot.core.app_logger import logger


def get_knowledge_base_id(legal_area: str) -> Optional[str]:
    if legal_area == "pension":  # validate if name is correct
        return "FYMW4M2UVJ"
    elif legal_area == "civel":
        return "MX9KU4LXYW"
    elif legal_area == "labor":
        return "8D5IKE4MSN"
    else:
        logger.warning("Legal area not recognized. Using default Knowledge Base.")
        return None
