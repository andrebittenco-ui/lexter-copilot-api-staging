from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from lexter_copilot.schemas.base import BaseModel_


class TaskPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


class TaskStage(str, Enum):
    """Task stage options (Portuguese values from UI)"""

    A_FAZER = "A fazer"
    EM_ANDAMENTO = "Em andamento"
    FEITO = "Feito"
    CANCELADA = "Cancelada"


class TaskAiAgentFlag(str, Enum):
    """AI Agent flag options"""

    NONE = "none"
    PENDING = "pending"
    ASSIGNED = "assigned"
    COMPLETED = "completed"


class TaskAssignee(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    is_partner_user: Optional[bool] = Field(alias="isPartnerUser", default=None)


class TaskTag(BaseModel):
    name: str
    slug: str
    color: Optional[str] = None


class Task(BaseModel):
    id: str
    claim_id: str = Field(alias="claimId")
    partner_id: str = Field(alias="partnerId")
    title: str
    description: Optional[str] = None
    status: str
    stage: str
    priority: TaskPriority
    ai_agent_flag: Optional[TaskAiAgentFlag] = Field(alias="aiAgentFlag", default=None)
    assignee: TaskAssignee
    tags: List[TaskTag]
    due_date: Optional[datetime] = Field(alias="dueDate")
    claim_requester_name: Optional[str] = Field(alias="claimRequesterName", default=None)
    claim_requester_phone_number: Optional[str] = Field(alias="claimRequesterPhoneNumber", default=None)
    task_type: Optional[str] = Field(alias="taskType", default=None)
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")


class CreateTaskRequest(BaseModel_):
    claim_id: str = Field(alias="claimId")
    partner_id: str = Field(alias="partnerId")
    title: str
    description: Optional[str] = None
    stage: str
    priority: TaskPriority
    ai_agent_flag: Optional[TaskAiAgentFlag] = Field(alias="aiAgentFlag", default=None)
    assignee_id: Optional[str] = Field(alias="assigneeId", default=None)
    assignee_name: Optional[str] = Field(alias="assigneeName", default=None)
    tags: Optional[List[Dict[str, Any]]] = None
    due_date: Optional[datetime] = Field(alias="dueDate", default=None)
    claim_requester_name: Optional[str] = Field(alias="claimRequesterName", default=None)
    claim_requester_phone_number: Optional[str] = Field(alias="claimRequesterPhoneNumber", default=None)


class UpdateTaskTitleRequest(BaseModel):
    title: str


class UpdateTaskDescriptionRequest(BaseModel):
    description: str


class UpdateTaskStageRequest(BaseModel):
    stage: str


class UpdateTaskPriorityRequest(BaseModel):
    priority: TaskPriority


class UpdateTaskAssigneeRequest(BaseModel):
    assignee_id: str = Field(alias="assigneeId")


class UpdateTaskDueDateRequest(BaseModel_):
    due_date: Optional[datetime] = Field(alias="dueDate")


class UpdateTaskAiAgentFlagRequest(BaseModel_):
    ai_agent_flag: TaskAiAgentFlag = Field(alias="aiAgentFlag")


class TaskFilters(BaseModel):
    partner_id: Optional[str] = Field(alias="partnerId", default=None)
    claim_id: Optional[str] = Field(alias="claimId", default=None)
    status: Optional[str] = None
    stage: Optional[str] = None
    priority: Optional[str] = None
    ai_agent_flag: Optional[str] = None
    assignee_id: Optional[str] = Field(alias="assigneeId", default=None)
    tags: Optional[str] = None
    due_date_start: Optional[str] = Field(alias="dueDateStart", default=None)
    due_date_end: Optional[str] = Field(alias="dueDateEnd", default=None)
    created_at_start: Optional[str] = Field(alias="createdAtStart", default=None)
    created_at_end: Optional[str] = Field(alias="createdAtEnd", default=None)
    is_partner_user_assigned: Optional[str] = Field(alias="isPartnerUserAssigned", default=None)
    page: Optional[str] = None
    limit: Optional[str] = None
    sort: Optional[Dict[str, int]] = None


class TaskPagination(BaseModel):
    page: int
    limit: int
    total_items: int = Field(alias="totalItems")
    total_pages: int = Field(alias="totalPages")


class TasksListResponse(BaseModel):
    data: List[Task]
    pagination: TaskPagination


class TasksListParams(BaseModel):
    partner_id: Optional[str] = Field(alias="partnerId", default=None)
    claim_id: Optional[str] = Field(alias="claimId", default=None)
    status: Optional[str] = None
    stage: Optional[str] = None
    priority: Optional[str] = None
    ai_agent_flag: Optional[str] = None
    assignee_id: Optional[str] = Field(alias="assigneeId", default=None)
    tags: Optional[str] = None
    due_date_start: Optional[str] = Field(alias="dueDateStart", default=None)
    due_date_end: Optional[str] = Field(alias="dueDateEnd", default=None)
    created_at_start: Optional[str] = Field(alias="createdAtStart", default=None)
    created_at_end: Optional[str] = Field(alias="createdAtEnd", default=None)
    is_partner_user_assigned: Optional[str] = Field(alias="isPartnerUserAssigned", default=None)
    page: Optional[str] = "0"
    limit: Optional[str] = "15"
    sort: Optional[str] = None
