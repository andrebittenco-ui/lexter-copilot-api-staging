from typing import Dict, List

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style, UserInput


class AgentInput(BaseModel):
    procedural_document: UserInput


class AgentOutput(BaseModel):
    summary: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Resumo concluído."
