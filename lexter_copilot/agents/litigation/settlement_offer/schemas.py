from typing import Dict, List, Optional

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style, UserInput


class AgentInput(BaseModel):
    reference_piece: UserInput
    case_breakdown: Optional[str] = None
    client: str
    area: str


class AgentOutput(BaseModel):
    settlement_offer: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Proposta de acordo concluída."
