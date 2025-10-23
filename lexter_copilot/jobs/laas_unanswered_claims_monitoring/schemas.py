"""Schemas for unanswered claims monitoring job."""

from pydantic import BaseModel, Field


class DataLakeClaimCandidate(BaseModel):
    """Schema for claims returned from data lake query."""

    partner_id: str = Field(..., description="Partner identifier")
    claim_id: str = Field(..., description="Claim identifier")
    stage: str = Field(..., description="Current claim stage")
    ai_enabled: bool = Field(..., description="Whether AI is enabled for this claim")
    last_contact: str = Field(..., description="Last contact timestamp")
    status: str = Field(..., description="Claim status")


class AgentInput(BaseModel):
    """Input for the unanswered claims monitoring agent."""

    partner_id: str = Field(..., description="Partner identifier")
    claim_id: str = Field(..., description="Claim identifier")
    last_message_timestamp: int = Field(..., description="Timestamp of last message")
    hours_without_response: int = Field(..., description="Hours without response")
