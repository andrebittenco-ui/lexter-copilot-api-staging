from typing import List, Optional

from pydantic import BaseModel, Field

from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas


class AgentConfig(BaseModel):
    name: str
    chat_parameters: llm_schemas.ChatParameters
    pre_requeriment: Optional[str] = None
    placeholders_input: List[str] = Field(default_factory=list)
    complete_prompt: List[llm_schemas.Message] = Field(default_factory=list)
