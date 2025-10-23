from typing import List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import launchdarkly

# Feature flags
MIGRATE_LITE_LLM_COPILOT_API_GCP = "migrateLiteLLMCopilotApiGCP"
SKIP_SLEEP_ENABLE = "SkipSleepEnabled"
FUP_ADMINISTRATIVE_CASE_PROCEEDINGS = "FupAdministrativeCaseProceedingsEnabled"
FUP_AGENT_TASK_EXECUTION = "FupAgentTaskExecutionEnabled"
DAILY_CONVERSATION_METRICS = "DailyConversationMetricsEnabled"
GEMINI_AUDIO_GENERATION = "GeminiAudioGenerationEnabled"
ELEVEN_LABS_AUDIO_GENERATION = "ElevenLabsAudioGenerationEnabled"
CHIRP3_AUDIO_GENERATION = "Chirp3AudioGenerationEnabled"
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED = "AuditAdministrativeInstructionStageEnabled"
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED = "AuditAdministrativeInstructionStageTaskCreationEnabled"
USE_AUDIO_ACCELERATION = "UseAudioAcceleration"
BPC_CONTRACT_AGENT_V2 = "BpcContractAgentV2Enabled"

# List of all feature flags for easy access
FEATURE_FLAGS = [
    MIGRATE_LITE_LLM_COPILOT_API_GCP,
    SKIP_SLEEP_ENABLE,
    FUP_ADMINISTRATIVE_CASE_PROCEEDINGS,
    FUP_AGENT_TASK_EXECUTION,
    DAILY_CONVERSATION_METRICS,
    GEMINI_AUDIO_GENERATION,
    ELEVEN_LABS_AUDIO_GENERATION,
    CHIRP3_AUDIO_GENERATION,
    AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED,
    AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED,
    USE_AUDIO_ACCELERATION,
    BPC_CONTRACT_AGENT_V2,
]


def load_feature_flags(
    base_flags: List[str],
    user_id: Optional[str],
    company_id: Optional[str],
    user_phone_number: Optional[str],
) -> List[str]:
    """Load all enabled feature flags for both user and company contexts

    Args:
        base_flags: Initial list of feature flags
        user_id: Optional user ID to check user-specific flags
        company_id: Optional company ID to check company-specific flags
        user_phone_number: Optional user phone number to check user-specific flags

    Returns:
        List of enabled feature flags
    """
    if not cfg.FEATURE_FLAGS_ENABLED:
        return base_flags

    enabled_flags = set(base_flags or [])

    # Check user-specific flags
    if user_id:
        enabled_flags.update(flag_key for flag_key in FEATURE_FLAGS if launchdarkly.get_feature_flag_bool(flag_key, user_id))

    # Check company-specific flags
    if company_id:
        enabled_flags.update(flag_key for flag_key in FEATURE_FLAGS if launchdarkly.get_feature_flag_bool_by_company_id(flag_key, company_id))

    if user_phone_number:
        enabled_flags.update(
            flag_key for flag_key in FEATURE_FLAGS if launchdarkly.get_feature_flag_bool_by_phone_number(flag_key, user_phone_number)
        )

    logger.info(f"Enabled flags: {enabled_flags}")
    return list(enabled_flags)


if __name__ == "__main__":
    base_flags = []
    user_id = None
    company_id = "6716d7fd0af2dae4d1e60511"
    user_phone_number = "+5511982256236"
    load_feature_flags(base_flags, user_id, company_id, user_phone_number)
