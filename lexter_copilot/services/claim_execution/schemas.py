from datetime import datetime
from typing import List, Optional

from pydantic import Field, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas.base import BaseModel_, DynamoDBResponse, DynamoItem
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.services.claim_execution import keys
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus


class ClaimExecutionBase(BaseModel_):
    """Base claim execution model for API responses"""

    claim_id: str
    execution_id: str
    status: ClaimExecutionStatus = Field(description="Current status: ACCEPTED, PROCESSING")
    timestamp: datetime = Field(default_factory=datetime.now)
    input: ProcessSkillInput
    error: Optional[str] = Field(default=None, description="Optional error message")


class ClaimExecutionDB(ClaimExecutionBase, DynamoItem):
    """Claim execution model for database storage"""

    @model_validator(mode="after")
    def _set_keys(self) -> "ClaimExecutionDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly."""
        execution_keys = keys.claim_execution(claim_id=self.claim_id, execution_id=self.execution_id, timestamp=self.timestamp, status=self.status)
        self.pk = execution_keys[PK]
        self.sk = execution_keys[SK]
        self.gsi1_pk = execution_keys[GSI1_PK]
        self.gsi1_sk = execution_keys[GSI1_SK]
        return self


class CreateClaimExecutionRequest(BaseModel_):
    """Request schema for creating a claim execution"""

    claim_id: str = Field(description="ID of the claim")
    input: ProcessSkillInput = Field(description="Input for the execution")


class UpdateClaimExecutionStatusRequest(BaseModel_):
    """Request schema for updating execution status"""

    status: ClaimExecutionStatus = Field(description="New status: ACCEPTED, PROCESSING")
    error: Optional[str] = Field(default=None, description="Optional error message")


class ClaimExecutionResponse(BaseModel_):
    """Response schema for claim execution operations"""

    claim_id: str
    execution_id: str
    status: ClaimExecutionStatus
    timestamp: datetime
    error: Optional[str] = Field(default=None, description="Optional error message")


class ClaimExecutionOut(ClaimExecutionBase):
    pass


class GetClaimExecutionsResponse(DynamoDBResponse):
    """Response schema for getting claim executions"""

    Items: List[ClaimExecutionOut]
