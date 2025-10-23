"""
Lógica principal do serviço de gerenciamento de tasks.
"""
import json
from typing import List, Optional, Tuple
from uuid import uuid4

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
from lexter_copilot.memory.pieces.current_date import CurrentDateMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.memory.pieces.notes import NotesMemoryPiece
from lexter_copilot.memory.pieces.requester_info import RequesterInfoMemoryPiece
from lexter_copilot.memory.pieces.tasks import TasksMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.services.llm_invoke import invoke_llm
from lexter_copilot.services.partner_configs.crud import get_partner_config
from lexter_copilot.services.task_management.agents import task_management_agent
from lexter_copilot.services.task_management.schemas import TaskOperationResult, TaskOperationType
from lexter_copilot.services.task_management.tools import create_task, delete_task, update_task


def execute_automated_task_operations(
    claim_id: str,
    partner_id: Optional[str] = None,
    header_args: Optional[HeaderArgs] = None,
) -> Optional[bool]:
    """
    Executa operações automáticas de tarefas usando análise por LLM.

    Esta função usa um agente LLM para analisar o estado atual das tarefas de um claim
    e executar operações automáticas como criar, atualizar, completar ou cancelar tarefas
    baseado no contexto do caso e histórico de mensagens.

    Args:
        claim_id: ID do claim para análise
        partner_id: ID do parceiro (opcional, será extraído do claim se não fornecido)
        header_args: Header arguments for tracing and metadata (optional)

    Returns:
        True se operações foram executadas, False se nenhuma operação foi necessária, None em caso de erro
    """
    try:
        logger.info(f"Starting task management for claim {claim_id}")

        if not partner_id:
            claim = laas_client.get_claim(claim_id)
            partner_id = claim.partner_id

        # Create default header_args if not provided
        if header_args is None:
            header_args = HeaderArgs.model_validate(
                {
                    "x-claim-id": claim_id,
                    "x-partner-id": partner_id,
                    "x-lexter-origin": "task-management",
                    "x-source": "task-management-service",
                }
            )

        # 1. Inicializar memory pieces
        memory = _initialize_memory(claim_id, partner_id)

        # 2. Executar agente para analisar e executar operações
        operations_executed = _execute_task_management_agent(memory, header_args)

        return operations_executed if operations_executed is not None else False

    except Exception as e:
        logger.error(f"Error in task management for claim {claim_id}: {str(e)}")
        return None


def _initialize_memory(claim_id: str, partner_id: str) -> AgentMemory:
    """
    Inicializa as memory pieces necessárias para gerenciamento de tasks.

    Args:
        claim_id: ID do claim
        partner_id: ID do parceiro

    Returns:
        AgentMemory com todas as memory pieces carregadas
    """
    logger.info(f"Initializing memory pieces for claim {claim_id}")

    try:
        # Criar memory pieces básicas
        claim_mem = ClaimMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        requester_info_mem = RequesterInfoMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        tasks_mem = TasksMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        notes_mem = NotesMemoryPiece(partner_id=partner_id, claim_id=claim_id)
        current_date_mem = CurrentDateMemoryPiece(partner_id=partner_id, claim_id=claim_id)

        # Get partner config para claim config memory piece
        partner_config = get_partner_config(partner_id)

        claim_cfg_mem = ClaimCfgMemoryPiece(
            partner_id=partner_id, claim_id=claim_id, partner_config=partner_config, claim_mem=claim_mem, laas_messages_mem=laas_messages_mem
        )

        # Criar memory principal
        memory = AgentMemory(
            pieces={
                MemoryKey.CLAIM: claim_mem,
                MemoryKey.LAAS_MESSAGES: laas_messages_mem,
                MemoryKey.REQUESTER_INFO: requester_info_mem,
                MemoryKey.TASKS: tasks_mem,
                MemoryKey.NOTES: notes_mem,
                MemoryKey.CLAIM_CFG: claim_cfg_mem,
                MemoryKey.CURRENT_DATE: current_date_mem,
            }
        )

        logger.info(f"Memory pieces initialized successfully for claim {claim_id}")
        return memory

    except Exception as e:
        logger.error(f"Error initializing memory pieces for claim {claim_id}: {str(e)}")
        raise


def _execute_task_management_agent(
    memory: AgentMemory,
    header_args: HeaderArgs,
) -> Optional[bool]:
    """
    Executa o agente de gerenciamento de tasks usando o LLM.

    Args:
        memory: Memory do agente com todas as informações necessárias
        header_args: Header arguments for tracing and metadata

    Returns:
        True se operações foram executadas, None caso contrário
    """
    try:
        logger.debug("Invoking task management agent")

        # Invocar o agente
        response = invoke_llm(
            agent=task_management_agent,
            messages=[],  # Prompt completo já está no agent
            current_agent_name=task_management_agent.name,
            current_agent_version=task_management_agent.version,
            feature_flags=[],
            header_args=header_args,
            request_id=header_args.request_id or f"task-mgmt-{uuid4().hex}",
            skill_name="task_management",
            skill_version="1.0.0",
            memory=memory,
        )

        # Processar tool calls se existirem
        tool_calls = response.additional_kwargs.get("tool_calls")
        if not tool_calls:
            logger.info("No tool calls found in agent response")
            return None

        logger.info(f"Found {len(tool_calls)} tool calls in response")

        # Process all tool calls
        claim = memory.get_piece(MemoryKey.CLAIM).claim
        assert isinstance(claim, Claim)
        successful_operations = _process_tool_calls(tool_calls, claim, header_args)

        if successful_operations:
            # Organize results and send notifications
            combined_created, combined_updated, combined_deleted = _organize_operations_by_type(successful_operations)
            _send_consolidated_task_operations_slack_alert(combined_created, combined_updated, combined_deleted, claim, header_args)

            # Log final result
            result_message = _build_result_message(combined_created, combined_updated, combined_deleted)
            logger.info(result_message)
            return True

        return None

    except Exception as e:
        logger.error(f"Error executing task management agent: {str(e)}")
        return None


def _process_tool_calls(tool_calls: List[dict], claim: Claim, header_args: HeaderArgs) -> List[TaskOperationResult]:
    """
    Processa todas as chamadas de tools e retorna operações bem-sucedidas.

    Args:
        tool_calls: Lista de tool calls do LLM
        claim: Claim object
        header_args: Header arguments

    Returns:
        Lista de TaskOperationResult bem-sucedidos
    """
    successful_operations: List[TaskOperationResult] = []

    for tool_call in tool_calls:
        function_call = tool_call["function"]
        function_name = function_call["name"]

        try:
            # Parse arguments and add claim
            llm_args = json.loads(function_call["arguments"])
            llm_args["claim"] = claim
            llm_args.update(header_args.model_dump())

            # Execute the appropriate tool
            result = _execute_tool_by_name(function_name, llm_args)
            if result is None:
                continue

            # Process result if successful
            if result.success and result.task_id:
                successful_operations.append(result)

            logger.info(f"{function_name} executed: {result.message}")

        except Exception as e:
            logger.error(f"Error executing tool call {function_name}: {str(e)}")
            continue

    return successful_operations


def _execute_tool_by_name(function_name: str, llm_args: dict) -> Optional[TaskOperationResult]:
    """
    Executa a tool apropriada baseada no nome da função.

    Args:
        function_name: Nome da função a ser executada
        llm_args: Argumentos para a função

    Returns:
        TaskOperationResult ou None se função desconhecida
    """
    if function_name == create_task.name:
        return create_task.invoke(llm_args)
    elif function_name == update_task.name:
        return update_task.invoke(llm_args)
    elif function_name == delete_task.name:
        return delete_task.invoke(llm_args)
    else:
        logger.warning(f"Unknown tool call: {function_name}")
        return None


def _organize_operations_by_type(
    successful_operations: List[TaskOperationResult],
) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]], List[Tuple[str, str]]]:
    """
    Organiza operações bem-sucedidas por tipo.

    Args:
        successful_operations: Lista de TaskOperationResult bem-sucedidos

    Returns:
        Tupla com (created_tasks, updated_tasks, deleted_tasks) onde cada lista contém (task_id, task_title)
    """
    combined_created: List[Tuple[str, str]] = []
    combined_updated: List[Tuple[str, str]] = []
    combined_deleted: List[Tuple[str, str]] = []

    for result in successful_operations:
        task_data = (result.task_id, result.task_title or "Título não disponível")

        if result.operation_type == TaskOperationType.CREATE:
            combined_created.append(task_data)
        elif result.operation_type == TaskOperationType.UPDATE:
            combined_updated.append(task_data)
        elif result.operation_type == TaskOperationType.DELETE:
            combined_deleted.append(task_data)

    return combined_created, combined_updated, combined_deleted


def _build_result_message(created_tasks: List[Tuple[str, str]], updated_tasks: List[Tuple[str, str]], deleted_tasks: List[Tuple[str, str]]) -> str:
    """
    Constrói mensagem de resultado consolidada.

    Args:
        created_tasks: Lista de tuplas (task_id, task_title) de tasks criadas
        updated_tasks: Lista de tuplas (task_id, task_title) de tasks atualizadas
        deleted_tasks: Lista de tuplas (task_id, task_title) de tasks removidas

    Returns:
        Mensagem descrevendo as operações executadas
    """
    result_parts = []

    if created_tasks:
        tasks_list = [f"✅ {title}" for _, title in created_tasks]
        result_parts.append(f"Criadas {len(created_tasks)} tasks: {', '.join(tasks_list)}")

    if updated_tasks:
        tasks_list = [f"📝 {title}" for _, title in updated_tasks]
        result_parts.append(f"Atualizadas {len(updated_tasks)} tasks: {', '.join(tasks_list)}")

    if deleted_tasks:
        tasks_list = [f"🗑️ {title}" for _, title in deleted_tasks]
        result_parts.append(f"Removidas {len(deleted_tasks)} tasks: {', '.join(tasks_list)}")

    return f"Operações executadas: {'; '.join(result_parts)}." if result_parts else "Nenhuma operação foi executada com sucesso."


def _send_consolidated_task_operations_slack_alert(
    created_tasks: List[Tuple[str, str]],
    updated_tasks: List[Tuple[str, str]],
    deleted_tasks: List[Tuple[str, str]],
    claim: Claim,
    header_args: HeaderArgs,
) -> None:
    """
    Envia alerta Slack consolidado para todas as operações de tasks executadas.

    Args:
        created_tasks: Lista de tuplas (task_id, task_title) das tasks criadas
        updated_tasks: Lista de tuplas (task_id, task_title) das tasks atualizadas
        deleted_tasks: Lista de tuplas (task_id, task_title) das tasks removidas
        claim: Claim object
        header_args: Header arguments with request_id and other metadata
    """
    try:
        # Skip if no operations were performed
        if not any([created_tasks, updated_tasks, deleted_tasks]):
            return

        request_id = header_args.request_id or "unknown"
        agent_name = "Task Management Agent"

        operations_summary = []

        if created_tasks:
            tasks_list = [f"✅ {title}" for _, title in created_tasks]
            operations_summary.append(f"{len(created_tasks)} task(s) criada(s):\n" + "\n".join(tasks_list))

        if updated_tasks:
            tasks_list = [f"📝 {title}" for _, title in updated_tasks]
            operations_summary.append(f"{len(updated_tasks)} task(s) atualizada(s):\n" + "\n".join(tasks_list))

        if deleted_tasks:
            tasks_list = [f"🗑️ {title}" for _, title in deleted_tasks]
            operations_summary.append(f"{len(deleted_tasks)} task(s) removida(s):\n" + "\n".join(tasks_list))

        operations_text = "\n\n".join(operations_summary)
        color_name = "green" if created_tasks else "yellow"

        # Create summary of all operations
        total_operations = len(created_tasks) + len(updated_tasks) + len(deleted_tasks)
        summary = f"Executadas {total_operations} operações de task automaticamente com base na análise do caso"

        fields = [
            SlackField(title="Operações Realizadas", value=operations_text, short=False),
            SlackField(title="Resumo da Análise", value=f"```{summary}```", short=False),
        ]

        alert_result = send_claim_slack_alert(
            title="📋 Operações de Tasks Executadas",
            fields=fields,
            claim=claim,
            request_id=request_id,
            agent_name=agent_name,
            channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
            color_name=color_name,
            aba="tarefas",
            execution_id=getattr(header_args, "execution_id", None),
        )
        logger.info(f"Consolidated task operations Slack alert sent: {alert_result}")

    except Exception as e:
        logger.error(f"Error sending consolidated task operations Slack alert: {str(e)}")


if __name__ == "__main__":
    # Exemplo de uso direto
    claim_id = "684307550dfad8c3d22f4414"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    from lexter_copilot.schemas.base import HeaderArgs

    # Executar operações automáticas de tarefas
    result = execute_automated_task_operations(
        claim_id=claim_id,
        partner_id=partner_id,
    )

    if result is True:
        print("Task management completed successfully - operations were executed")
    elif result is False:
        print("Task management completed - no operations were needed")
    else:
        print("Task management failed or returned an error")
