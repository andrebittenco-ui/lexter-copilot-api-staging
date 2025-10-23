from datetime import datetime
from typing import Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage
from lexter_copilot.schemas.whatsapp import SimpleResponseResult, ToolResult, ToolResultType
from lexter_copilot.services.claim_configs import crud as claim_config_crud
from lexter_copilot.services.claim_configs.schemas import StageStatus


class UpdateCaseStatusWithPreviewInput(BaseModel):
    """Input schema for updating case status with before/after preview."""

    partner_id: str = Field(description="ID do parceiro")
    claim_id: str = Field(description="ID do caso")
    stage: str = Field(description="Estágio do caso (ex: SCREENING, COMMERCIAL_CLOSURE, etc.)")
    new_content: str = Field(description="Novo conteúdo do status dinâmico para o estágio")


@tool(args_schema=UpdateCaseStatusWithPreviewInput)
def update_case_status_with_preview(
    partner_id: str,
    claim_id: str,
    stage: str,
    new_content: str,
) -> ToolResult:
    """Atualiza o status dinâmico de um caso e exibe um preview com ANTES e DEPOIS.

    Args:
        partner_id: ID do parceiro
        claim_id: ID do caso
        stage: Estágio do caso (ex: SCREENING, COMMERCIAL_CLOSURE, etc.)
        new_content: Novo conteúdo do status dinâmico para o estágio

    Returns:
        ToolResult com markdown mostrando ANTES e DEPOIS da alteração
    """
    try:
        logger.info(f"Updating case status with preview for claim {claim_id}, stage {stage}")

        # Validate stage
        try:
            ClaimStage(stage.upper())
        except ValueError:
            valid_stages = [s.value for s in ClaimStage]
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"Estágio inválido '{stage}'. Estágios válidos: {', '.join(valid_stages)}"),
            )

        # Get database table
        table = get_assistant_table()

        # Get current claim config to show "BEFORE"
        current_config = claim_config_crud.get_claim_config(table, claim_id)

        # Prepare before content
        if current_config and current_config.dynamic_status_by_stage and stage.upper() in current_config.dynamic_status_by_stage:
            before_content = current_config.dynamic_status_by_stage[stage.upper()].content
        else:
            before_content = "*(Nenhum status definido anteriormente)*"

        # Create StageStatus object
        stage_status = StageStatus(
            stage=stage.upper(),
            content=new_content,
        )

        # Update claim config dynamic status
        success = claim_config_crud.update_claim_config_dynamic_status(
            table=table,
            partner_id=partner_id,
            claim_id=claim_id,
            stage_status=stage_status,
        )

        if success:
            # Create markdown preview with BEFORE and AFTER
            markdown_preview = f"""# 📋 Atualização de Status do Caso

**Caso ID:** `{claim_id}`
**Estágio:** `{stage.upper()}`
**Data:** {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}

---

## 📊 **ANTES**
```
{before_content}
```

## ✅ **DEPOIS**
```
{new_content}
```

---

✅ **Status atualizado com sucesso!**
"""

            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=markdown_preview),
            )
        else:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"❌ Falha ao atualizar status dinâmico para o caso {claim_id}"),
            )

    except ValueError as e:
        logger.error(f"Validation error updating case status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"❌ Erro de validação: {str(e)}"),
        )
    except Exception as e:
        logger.error(f"Error updating case status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"❌ Erro ao atualizar status dinâmico do caso: {str(e)}"),
        )


class GetCaseStatusInput(BaseModel):
    """Input schema for getting case status."""

    claim_id: str = Field(description="ID do caso")
    stage: Optional[str] = Field(default=None, description="Estágio específico (opcional - se não fornecido, mostra todos)")


@tool(args_schema=GetCaseStatusInput)
def get_case_status(
    claim_id: str,
    stage: Optional[str] = None,
) -> ToolResult:
    """Obtém o status dinâmico atual de um caso.

    Args:
        claim_id: ID do caso
        stage: Estágio específico (opcional)

    Returns:
        ToolResult com o status atual do caso
    """
    try:
        logger.info(f"Getting case status for claim {claim_id}")

        # Get database table
        table = get_assistant_table()

        # Get current claim config
        current_config = claim_config_crud.get_claim_config(table, claim_id)

        if not current_config:
            return ToolResult(
                type=ToolResultType.SIMPLE_RESPONSE,
                content=SimpleResponseResult(message=f"❌ Configuração do caso {claim_id} não encontrada"),
            )

        # Prepare status information
        if stage:
            # Show specific stage
            stage_upper = stage.upper()
            if current_config.dynamic_status_by_stage and stage_upper in current_config.dynamic_status_by_stage:
                status_content = current_config.dynamic_status_by_stage[stage_upper].content
                markdown_output = f"""# 📋 Status do Caso - Estágio Específico

**Caso ID:** `{claim_id}`
**Estágio:** `{stage_upper}`

## 📊 Status Atual
```
{status_content}
```
"""
            else:
                markdown_output = f"""# 📋 Status do Caso - Estágio Específico

**Caso ID:** `{claim_id}`
**Estágio:** `{stage_upper}`

## 📊 Status Atual
```
*(Nenhum status definido para este estágio)*
```
"""
        else:
            # Show all stages
            markdown_output = f"""# 📋 Status Completo do Caso

**Caso ID:** `{claim_id}`

## 📊 Status por Estágio

"""
            if current_config.dynamic_status_by_stage:
                for stage_name, stage_status in current_config.dynamic_status_by_stage.items():
                    markdown_output += f"""### {stage_name}
```
{stage_status.content}
```

"""
            else:
                markdown_output += "*(Nenhum status dinâmico definido)*\n"

        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=markdown_output),
        )

    except Exception as e:
        logger.error(f"Error getting case status: {e}")
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"❌ Erro ao obter status do caso: {str(e)}"),
        )


# List of all case management tools
CASE_MANAGEMENT_TOOLS = [
    update_case_status_with_preview,
    get_case_status,
]
