"""
Tools para o agente de gerenciamento de tasks.
"""

from datetime import datetime
from typing import Any, Dict, Optional

import pytz
from langchain_core.tools import tool

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.services.task_management.schemas import CreateTaskInput, DeleteTaskInput, TaskOperationResult, TaskOperationType, UpdateTaskInput


def convert_brasilia_to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Converte datetime de horário de Brasília para UTC."""
    if dt is None:
        return None

    # Se já tem timezone, assumir que é Brasília e converter para UTC
    if dt.tzinfo is not None:
        return dt.astimezone(pytz.UTC)

    # Se não tem timezone, assumir que é horário de Brasília
    brasilia_tz = pytz.timezone("America/Sao_Paulo")
    brasilia_dt = brasilia_tz.localize(dt)
    return brasilia_dt.astimezone(pytz.UTC)


@tool(args_schema=CreateTaskInput)
def create_task(
    title: str,
    description: str,
    priority: Optional[str] = "MEDIUM",
    due_date: Optional[datetime] = None,
    metadata: Optional[Dict[str, Any]] = None,
    ai_agent_flag: Optional[str] = "pending",
    claim: Claim = None,
    **kwargs,
) -> TaskOperationResult:
    """Cria uma nova task baseada nos dados fornecidos."""
    logger.info(f"Creating task '{title}' for claim {claim.id if claim else 'unknown'}")

    # Converter due_date de Brasília para UTC se fornecido
    utc_due_date = convert_brasilia_to_utc(due_date)

    created_task = laas_client.create_task(
        claim_id=claim.id,
        partner_id=claim.partner_id,
        title=title,
        description=description,
        priority=priority,
        ai_agent_flag=ai_agent_flag,
        due_date=utc_due_date,
        **(metadata or {}),
    )

    if created_task and hasattr(created_task, "id"):
        task_id = created_task.id
        logger.info(f"Successfully created task: {task_id}")
        return TaskOperationResult(
            success=True, task_id=task_id, task_title=title, message=f"Task criada com sucesso: {title}", operation_type=TaskOperationType.CREATE
        )
    else:
        logger.error("Falha na criação da task - ID não retornado")
        return TaskOperationResult(
            success=False,
            task_id=None,
            task_title=title,
            message="Falha na criação da task - ID não retornado",
            operation_type=TaskOperationType.CREATE,
        )


@tool(args_schema=UpdateTaskInput)
def update_task(
    task_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    stage: Optional[str] = None,
    priority: Optional[str] = None,
    due_date: Optional[datetime] = None,
    ai_agent_flag: Optional[str] = None,
    claim: Claim = None,
    **kwargs,
) -> TaskOperationResult:
    """Atualiza uma task existente com novos dados."""
    logger.info(f"Updating task {task_id} for claim {claim.id if claim else 'unknown'}")

    # Buscar task existente para obter título se não fornecido
    existing_task = None
    try:
        existing_task = laas_client.get_task(task_id)
    except Exception as e:
        logger.warning(f"Could not fetch existing task {task_id}: {e}")

    # Determinar o título a ser usado
    final_title = title if title is not None else (existing_task.title if existing_task else "Título não disponível")

    updated_task = None
    update_fields = []

    if title is not None:
        updated_task = laas_client.update_task_title(task_id, title)
        update_fields.append("título")

    if description is not None:
        updated_task = laas_client.update_task_description(task_id, description)
        update_fields.append("descrição")

    if stage is not None:
        updated_task = laas_client.update_task_stage(task_id, stage)
        update_fields.append(f"stage para '{stage}'")

    if priority is not None:
        updated_task = laas_client.update_task_priority(task_id, priority)
        update_fields.append("prioridade")

    if ai_agent_flag is not None:
        updated_task = laas_client.update_task_ai_agent_flag(task_id, ai_agent_flag)
        update_fields.append("flag do AI agent")

    if due_date is not None:
        # Converter due_date de Brasília para UTC
        utc_due_date = convert_brasilia_to_utc(due_date)
        updated_task = laas_client.update_task_due_date(task_id, utc_due_date)
        update_fields.append("data de vencimento")

    if updated_task:
        logger.info(f"Successfully updated task: {task_id}")
        return TaskOperationResult(
            success=True,
            task_id=task_id,
            task_title=final_title,
            message=f"Task atualizada com sucesso - {', '.join(update_fields)}",
            operation_type=TaskOperationType.UPDATE,
        )
    else:
        logger.warning("Nenhum campo foi atualizado")
        return TaskOperationResult(
            success=False, task_id=task_id, task_title=final_title, message="Nenhum campo foi atualizado", operation_type=TaskOperationType.UPDATE
        )


@tool(args_schema=DeleteTaskInput)
def delete_task(
    task_id: str,
    reason: str,
    claim: Claim = None,
    **kwargs,
) -> TaskOperationResult:
    """Remove (arquiva) uma task existente."""
    logger.info(f"Deleting task {task_id} for claim {claim.id if claim else 'unknown'} - Reason: {reason}")

    # Buscar task existente para obter título
    existing_task = None
    try:
        existing_task = laas_client.get_task(task_id)
    except Exception as e:
        logger.warning(f"Could not fetch existing task {task_id}: {e}")

    task_title = existing_task.title if existing_task else "Título não disponível"

    archived_task = laas_client.archive_task(task_id)

    if archived_task:
        logger.info(f"Successfully deleted task: {task_id}")
        return TaskOperationResult(
            success=True,
            task_id=task_id,
            task_title=task_title,
            message=f"Task removida com sucesso - {reason}",
            operation_type=TaskOperationType.DELETE,
        )
    else:
        logger.error("Falha no arquivamento da task")
        return TaskOperationResult(
            success=False, task_id=task_id, task_title=task_title, message="Falha no arquivamento da task", operation_type=TaskOperationType.DELETE
        )
