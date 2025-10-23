"""
Tools para o agente de atualização de informações do aplicante.
"""

from langchain_core.tools import tool
from pydantic import BaseModel, Field, ValidationError

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
from lexter_copilot.schemas.whatsapp import NoFurtherActionResult, ToolResult, ToolResultType
from lexter_copilot.services.applicant_info.schemas import ApplicantInfoUpdate, ApplicantInfoValidationError


class UpdateApplicantInfoInput(BaseModel, extra="allow"):
    """
    Atualiza informações do aplicante no sistema LAAS.

    Use esta ferramenta para atualizar dados pessoais, de contato e endereço
    do requerente de um claim.
    """

    applicant_data: ApplicantInfoUpdate = Field(..., description="Dados do aplicante para atualização")
    confirmation_message: str = Field(default="Informações atualizadas com sucesso!", description="Mensagem de confirmação para o usuário")


@tool(args_schema=UpdateApplicantInfoInput)
def update_applicant_info(
    applicant_data: ApplicantInfoUpdate,
    confirmation_message: str,
    claim: Claim,
    **kwargs,
) -> ToolResult:
    """
    Atualiza informações do aplicante no sistema LAAS.

    Esta tool é OBRIGATÓRIA e deve ser usada para salvar as informações
    coletadas do aplicante no sistema.
    """
    validation_errors = []
    fields_updated = []

    logger.info(f"Starting applicant info update for claim {claim.id}")

    try:
        # Preparar dados para a API removendo campos None
        update_data = applicant_data.model_dump(exclude_none=True)

        if not update_data:
            logger.warning(f"No data to update for claim {claim.id}")
            return ToolResult(
                type=ToolResultType.NO_FURTHER_ACTION,
                content=NoFurtherActionResult(message="Nenhum dado foi fornecido para atualização."),
            )

        # Log dos dados que serão atualizados
        logger.info(f"Updating fields for claim {claim.id}: {list(update_data.keys())}")

        # Chamar a API do LAAS para atualizar as informações
        updated_claim = laas_client.update_claim_requester(claim_id=claim.id, **update_data)

        fields_updated = list(update_data.keys())

        # Log de sucesso
        logger.info(f"Successfully updated applicant info for claim {claim.id}. Fields: {fields_updated}")

        # Enviar notificação para Slack se campos importantes foram atualizados
        important_fields = {"name", "cpf", "email", "phone_number"}
        updated_important_fields = [field for field in fields_updated if field in important_fields]

        if updated_important_fields:
            try:
                send_claim_slack_alert(
                    title="📝 Informações do aplicante atualizadas 📝",
                    fields=[
                        SlackField(title="Aplicante", value=updated_claim.requester.name),
                        SlackField(title="Campos atualizados", value=", ".join(updated_important_fields)),
                        SlackField(title="Total de campos", value=str(len(fields_updated))),
                    ],
                    claim=updated_claim,
                    request_id="undefined",
                    agent_name="Applicant Info Agent",
                    channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
                    color_name="green",
                )
                logger.info(f"Slack notification sent for applicant info update: {claim.id}")
            except Exception as e:
                logger.error(f"Failed to send Slack notification for claim {claim.id}: {e}")

        return ToolResult(
            type=ToolResultType.NO_FURTHER_ACTION,
            content=NoFurtherActionResult(message=confirmation_message),
        )

    except ValidationError as e:
        # Capturar erros de validação do Pydantic
        for error in e.errors():
            field_name = error["loc"][0] if error["loc"] else "unknown"
            validation_errors.append(ApplicantInfoValidationError(field=field_name, message=error["msg"], value=str(error.get("input", ""))))

        logger.error(f"Validation errors for claim {claim.id}: {validation_errors}")

        return ToolResult(
            type=ToolResultType.NO_FURTHER_ACTION,
            content=NoFurtherActionResult(
                message=f"Erro de validação nos dados fornecidos: {'; '.join([f'{err.field}: {err.message}' for err in validation_errors])}"
            ),
        )

    except Exception as e:
        # Capturar outros erros (API, rede, etc.)
        error_message = str(e)

        logger.error(f"Failed to update applicant info for claim {claim.id}: {error_message}")

        return ToolResult(
            type=ToolResultType.NO_FURTHER_ACTION,
            content=NoFurtherActionResult(message="Ocorreu um erro interno ao atualizar suas informações. Tente novamente em alguns instantes."),
        )


# Tool registry para uso em agents
ALL_TOOLS = [update_applicant_info]

# Mapa de tools por nome
TOOLS_MAP = {tool.name: tool for tool in ALL_TOOLS}

# Nome da tool principal (será usado como required tool)
MAIN_TOOL_NAME = "update_applicant_info"
