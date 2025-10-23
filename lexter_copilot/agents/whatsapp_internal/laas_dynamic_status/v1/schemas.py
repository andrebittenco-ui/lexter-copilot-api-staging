from pydantic import BaseModel


class AgentInput(BaseModel):
    partner_id: str
    claim_id: str
