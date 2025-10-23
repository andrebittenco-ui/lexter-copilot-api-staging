"""
Configurações específicas para LiteLL e APIs de LLM.
"""
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import get_config_by_stage
from lexter_copilot.external_services import feature_flags as feature_flags_service
from lexter_copilot.external_services import launchdarkly


def get_llm_api_config() -> tuple[str, str]:
    """
    Retorna a configuração da API LLM baseada na feature flag.

    Returns:
        tuple[str, str]: (api_key, base_url)
    """
    config = get_config_by_stage()

    if config.GCP_LITE_LLM_API_URL and launchdarkly.get_feature_flag_bool(feature_flags_service.MIGRATE_LITE_LLM_COPILOT_API_GCP):
        from lexter_copilot.core.app_logger import logger

        logger.info("Using GCP Lite LLM API")
        api_key = config.secrets.GCP_LITE_LLM_API_SECRET_KEY.get_secret_value()
        base_url = config.GCP_LITE_LLM_API_URL
    else:
        from lexter_copilot.core.app_logger import logger

        logger.info("Using AWS Lite LLM API")
        api_key = config.secrets.LITE_LLM_API_SECRET_KEY.get_secret_value()
        base_url = config.LLM_LOAD_BALANCER_API_URL

    return api_key, base_url


def get_llm_api_config_with_ghost() -> tuple[tuple[str, str], tuple[str, str] | None]:
    """
    Retorna as configurações da API LLM principal e ghost para testes de migração.

    Returns:
        tuple[tuple[str, str], tuple[str, str] | None]:
            ((main_api_key, main_base_url), (ghost_api_key, ghost_base_url) | None)
    """
    config = get_config_by_stage()

    # Verifica se a feature flag está ativa
    is_gcp_primary = config.GCP_LITE_LLM_API_URL and launchdarkly.get_feature_flag_bool(feature_flags_service.MIGRATE_LITE_LLM_COPILOT_API_GCP)

    if is_gcp_primary:
        # GCP é principal, AWS não é mais chamada
        logger.info("Using GCP Lite LLM API as primary")
        main_config = (config.secrets.GCP_LITE_LLM_API_SECRET_KEY.get_secret_value(), config.GCP_LITE_LLM_API_URL)
        ghost_config = None
    else:
        # AWS é principal, GCP é ghost (se disponível)
        logger.info("Using AWS Lite LLM API as primary")
        main_config = (config.secrets.LITE_LLM_API_SECRET_KEY.get_secret_value(), config.LLM_LOAD_BALANCER_API_URL)

        # Ghost request para GCP apenas se estiver configurado
        if config.GCP_LITE_LLM_API_URL:
            logger.info("GCP Lite LLM API configured as ghost request")
            ghost_config = (config.secrets.GCP_LITE_LLM_API_SECRET_KEY.get_secret_value(), config.GCP_LITE_LLM_API_URL)
        else:
            ghost_config = None

    return main_config, ghost_config


def log_ghost_request_result(
    action: str,
    main_success: bool,
    ghost_success: Optional[bool] = None,
    main_error: Optional[str] = None,
    ghost_error: Optional[str] = None,
    extra_metadata: Optional[dict] = None,
) -> None:
    """
    Logs estruturados para monitoramento de ghost requests.

    Args:
        action: Nome da ação (ex: "chat_completion", "audio_generation", "embedding_creation")
        main_success: Se a chamada principal foi bem-sucedida
        ghost_success: Se a chamada ghost foi bem-sucedida (None se não houve ghost)
        main_error: Erro da chamada principal (se houver)
        ghost_error: Erro da chamada ghost (se houver)
        extra_metadata: Metadados adicionais para análise
    """

    log_data = {
        "action": action,
        "main_success": main_success,
        "ghost_success": ghost_success,
        "main_error": main_error,
        "ghost_error": ghost_error,
        "has_ghost": ghost_success is not None,
        **(extra_metadata or {}),
    }

    # Log de acordo com o status
    if main_success and (ghost_success is None or ghost_success):
        logger.info("Ghost request comparison successful", extra=log_data)
    elif main_success and ghost_success is False:
        logger.warning("Ghost request failed while main succeeded", extra=log_data)
    elif not main_success and ghost_success:
        logger.warning("Main request failed while ghost succeeded", extra=log_data)
    elif not main_success:
        logger.error("Both main and ghost requests failed", extra=log_data)
