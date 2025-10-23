from langchain_core.tools import tool

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.assistant.v1 import constants
from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.whatsapp import AgentTransferResult, ToolResult, ToolResultType


@tool
def transfer_to_legal_ops_default_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de operações legais quando precisar de informações sobre o sistema, saudações, ou qualquer outra solicitação que não seja específica dos outros agentes especializados."""
    logger.info("Transferring to Legal Ops Default Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.LEGAL_OPS_DEFAULT_AGENT),
    )


@tool
def transfer_to_dossier_generation_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de geração de dossiê quando precisar criar documentos ou relatórios."""
    logger.info("Transferring to Dossier Generation Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.DOSSIER_GENERATION_AGENT),
    )


@tool
def transfer_to_bpc_complaint_generation_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de geração de petição inicial quando precisar criar o documento."""
    logger.info("Transferring to BPC Complaint Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.BPC_COMPLAINT_GENERATION_AGENT),
    )


@tool
def transfer_to_information_collection_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de coleta de informações quando precisar coletar dados ou informações adicionais."""
    logger.info("Transferring to Information Collection Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.INFORMATION_COLLECTION_AGENT),
    )


@tool
def transfer_to_help_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de ajuda quando precisar de informações sobre o sistema, saudações, ou qualquer outra solicitação que não seja específica dos outros agentes especializados."""
    logger.info("Transferring to Help Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.HELP_AGENT),
    )


@tool
def transfer_to_case_management_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de gerenciamento de casos quando precisar alterar dados do caso, configurações, status dinâmico, ou outras operações de gerenciamento de casos."""
    logger.info("Transferring to Case Management Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.CASE_MANAGEMENT_AGENT),
    )


@tool
def transfer_to_task_creation_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de criação de tarefas quando precisar criar, organizar ou gerenciar tarefas relacionadas aos casos."""
    logger.info("Transferring to Task Creation Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.TASK_CREATION_AGENT),
    )


@tool
def transfer_to_claim_execution_agent(**kwargs) -> ToolResult:
    """Use isso para transferir para o agente de execução de casos quando precisar gerenciar execuções de casos, incluindo buscar, atualizar status, ou deletar execuções."""
    logger.info("Transferring to Claim Execution Agent")
    return ToolResult(
        type=ToolResultType.AGENT_TRANSFER,
        content=AgentTransferResult(agent_name=constants.CLAIM_EXECUTION_AGENT),
    )


# List of all transfer tools
TRANSFER_TOOLS = [
    transfer_to_dossier_generation_agent,
    transfer_to_information_collection_agent,
    transfer_to_help_agent,
    transfer_to_case_management_agent,
    transfer_to_task_creation_agent,
    transfer_to_bpc_complaint_generation_agent,
    transfer_to_claim_execution_agent,
]
