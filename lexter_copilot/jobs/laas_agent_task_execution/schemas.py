"""Schemas for agent task execution job."""

from pydantic import BaseModel, Field


class TaskExecutionCandidate(BaseModel):
    """Schema for claims returned from data lake query as task execution candidates."""

    partner_id: str = Field(..., description="Partner identifier")
    claim_id: str = Field(..., description="Claim identifier")
    stage: str = Field(..., description="Current claim stage")
    status: str = Field(..., description="Claim status")
    ai_enabled: bool = Field(..., description="Whether AI is enabled for this claim")
    overdue_tasks_count: int = Field(..., description="Number of overdue tasks")


class TaskExecutionJobStats(BaseModel):
    """Statistics for the agent task execution job."""

    total_candidates: int = Field(default=0, description="Total candidates found")
    validated_candidates: int = Field(default=0, description="Candidates that passed validation")
    behavior_filtered: int = Field(default=0, description="Candidates filtered by behavior analysis")
    successful_executions: int = Field(default=0, description="Number of successful agent executions")
    failed_executions: int = Field(default=0, description="Number of failed agent executions")
