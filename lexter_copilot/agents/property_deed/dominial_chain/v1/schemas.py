from pydantic import BaseModel

from lexter_copilot import schemas


class AgentInput(BaseModel):
    property_deed: schemas.UserInput


class AgentOutput(BaseModel):
    result: str
