"""Pydantic models for Support Docs."""

from typing import Dict, List, Optional

from pydantic import BaseModel

from lexter_copilot.core.config import cfg


class SupportDoc(BaseModel):
    """Model for a single support document."""

    code: str
    name: str
    description: str
    stage_document_ids_map: Dict[str, List[str]]
    wait_time_seconds: Optional[int] = None  # Wait time before sending the next document. Avoids sending documents in the wrong order.
    alert_on_usage: bool = True  # Whether to alert when this document is used

    @property
    def document_ids(self) -> List[str]:
        """Get document IDs for current stage."""
        return self.stage_document_ids_map.get(cfg.STAGE, [])
