"""
Schemas para o serviço de gerenciamento de tasks.
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class TaskOperationType(str, Enum):
    """Tipos de operações que podem ser realizadas em tasks."""

    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


class TaskOperationResult(BaseModel):
    """Resultado de uma operação de task."""

    success: bool
    task_id: Optional[str] = None
    task_title: Optional[str] = None
    message: str
    operation_type: TaskOperationType


class CreateTaskInput(BaseModel, extra="allow"):
    """Input para criação de uma task."""

    title: str = Field(..., description="Título claro e descritivo da task")
    description: str = Field(..., description="Descrição detalhada da task")
    priority: Optional[str] = Field(default="MEDIUM", description="Prioridade da task (HIGH, MEDIUM, LOW)")
    ai_agent_flag: Optional[str] = Field(default="pending", description="Flag do AI agent para a task (none, pending, assigned, completed)")
    due_date: Optional[datetime] = Field(default=None, description="Data de vencimento como objeto datetime (será convertido para UTC)")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Metadados adicionais da task")


class UpdateTaskInput(BaseModel, extra="allow"):
    """Input para atualização de uma task."""

    task_id: str = Field(..., description="ID da task a ser atualizada")
    title: Optional[str] = Field(default=None, description="Novo título da task")
    description: Optional[str] = Field(default=None, description="Nova descrição da task")
    stage: Optional[str] = Field(default=None, description="Novo stage da task (A fazer, Em andamento, Feito, Cancelada)")
    priority: Optional[str] = Field(default=None, description="Nova prioridade da task (HIGH, MEDIUM, LOW)")
    ai_agent_flag: Optional[str] = Field(default=None, description="Flag do AI agent para a task (none, pending, assigned, completed)")
    due_date: Optional[datetime] = Field(default=None, description="Nova data de vencimento como objeto datetime (será convertido para UTC)")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Novos metadados da task")


class DeleteTaskInput(BaseModel, extra="allow"):
    """Input para remoção de uma task."""

    task_id: str = Field(..., description="ID da task a ser removida")
    reason: str = Field(..., description="Motivo da remoção")
