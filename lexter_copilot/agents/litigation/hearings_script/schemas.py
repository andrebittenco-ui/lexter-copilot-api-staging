from typing import Dict, List

from pydantic import BaseModel

from lexter_copilot.schemas import LineMarkdown, Style, UserInput


class AgentInput(BaseModel):
    reference_piece_complaint: UserInput
    reference_piece_answer: UserInput
    client: str
    witness: str
    case_breakdown: str


class AgentOutput(BaseModel):
    hearings_script: List[LineMarkdown]
    stylesMap: Dict[str, Style]
    messageToUser: str = "Roteiro para audiência concluído."
