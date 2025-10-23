from typing import Dict, List

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style


class AgentInput(BaseModel):
    case_breakdown: str  # texto a ser editado
    client: str


class AgentOutput(BaseModel):
    legal_advice: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Elaboração do parecer concluída."
