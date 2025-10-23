from datetime import datetime
from enum import Enum
from typing import Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.schemas.base import BaseModel_, DynamoDBResponse, DynamoItem
# Import ToolResult from the agent schemas
from lexter_copilot.schemas.whatsapp import ToolResult
from lexter_copilot.services.laas_assistant import keys


class ActionStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class BaseAction(BaseModel):
    """Base class for all action types returned by tools."""

    type: str = Field(..., description="Type of action to be processed")
    context: Dict[str, str] = Field(default={}, description="Context information to be used in the action")
    status: ActionStatus = Field(default=ActionStatus.PENDING, description="Status of the action")


class ThreadStatus(str, Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class ExecutionStatus(str, Enum):
    QUEUED = "QUEUED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELED = "CANCELED"


class FeedbackType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"


class FileReference(BaseModel_):
    """Model for file references in assistant messages"""

    document_id: Optional[str] = None
    label: str
    url: Optional[str] = None


class MessageResultData(BaseModel_):
    """Model for assistant message results"""

    markdown_content: str
    actions: Optional[List[BaseAction]] = None
    files: Optional[List[FileReference]] = None


class MessageFeedback(BaseModel_):
    """Model for user feedback on assistant messages"""

    type: FeedbackType
    timestamp: datetime = Field(default_factory=datetime.now)
    comment: Optional[str] = None
    user_id: str


# Step Operation Schemas


class StepOperationBase(BaseModel_):
    """Classe base para todas as operações de step"""

    step_operation_id: str = Field(default_factory=get_uuid_str)
    message_id: str
    current_agent_name: str
    timestamp: datetime = Field(default_factory=datetime.now)

    def get_info(self) -> str:
        """Get info about the step operation"""
        raise NotImplementedError("Subclasses must implement this method")


class LLMStepOperation(StepOperationBase):
    """Operação para chamadas de LLM"""

    type: Literal["llm"] = "llm"
    generation_name: str
    langfuse_url: Optional[str] = None
    knowledge_blocks_codes: List[str] = Field(default_factory=list)
    support_docs_codes: List[str] = Field(default_factory=list)

    def get_info(self) -> str:
        """Get info about the step operation"""
        return f"""{self.type} - {self.generation_name} ({self.current_agent_name})
KB: {', '.join(self.knowledge_blocks_codes)}
Docs: {', '.join(self.support_docs_codes)}"""


class ToolStepOperation(StepOperationBase):
    """Operação para execução de tools"""

    type: Literal["tool"] = "tool"
    tool_name: str
    tool_args: Dict
    tool_result: ToolResult

    def get_info(self) -> str:
        """Get info about the step operation"""
        return f"{self.type} - {self.tool_name} ({self.current_agent_name})"


# Union type para todas as operações
StepOperation = Union[LLMStepOperation, ToolStepOperation]


class StepOperationDB(StepOperationBase, DynamoItem):
    """Step operation model for database storage"""

    type: Literal["llm", "tool"]

    # Campos específicos para LLM operations
    generation_name: Optional[str] = None
    langfuse_url: Optional[str] = None
    knowledge_blocks_codes: List[str] = Field(default_factory=list)
    support_docs_codes: List[str] = Field(default_factory=list)

    # Campos específicos para Tool operations
    tool_name: Optional[str] = None
    tool_args: Optional[Dict] = None
    tool_result: Optional[ToolResult] = None

    @model_validator(mode="after")
    def _set_keys(self) -> "StepOperationDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly."""
        step_keys = keys.step_operation(
            message_id=str(self.message_id),
            step_operation_id=str(self.step_operation_id),
            timestamp=self.timestamp,
        )
        self.pk = step_keys[PK]
        self.sk = step_keys[SK]
        self.gsi1_pk = step_keys[GSI1_PK]
        self.gsi1_sk = step_keys[GSI1_SK]
        return self

    def to_step_operation(self) -> StepOperation:
        """Converte StepOperationDB para o tipo apropriado de StepOperation"""
        if self.type == "llm":
            return LLMStepOperation(
                step_operation_id=self.step_operation_id,
                message_id=self.message_id,
                current_agent_name=self.current_agent_name,
                timestamp=self.timestamp,
                generation_name=self.generation_name or "unknown",
                langfuse_url=self.langfuse_url,
                knowledge_blocks_codes=self.knowledge_blocks_codes,
                support_docs_codes=self.support_docs_codes,
            )
        elif self.type == "tool":
            if self.tool_name is None:
                raise ValueError("tool_name is required for tool step operations")
            if self.tool_args is None:
                raise ValueError("tool_args is required for tool step operations")
            if self.tool_result is None:
                raise ValueError("tool_result is required for tool step operations")
            return ToolStepOperation(
                step_operation_id=self.step_operation_id,
                message_id=self.message_id,
                current_agent_name=self.current_agent_name,
                timestamp=self.timestamp,
                tool_name=self.tool_name,
                tool_args=self.tool_args,
                tool_result=self.tool_result,
            )
        else:
            raise ValueError(f"Unknown step operation type: {self.type}")


class StepOperationsResponse(DynamoDBResponse):
    """DynamoDB response with Items as StepOperation objects"""

    Items: List[StepOperation]


# Thread and Message Schemas


class Thread(BaseModel_):
    """Base model for an assistant thread"""

    thread_id: str = Field(default_factory=get_uuid_str)
    user_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    status: ThreadStatus = ThreadStatus.ACTIVE
    title: Optional[str] = None
    current_agent: Optional[str] = None


class ThreadDB(Thread, DynamoItem):
    """Thread model for database storage"""

    @model_validator(mode="after")
    def _set_keys(self) -> "ThreadDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly."""
        thread_keys = keys.thread(
            user_id=self.user_id,
            thread_id=str(self.thread_id),
            timestamp=self.created_at,
        )
        self.pk = thread_keys[PK]
        self.sk = thread_keys[SK]
        self.gsi1_pk = thread_keys[GSI1_PK]
        self.gsi1_sk = thread_keys[GSI1_SK]
        return self


class ThreadMessage(BaseModel_):
    """Base model for a message in an assistant thread"""

    message_id: str = Field(default_factory=get_uuid_str)
    thread_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    role: MessageRole
    user_id: str
    content: str
    document_ids: Optional[List[str]] = None
    metadata: dict = Field(default_factory=dict)
    execution_status: ExecutionStatus = ExecutionStatus.COMPLETED
    result: Optional[MessageResultData] = None
    feedback: Optional[MessageFeedback] = None


class ThreadMessageEnhanced(ThreadMessage):
    """ThreadMessage com suporte a StepOperations"""

    step_operations: List[StepOperation] = Field(default_factory=list)

    @property
    def agent_name(self) -> Optional[str]:
        """Get agent name from last message"""
        if not self.step_operations:
            return None
        return self.step_operations[-1].current_agent_name


class ThreadMessageDB(ThreadMessage, DynamoItem):
    """Thread message model for database storage"""

    @model_validator(mode="after")
    def _set_keys(self) -> "ThreadMessageDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly."""
        message_keys = keys.thread_message(
            thread_id=str(self.thread_id),
            message_id=str(self.message_id),
            user_id=self.user_id,
            timestamp=self.timestamp,
        )
        self.pk = message_keys[PK]
        self.sk = message_keys[SK]
        self.gsi1_pk = message_keys[GSI1_PK]
        self.gsi1_sk = message_keys[GSI1_SK]
        return self


class ThreadMessagesResponse(DynamoDBResponse):
    """DynamoDB response with Items as ThreadMessage objects"""

    Items: List[ThreadMessageEnhanced]


# API Input Schemas


class PaginationParams(BaseModel_):
    """Pagination parameters for list endpoints"""

    limit: int = 100
    last_evaluated_key: Optional[str] = None
    scan_index_forward: bool = False  # False = most recent first, True = oldest first


class CreateThreadInput(BaseModel_):
    """Input schema for creating a thread"""

    title: Optional[str] = None
    first_message: Optional[str] = None
    document_ids: Optional[List[str]] = None
    metadata: dict = {}


class UpdateThreadInput(BaseModel_):
    """Input schema for updating a thread"""

    title: Optional[str] = None
    status: Optional[ThreadStatus] = None
    current_agent: Optional[str] = None


class CreateMessageInput(BaseModel_):
    """Input schema for creating a message"""

    content: str
    document_ids: Optional[List[str]] = None
    metadata: dict = {}


class UpdateMessageStatusInput(BaseModel_):
    """Input schema for updating message execution status"""

    execution_status: ExecutionStatus


class UpdateMessageResultInput(BaseModel_):
    """Input schema for updating message result"""

    result: MessageResultData


class CreateMessageFeedbackInput(BaseModel_):
    """Input schema for creating message feedback"""

    type: FeedbackType
    comment: Optional[str] = None


class AssistantAgentPayload(BaseModel_):
    """Schema for assistant agent input payload"""

    user_id: str
    thread_id: str
    thread_message_id: str


# Step Operation Input Schemas


class CreateLLMStepOperationInput(BaseModel_):
    """Input schema for creating an LLM step operation"""

    message_id: str
    current_agent_name: str
    generation_name: str
    langfuse_url: Optional[str] = None
    knowledge_blocks_codes: List[str] = Field(default_factory=list)
    support_docs_codes: List[str] = Field(default_factory=list)


class CreateToolStepOperationInput(BaseModel_):
    """Input schema for creating a tool step operation"""

    message_id: str
    current_agent_name: str
    tool_name: str
    tool_args: Dict
    tool_result: ToolResult
