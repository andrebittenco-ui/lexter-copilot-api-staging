from typing import Dict, List

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style, UserInput


class AgentInput(BaseModel):
    document: UserInput
    case_breakdown: str


class AgentOutput(BaseModel):
    document: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Documento atualizado."
