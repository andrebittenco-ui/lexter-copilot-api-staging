from typing import Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.schemas.whatsapp import SimpleResponseResult, ToolResult, ToolResultType
from lexter_copilot.services.claim_execution import crud as claim_execution_crud
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus


class GetClaimExecutionInput(BaseModel):
    """Input schema for getting a claim execution."""

    claim_id: str = Field(description="ID do caso")
    execution_id: str = Field(description="ID da execução")


class GetClaimExecutionsByClaimInput(BaseModel):
    """Input schema for getting claim executions by claim ID."""

    claim_id: str = Field(description="ID do caso")
    limit: int = Field(default=100, description="Limite de resultados (máximo 100)")


class GetClaimExecutionsByStatusInput(BaseModel):
    """Input schema for getting claim executions by status."""

    status: str = Field(description="Status das execuções (ACCEPTED, PROCESSING, COMPLETED, FAILED)")
    limit: int = Field(default=100, description="Limite de resultados (máximo 100)")


class UpdateClaimExecutionStatusInput(BaseModel):
    """Input schema for updating claim execution status."""

    claim_id: str = Field(description="ID do caso")
    execution_id: str = Field(description="ID da execução")
    status: str = Field(description="Novo status (ACCEPTED, PROCESSING, COMPLETED, FAILED)")
    error: Optional[str] = Field(default=None, description="Mensagem de erro opcional")


class DeleteClaimExecutionInput(BaseModel):
    """Input schema for deleting a claim execution."""

    claim_id: str = Field(description="ID do caso")
    execution_id: str = Field(description="ID da execução")


class DeleteClaimExecutionsByClaimInput(BaseModel):
    """Input schema for deleting all claim executions by claim ID."""

    claim_id: str = Field(description="ID do caso")


@tool(args_schema=GetClaimExecutionInput)
def get_claim_execution(
    claim_id: str,
    execution_id: str,
) -> ToolResult:
    """Busca uma execução específica de um caso.

    Args:
        claim_id: ID do caso
        execution_id: ID da execução

    Returns:
        ToolResult com os dados da execução ou erro se não encontrada
    """
    try:
        logger.info(f"Getting claim execution {execution_id} for claim {claim_id}")

        # Get database table
        table = get_assistant_table()

        # Get claim execution
        execution = claim_execution_crud.get_claim_execution(table, claim_id, execution_id)

        if execution is None:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Execução {execution_id} não encontrada para o caso {claim_id}"),
            )

        # Format execution data
        execution_data = execution.model_dump()
        formatted_message = f"""**Execução {execution_id}**
- **Caso**: {execution_data['claim_id']}
- **Status**: {execution_data['status']}
- **Timestamp**: {execution_data['timestamp']}
- **Input**: {execution_data['input']}
- **Erro**: {execution_data.get('error', 'N/A')}"""

        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=formatted_message),
        )

    except Exception as e:
        logger.error(f"Error getting claim execution: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao buscar execução: {str(e)}"),
        )


@tool(args_schema=GetClaimExecutionsByClaimInput)
def get_claim_executions_by_claim(
    claim_id: str,
    limit: int = 100,
) -> ToolResult:
    """Lista todas as execuções de um caso específico.

    Args:
        claim_id: ID do caso
        limit: Limite de resultados (máximo 100)

    Returns:
        ToolResult com a lista de execuções
    """
    try:
        logger.info(f"Getting claim executions for claim {claim_id}")

        # Get database table
        table = get_assistant_table()

        # Get claim executions
        response = claim_execution_crud.get_claim_executions_by_claim(table, claim_id, limit=limit)

        if not response.Items:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Nenhuma execução encontrada para o caso {claim_id}"),
            )

        # Format executions data
        executions_list = []
        for execution in response.Items:
            executions_list.append(f"- **{execution.execution_id}**: {execution.status} ({execution.timestamp})")

        formatted_message = f"""**Execuções do Caso {claim_id}**
Total: {len(response.Items)}

{chr(10).join(executions_list)}"""

        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=formatted_message),
        )

    except Exception as e:
        logger.error(f"Error getting claim executions by claim: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao buscar execuções do caso: {str(e)}"),
        )


@tool(args_schema=GetClaimExecutionsByStatusInput)
def get_claim_executions_by_status(
    status: str,
    limit: int = 100,
) -> ToolResult:
    """Lista todas as execuções com um status específico.

    Args:
        status: Status das execuções (ACCEPTED, PROCESSING, COMPLETED, FAILED)
        limit: Limite de resultados (máximo 100)

    Returns:
        ToolResult com a lista de execuções
    """
    try:
        logger.info(f"Getting claim executions with status {status}")

        # Validate status
        try:
            execution_status = ClaimExecutionStatus(status.upper())
        except ValueError:
            valid_statuses = [s.value for s in ClaimExecutionStatus]
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Status inválido '{status}'. Status válidos: {', '.join(valid_statuses)}"),
            )

        # Get database table
        table = get_assistant_table()

        # Get claim executions by status
        response = claim_execution_crud.get_claim_executions_by_status(table, execution_status, limit=limit)

        if not response.Items:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Nenhuma execução encontrada com status {status}"),
            )

        # Format executions data
        executions_list = []
        for execution in response.Items:
            executions_list.append(f"- **{execution.claim_id}** / **{execution.execution_id}**: {execution.timestamp}")

        formatted_message = f"""**Execuções com Status {status}**
Total: {len(response.Items)}

{chr(10).join(executions_list)}"""

        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=formatted_message),
        )

    except Exception as e:
        logger.error(f"Error getting claim executions by status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao buscar execuções por status: {str(e)}"),
        )


@tool(args_schema=UpdateClaimExecutionStatusInput)
def update_claim_execution_status(
    claim_id: str,
    execution_id: str,
    status: str,
    error: Optional[str] = None,
) -> ToolResult:
    """Atualiza o status de uma execução de caso.

    Args:
        claim_id: ID do caso
        execution_id: ID da execução
        status: Novo status (ACCEPTED, PROCESSING, COMPLETED, FAILED)
        error: Mensagem de erro opcional

    Returns:
        ToolResult indicando sucesso ou erro na atualização
    """
    try:
        logger.info(f"Updating claim execution {execution_id} status to {status}")

        # Validate status
        try:
            execution_status = ClaimExecutionStatus(status.upper())
        except ValueError:
            valid_statuses = [s.value for s in ClaimExecutionStatus]
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Status inválido '{status}'. Status válidos: {', '.join(valid_statuses)}"),
            )

        # Get database table
        table = get_assistant_table()

        # Update claim execution status
        success = claim_execution_crud.update_claim_execution_status(
            table=table,
            claim_id=claim_id,
            execution_id=execution_id,
            status=execution_status,
            error=error,
        )

        if success:
            message = f"Status da execução {execution_id} atualizado para {status}"
            if error:
                message += f"\nErro: {error}"
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=message),
            )
        else:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Falha ao atualizar status da execução {execution_id}"),
            )

    except Exception as e:
        logger.error(f"Error updating claim execution status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao atualizar status da execução: {str(e)}"),
        )


@tool(args_schema=DeleteClaimExecutionInput)
def delete_claim_execution(
    claim_id: str,
    execution_id: str,
) -> ToolResult:
    """Deleta uma execução específica de um caso.

    Args:
        claim_id: ID do caso
        execution_id: ID da execução

    Returns:
        ToolResult indicando sucesso ou erro na exclusão
    """
    try:
        logger.info(f"Deleting claim execution {execution_id} for claim {claim_id}")

        # Get database table
        table = get_assistant_table()

        # Delete claim execution
        success = claim_execution_crud.delete_claim_execution(table, claim_id, execution_id)

        if success:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Execução {execution_id} deletada com sucesso"),
            )
        else:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Falha ao deletar execução {execution_id}"),
            )

    except Exception as e:
        logger.error(f"Error deleting claim execution: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao deletar execução: {str(e)}"),
        )


@tool(args_schema=DeleteClaimExecutionsByClaimInput)
def delete_claim_executions_by_claim(
    claim_id: str,
) -> ToolResult:
    """Deleta todas as execuções de um caso específico.

    Args:
        claim_id: ID do caso

    Returns:
        ToolResult indicando sucesso ou erro na exclusão
    """
    try:
        logger.info(f"Deleting all claim executions for claim {claim_id}")

        # Get database table
        table = get_assistant_table()

        # Delete all claim executions
        success = claim_execution_crud.delete_claim_executions_by_claim(table, claim_id)

        if success:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Todas as execuções do caso {claim_id} foram deletadas com sucesso"),
            )
        else:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Falha ao deletar execuções do caso {claim_id}"),
            )

    except Exception as e:
        logger.error(f"Error deleting claim executions by claim: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao deletar execuções do caso: {str(e)}"),
        )


# List of all claim execution management tools
CLAIM_EXECUTION_TOOLS = [
    get_claim_execution,
    get_claim_executions_by_claim,
    get_claim_executions_by_status,
    update_claim_execution_status,
    delete_claim_execution,
    delete_claim_executions_by_claim,
]
