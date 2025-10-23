from typing import List, Optional, Union

from pydantic import BaseModel, Field

from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.schemas.base import HeaderArgs


class StartProcessSkillOutput(BaseModel):
    execution_id: str
    status: str = "ACCEPTED"
    executionArn: Optional[str] = None
    error: Optional[str] = None


class ProcessSkillOutputBase(BaseModel):
    execution_id: str
    payload: dict = {}  # to be processed by the Agent


class FailedProcessSkillOutput(ProcessSkillOutputBase):
    success: bool = False
    billable: bool = True
    error: str


class SuccessProcessSkillOutput(ProcessSkillOutputBase):
    success: bool = True
    billable: bool = True


ProcessSkillOutput = Union[FailedProcessSkillOutput, SuccessProcessSkillOutput]


class StartProcessSkillInput(BaseModel):
    skill_id: str
    payload: dict  # parsed by the AgentInput
    callbackUrl: Optional[str] = None  # URL para callback


class ProcessSkillInput(StartProcessSkillInput):
    execution_id: str = Field(default_factory=get_uuid_str)
    execution_timestamp: Optional[int] = None
    input_type: str = "ProcessSkillInput"
    header_args: HeaderArgs = HeaderArgs.model_validate({})
    feature_flags: List[str] = Field(default_factory=list)
    initial_wait_seconds: Optional[int] = None  # Custom wait time before step function starts processing

    generated_output: Optional[ProcessSkillOutput] = None
    change_instructions: Optional[str] = None

    def __init__(self, **data):
        super().__init__(**data)
        if self.header_args:
            if self.header_args.user_id == "test-user_id":
                return  # Local ele fica carregando as flags e dando erro.
            user_phone_number = self.header_args.session_id
            self.feature_flags = feature_flags.load_feature_flags(
                self.feature_flags,
                self.header_args.user_id,
                self.header_args.company_id,
                user_phone_number,
            )
