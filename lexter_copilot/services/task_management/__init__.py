"""
Serviço de gerenciamento automático de tasks v2.0.

Este módulo fornece funcionalidades completas para gerenciamento automático de tasks,
incluindo criação, atualização, remoção e política de acompanhamento humanizado.

Nova funcionalidade v2.0:
- Sistema de acompanhamento humanizado (instruções do agente criam 2 tasks para eventos importantes)
- Conversão automática de timezone (Brasília → UTC)
- Horários inteligentes e timing inteligente para acompanhamento
- Nomenclatura clara: "Lembrete para [evento] no dia X"
- Política aplicada via instruções do agente (não tools separadas)
"""

from lexter_copilot.services.task_management.agents import task_management_agent
from lexter_copilot.services.task_management.logic import execute_automated_task_operations
from lexter_copilot.services.task_management.schemas import TaskOperationResult
from lexter_copilot.services.task_management.tools import convert_brasilia_to_utc, create_task, delete_task, update_task

__all__ = [
    # Função principal
    "execute_automated_task_operations",
    # Tools (apenas as 3 originais)
    "create_task",
    "update_task",
    "delete_task",
    # Utilitários de timezone e horários
    "convert_brasilia_to_utc",
    # Agente com política de acompanhamento integrada (2 tasks)
    "task_management_agent",
    # Schemas
    "TaskOperationResult",
]
