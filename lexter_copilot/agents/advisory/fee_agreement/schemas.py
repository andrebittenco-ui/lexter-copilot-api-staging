from typing import Dict, List

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style


class AgentInput(BaseModel):
    case_breakdown: str
    client: str


class AgentOutput(BaseModel):
    fee_agreement: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Contrato concluído."
