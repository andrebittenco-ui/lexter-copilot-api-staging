from pydantic import BaseModel


class AgentInput(BaseModel):
    case_breakdown: str  # texto a ser editado


class AgentOutput(BaseModel):
    list_documents: str
