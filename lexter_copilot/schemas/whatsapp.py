from enum import Enum
from typing import Any, List, Literal, Optional, Union

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field, field_validator

from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.langfuse.api_client import LangfuseClient
from lexter_copilot.external_services.llm_load_balancer.schemas import Message
from lexter_copilot.services.knowledge_blocks.schemas import KnowledgeBlockConfig


class TaskToCreate(BaseModel):
    """Task creation result."""

    title: str = Field(description="Task title")
    priority: str = Field(description="Task priority")
    description: str = Field(description="Task description")
    ai_agent_flag: Optional[str] = Field(default=None, description="AI agent flag for the task")

    @field_validator("description", mode="before")
    @classmethod
    def convert_description_to_string(cls, v):
        """Convert description to string."""
        if v is None:
            return None
        return str(v)


class ToolAuditResult(BaseModel):
    """Result from auditing a tool call to verify if it's appropriate."""

    approved: bool = Field(description="Whether the tool call is approved and should proceed")
    issues: Optional[str] = Field(default=None, description="If not approved, a description of the issues that need to be addressed")
    task_to_create: Optional[List[TaskToCreate]] = Field(default=None, description="Tasks to be created when approved=false")

    @field_validator("issues", mode="before")
    @classmethod
    def convert_issues_to_string(cls, v):
        """Convert input to string."""
        if v is None:
            return None
        return str(v)


class ToolResultType(str, Enum):
    """Tipos de resultados possíveis para as tools."""

    AGENT_TRANSFER = "agent_transfer"
    SIMPLE_RESPONSE = "simple_response"
    NO_FURTHER_ACTION = "no_further_action"


class AgentTransferResult(BaseModel):
    """Resultado para transferência entre agentes."""

    agent_name: str = Field(
        ...,
        description="Nome do agente para o qual transferir",
    )
    formatted_message: Optional[str] = Field(
        default=None,
        description="Mensagem formatada para exibição",
    )


class SimpleResponseResult(BaseModel):
    """Resultado simples com uma string."""

    message: str = Field(..., description="Mensagem de resposta")


class NoFurtherActionResult(BaseModel):
    """Resultado indicando que não há mais ações necessárias."""

    message: str = Field(..., description="Mensagem informativa sobre o que foi processado")


class ToolResult(BaseModel):
    """Modelo base para resultados de tools."""

    type: ToolResultType = Field(..., description="Tipo do resultado")
    content: Union[
        AgentTransferResult,
        SimpleResponseResult,
        NoFurtherActionResult,
    ] = Field(..., description="Conteúdo do resultado")


class MessageCustomization(BaseModel):
    """Customization for the first message."""

    message: str
    support_docs_codes: List[str]
    position: Literal["before", "after"] = "after"  # Controls when the message is sent relative to docs


class SubAgent(BaseModel):
    """Subagent that uses instructions-based prompting."""

    # Model and tools configs
    name: str
    version: str = "1.0.0"
    model: str = "gpt-4o"
    max_tokens: int = 4096
    temperature: float = 0.1
    tools: List[BaseTool] = Field(default=[], description="List of LangChain tools created with @tool decorator")
    tool_choice: str = "auto"
    audit_tools_map: dict = {}  # Maps tool names to audit agent names
    goal: Optional[str] = None  # Used to help select knowledge blocks

    # Instructions-based prompting
    instructions: str = "You are a helpful Agent"

    complete_prompt: List[dict] = []  # If used, then instructions are ignored

    # First Message Customizations
    first_message_customizations: List[MessageCustomization] = []

    # Preprocess configs
    check_document_quality: bool = False
    dynamic_memory_reliability: bool = True
    support_docs_codes: List[str] = []
    auto_select_support_docs: bool = True  # Seleção automática de documentos de suporte
    knowledge_blocks_configs: List[KnowledgeBlockConfig] = []  # Novos blocos de conhecimento (configs)
    knowledge_blocks_codes: List[str] = []  # Novos blocos de conhecimento
    auto_select_knowledge: bool = True  # Seleção automática de blocos

    # Alert and AI control configs
    alert_message: Optional[str] = None  # If set, publishes this alert message when agent is used
    alert_on_usage: bool = True  # Whether to alert when blocks and support docs are used by this agent
    proceed_when_ai_disabled: bool = False  # Whether to proceed even if AI is not enabled

    def get_info(self) -> str:
        """Get basic info about the agent including name, description, goal and tools."""
        tool_names = [tool.name for tool in self.tools]
        info = {"name": self.name, "description": self.instructions, "goal": self.goal, "tools": tool_names}
        return str(info)

    def get_langfuse_prompt(self) -> str:
        """Get Langfuse prompt."""
        langfuse = LangfuseClient()
        prompt_name = self.name.lower().replace(" ", "_")
        prompt = langfuse.get_prompt(name=prompt_name, label=cfg.STAGE)
        # Build variables dict: {"_memory_REQUESTER_INFO": "{{/memory/REQUESTER_INFO}}", ...}
        variables = {
            var: "{{/memory/" + var.split("_memory_")[1] + "}}" if "_memory_" in var else "{{" + str(var) + "}}"
            for var in getattr(prompt, "variables", [])
        }
        prompt_compiled = langfuse.compile_prompt(prompt, variables)
        return prompt_compiled

    @classmethod
    def create_with_langfuse_prompt(cls, **kwargs) -> "SubAgent":
        # Create a temporary instance to compute the prompt
        temp = cls(**{**kwargs, "complete_prompt": []})  # Set empty to pass validation
        prompt = temp.get_langfuse_prompt()
        return cls(**{**kwargs, "complete_prompt": prompt})


class AgentOutput(BaseModel):
    memory: Optional[Any] = None  # Para Debug


class LaasWhatsappInternalAgentInput(BaseModel):
    """Schema for LaasWhatsappInternalBaseAgent input payload."""

    claim_id: str = Field(description="Claim ID")
    additional_messages: Optional[List[Message]] = Field(default=None, description="Optional structured messages to append to conversation context")
