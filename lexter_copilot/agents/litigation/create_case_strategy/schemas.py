from typing import Dict, List, Optional

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style


class AgentInput(BaseModel):
    evidences_list: Optional[str] = None
    case_breakdown: str
    client: str
    area: str


class AgentOutput(BaseModel):
    strategy: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Estratégia criada."
