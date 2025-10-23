from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage
from lexter_copilot.schemas.whatsapp import SimpleResponseResult, ToolResult, ToolResultType
from lexter_copilot.services.claim_configs import crud as claim_config_crud
from lexter_copilot.services.claim_configs.schemas import StageStatus


class UpdateClaimConfigDynamicStatusInput(BaseModel):
    """Input schema for updating claim config dynamic status."""

    partner_id: str = Field(description="ID do parceiro")
    claim_id: str = Field(description="ID do caso")
    stage: str = Field(description="Estágio do caso (ex: SCREENING, COMMERCIAL_CLOSURE, etc.)")
    content: str = Field(description="Conteúdo do status dinâmico para o estágio")


@tool(args_schema=UpdateClaimConfigDynamicStatusInput)
def update_claim_config_dynamic_status(
    partner_id: str,
    claim_id: str,
    stage: str,
    content: str,
) -> ToolResult:
    """Atualiza o status dinâmico de um caso específico para um estágio.

    Args:
        partner_id: ID do parceiro
        claim_id: ID do caso
        stage: Estágio do caso (ex: SCREENING, COMMERCIAL_CLOSURE, etc.)
        content: Conteúdo do status dinâmico para o estágio

    Returns:
        ToolResult indicando sucesso ou erro na atualização
    """
    try:
        logger.info(f"Updating claim config dynamic status for claim {claim_id}, stage {stage}")

        # Validate stage
        try:
            ClaimStage(stage.upper())
        except ValueError:
            valid_stages = [s.value for s in ClaimStage]
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Estágio inválido '{stage}'. Estágios válidos: {', '.join(valid_stages)}"),
            )

        # Create StageStatus object
        stage_status = StageStatus(
            stage=stage.upper(),
            content=content,
        )

        # Get database table
        table = get_assistant_table()

        # Update claim config dynamic status
        success = claim_config_crud.update_claim_config_dynamic_status(
            table=table,
            partner_id=partner_id,
            claim_id=claim_id,
            stage_status=stage_status,
        )

        if success:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(
                    message=f"Status dinâmico atualizado com sucesso para o caso {claim_id} no estágio {stage}.\nConteúdo: {content}"
                ),
            )
        else:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Falha ao atualizar status dinâmico para o caso {claim_id}"),
            )

    except ValueError as e:
        logger.error(f"Validation error updating claim config dynamic status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro de validação: {str(e)}"),
        )
    except Exception as e:
        logger.error(f"Error updating claim config dynamic status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"Erro ao atualizar status dinâmico do caso: {str(e)}"),
        )


# List of all claim config management tools
CLAIM_CONFIG_TOOLS = [
    update_claim_config_dynamic_status,
]
