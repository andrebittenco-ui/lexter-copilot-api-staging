from typing import Literal, Optional

from lexter_copilot.core.config import cfg


def step_function(
    execution_id: str,
    region: str = cfg.AWS_DEFAULT_REGION,
) -> str:
    """Get AWS step function console URL for a given execution ID."""
    exec_arn = cfg.external_services.COPILOT_API_EXECUTION_ARN[:-1] + execution_id
    base_url = f"https://{region}.console.aws.amazon.com/states/home?region={region}#/executions/details"
    return f"{base_url}/{exec_arn}"


def claim(
    claim_id: str,
    aba: Optional[Literal["arquivos", "anotacoes", "historico", "conversa", "resumo", "tarefas"]] = None,
) -> str:
    """Get LAAS UI claim URL for a given claim ID."""
    base_url = f"{cfg.external_services.LAAS_UI_URL}/app/casos/{claim_id}"
    return f"{base_url}?aba={aba}" if aba else base_url


def document_pipeline_front(document_id: str) -> str:
    """Get documents pipeline front-end URL for a given document ID."""
    return f"{cfg.external_services.DOCUMENTS_PIPELINE_FRONT_URL}/Documento?document_id={document_id}"


def langfuse_trace(trace_id: Optional[str] = None) -> Optional[str]:
    """Get Langfuse trace URL for a given trace ID."""
    if not trace_id:
        return None
    return f"{cfg.langfuse.base_url}/project/{cfg.langfuse.project_id}/traces/{trace_id}"


def thread(thread_id: str) -> str:
    """Get LAAS UI thread URL for a given thread ID."""
    return f"{cfg.external_services.LAAS_UI_URL}/app/threads/{thread_id}"
