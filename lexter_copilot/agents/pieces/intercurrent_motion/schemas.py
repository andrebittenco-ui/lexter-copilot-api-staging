from typing import Dict, List, Optional

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style


class AgentInput(BaseModel):
    case_breakdown: str
    theses: Optional[str] = None
    evidence_text: Optional[str] = None
    requests: Optional[str] = None
    client: str


class AgentOutput(BaseModel):
    piece: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Peça concluída."
