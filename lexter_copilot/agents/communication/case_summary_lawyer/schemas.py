from pydantic import BaseModel


class AgentInput(BaseModel):
    text: str  # Histórico do Whatsapp


class AgentOutput(BaseModel):
    summary: str
