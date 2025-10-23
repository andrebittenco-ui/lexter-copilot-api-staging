import os
from typing import Dict, List, Optional

import boto3
from pydantic import BaseModel, Field, SecretStr, model_validator
from pydantic.v1.utils import deep_update
from pydantic_settings import BaseSettings

from lexter_copilot.core.settings import get_config_file_by_stage

sm_client = boto3.client("secretsmanager")


class ConfigManager(BaseSettings):
    """Centralized configuration manager that reads from .env file"""

    SERVICE_NAME: str = "my-service"
    STAGE: str = "local"

    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "simple"
    RICH_LOG_WIDTH: int = 140

    AWS_ENDPOINT_URL: Optional[str] = None
    AWS_REGION_NAME: str = "us-east-1"
    AWS_PROFILE_NAME: Optional[str] = None
    AWS_DEFAULT_REGION: str = "us-east-1"
    PROFILE_NAME: Optional[str] = None

    ENABLE_TRACER_AND_METRICS: bool = False

    BUCKET_ML_WORKER: str = "backoffice-ml-worker"
    BUCKET_DOCUMENTS: Optional[str] = None
    BUCKET_RESOURCES: Optional[str] = None

    SNS_TOPIC_ML_WORKER: str = "arn:aws:sns:us-east-1:000000000000:backoffice-ml-worker.fifo"

    SF_IDENTIFIER: str = "sf_identifier"
    QUEUE_NAME: str = "sf_identifier.fifo"
    QUEUE_URL: Optional[str] = None

    SIMILAR_FINDER_BUCKET: str = "backoffice-ml-worker"
    SIMILAR_FINDER_QUEUE_URL: str = "http://localhost:4566/000000000000/similar-annotations.fifo"

    BACKOFFICE_API_RESPONSES_QUEUE_URL: str = "http://localhost:4566/000000000000/backoffice-api-responses.fifo"

    BACKOFFICE_API_URL: str = "http://0.0.0.0:8000"
    INTERNAL_OPS_AUTH_KEY: str = "internal_ops_auth_key"

    ALERT_SNS_TOPIC_ARN: Optional[str] = None
    LLM_LOAD_BALANCER_STT_MCH_ARN: Optional[str] = None
    PDF_HANDLER_STT_MCH_ARN: Optional[str] = None

    API_URL: Optional[str] = None
    API_AUTH_TOKEN: Optional[str] = None
    API_AUTH_TOKEN_ARN: Optional[str] = None

    COPILOT_API_URL: Optional[str] = None
    COPILOT_AUTH_TOKEN: Optional[str] = None
    COPILOT_AUTH_TOKEN_ARN: Optional[str] = None
    COPILOT_STT_MCH_ARN: Optional[str] = None

    QUESTION_INFERENCE_API_URL: Optional[str] = None
    QUESTION_INFERENCE_AUTH_TOKEN: Optional[str] = None
    QUESTION_INFERENCE_AUTH_TOKEN_ARN: Optional[str] = None
    QUESTION_INFERENCE_STT_MCH_ARN: Optional[str] = None

    DOCUMENTS_PIPELINE_API_URL: Optional[str] = None
    DOCUMENTS_PIPELINE_AUTH_TOKEN: Optional[str] = None
    DOCUMENTS_PIPELINE_AUTH_TOKEN_ARN: Optional[str] = None
    DOCUMENTS_PIPELINE_STT_MCH_ARN: Optional[str] = None

    EVENTS_DELIVERY_STREAM_NAME: Optional[str] = None
    TABLE_DETECTION_LAMBDA_ARN: Optional[str] = None
    DOCUMENT_TEMPLATES_LAMBDA_ARN: Optional[str] = None

    model_config = {"env_file": ".env", "extra": "allow"}


class SecretBase(BaseModel):
    """Base class for handling AWS Secrets Manager secrets with ARN/KEY pattern."""

    @model_validator(mode="before")
    @classmethod
    def load_secret_from_arn(cls, values: dict) -> dict:
        """Load secret values from AWS Secrets Manager using ARN fields."""
        if isinstance(values, dict):
            # Find all ARN fields in the values
            arn_fields = [k for k in values.keys() if k.endswith("SECRET_ARN")]

            for arn_field in arn_fields:
                key_field = arn_field.replace("_ARN", "_KEY")

                # Only load if we have an ARN but no corresponding key
                if values.get(arn_field) and not values.get(key_field):
                    if os.environ.get("SKIP_GET_CFG_SECRETS"):
                        secret_str = '{"my_secret": "any_secret"}'
                    else:
                        if values[arn_field].startswith("arn:aws:secretsmanager"):
                            secret_str = sm_client.get_secret_value(SecretId=values[arn_field])["SecretString"]
                        else:
                            # For future GCP support if needed
                            secret_str = values[arn_field]

                    values[key_field] = SecretStr(secret_str)

        return values


class AppConfigMain(BaseModel):
    STAGE: str
    SERVICE_NAME: str
    STACK_NAME: str
    AWS_DEFAULT_REGION: str
    ECR_REGISTRY: str
    ECS_CLUSTER_NAME: str
    ECR_REPO_MAX_IMAGE_COUNT: int = Field(default=10, ge=1)
    CERTIFICATE_ARN: str
    DOMAIN_NAME: str
    ENABLE_MONITORING: bool = True


class AppConfigHandlers(BaseModel):
    CHAT_API: str
    CHECK_FILES: str
    CHAT_WORKER: str
    CHAT_WORKER_MEMORY: int = Field(default=10240, ge=1024)
    ERROR_CALLBACK: str
    FRONT: str
    PROACTIVE_AGENTS: str


class AppConfigApi(BaseModel):
    API_URL: str
    API_URL_OUTPUT: str
    ML_WORKER_BUCKET_OUTPUT: str
    AUTH_KEY_SECRET_ARN_OUTPUT: str


class AppConfigExternalServices(BaseModel):
    LLM_LOAD_BALANCER_STT_MCH_ARN: str
    CHAT_WORKER_STT_MCH_ARN: str
    LLM_LOAD_BALANCER_ROLE_ARN: Optional[str] = None
    PREPROCESS_LAMBDA_ARN: str
    ALERT_SNS_TOPIC_ARN: str
    COPILOT_API_EXECUTION_ARN: str
    DOCUMENTS_PIPELINE_API_URL: str
    DOCUMENTS_PIPELINE_FRONT_URL: str
    COPILOT_API_URL: str
    USERS_API_URL: str
    EVENTS_DELIVERY_STREAM_ARN: str
    FEATURE_FLAGS_SLACK_CHANNEL_NAME: str
    LIA_DOCUMENTS_SLACK_CHANNEL_NAME: str
    LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME: str
    LIA_NEED_ACTION_SLACK_CHANNEL_NAME: str
    LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME: str
    ALERTAS_CONCIERGE_SLACK_CHANNEL_NAME: str
    ADMIN_URL: str
    ADDIN_URL: str
    BSP_SERVER_API_URL: str
    LAAS_UI_URL: str
    LAAS_CORE_API_URL: str
    FILE_CONVERTER_HOST: str
    GCP_LITE_LLM_API_URL: Optional[str] = None


class AppConfigFront(BaseModel):
    FRONT_URL_OUTPUT: str
    SERVICE_NAME: str
    DEFAULT_FARGATE_DESIRED_COUNT: int
    DEFAULT_FARGATE_CPU: int
    DEFAULT_FARGATE_MEMORY_LIMIT_MIB: int
    DEFAULT_FARGATE_CONTAINER_PORT: int
    COST_OPTIMIZATION_ENABLED: bool = False


class AppConfigTable(BaseModel):
    NAME: str


class AppConfigDataLake(BaseModel):
    """Configuration for data lake tables and databases used in jobs."""

    # Main database for queries
    DATABASE: str

    # Legal core tables (MongoDB collections)
    CLAIMS_TABLE: str
    EVENTS_TABLE: str
    TASKS_TABLE: str
    NOTES_TABLE: str
    MESSAGES_TABLE: str

    # Partner configuration table (Google Sheets)
    PARTNER_TABLE: str

    # Test data exclusions
    TEST_APPLICANTS_TABLE: str

    # Assistant processing tables
    ASSISTANT_ABANDONMENT_TABLE: str
    ASSISTANT_SOCIAL_SECURITY_TABLE: str


class AppConfigSecrets(SecretBase):
    """
    This class is used to get the secret values from the AWS Secrets Manager.
    Every secret has an ARN and a KEY. The KEY is the secret value.
    The name of the KEY is the ARN with the suffix _KEY.
    """

    GCP_LITE_LLM_API_SECRET_ARN: Optional[str] = None
    GCP_LITE_LLM_API_SECRET_KEY: Optional[SecretStr] = None

    LITE_LLM_API_SECRET_ARN: str
    LITE_LLM_API_SECRET_KEY: SecretStr

    TAVILY_API_SECRET_ARN: str
    TAVILY_API_SECRET_KEY: SecretStr

    JUIT_API_SECRET_ARN: str
    JUIT_API_SECRET_KEY: SecretStr

    DOCUMENTS_PIPELINE_AUTH_SECRET_ARN: str
    DOCUMENTS_PIPELINE_AUTH_SECRET_KEY: SecretStr

    USERS_API_AUTH_SECRET_ARN: str
    USERS_API_AUTH_SECRET_KEY: SecretStr

    AUTH_TOKEN_SECRET_ARN: str
    AUTH_TOKEN_SECRET_KEY: SecretStr

    LAUNCH_DARKLY_API_SECRET_ARN: str
    LAUNCH_DARKLY_API_SECRET_KEY: SecretStr

    COPILOT_API_SECRET_ARN: str
    COPILOT_API_SECRET_KEY: SecretStr

    BSP_SERVER_API_SECRET_ARN: str
    BSP_SERVER_API_SECRET_KEY: SecretStr

    GCP_SERVICE_ACCOUNT_SECRET_ARN: str
    GCP_SERVICE_ACCOUNT_SECRET_KEY: SecretStr

    GCP_ONCALL_ROTATION_CREDENTIALS_SECRET_ARN: str
    GCP_ONCALL_ROTATION_CREDENTIALS_SECRET_KEY: SecretStr

    LAAS_CORE_API_SECRET_ARN: str
    LAAS_CORE_API_SECRET_KEY: SecretStr

    FILE_CONVERTER_SECRET_ARN: str
    FILE_CONVERTER_SECRET_KEY: SecretStr

    LAAS_FIREBASE_PRIVATE_KEY_SECRET_ARN: str
    LAAS_FIREBASE_PRIVATE_KEY_SECRET_KEY: SecretStr

    GOOGLE_GENAI_API_SECRET_ARN: str
    GOOGLE_GENAI_API_SECRET_KEY: SecretStr

    ELEVEN_LABS_API_SECRET_ARN: str
    ELEVEN_LABS_API_SECRET_KEY: SecretStr

    SLACK_WEBHOOK_URL_AND_TOKEN_SECRET_ARN: str
    SLACK_WEBHOOK_URL_AND_TOKEN_SECRET_KEY: SecretStr

    LANGFUSE_PUBLIC_KEY_SECRET_ARN: str
    LANGFUSE_PUBLIC_KEY_SECRET_KEY: SecretStr

    LANGFUSE_SECRET_KEY_SECRET_ARN: str
    LANGFUSE_SECRET_KEY_SECRET_KEY: SecretStr


class LangfuseConfig(BaseModel):
    mask_input: bool
    mask_output: bool
    tags: List[str]
    base_url: str
    project_id: str


class AppConfigAgents(BaseModel):
    agnostic_complaint: Dict[str, str]
    agnostic_reply: Dict[str, str]
    fallback_default: Dict[str, str]
    notice: Dict[str, str]
    create_contracts: Dict[str, str]
    intent_clf: Dict[str, str]
    interlocutory_agnostic_appeal: Dict[str, str]
    evidence_and_required_documents: Dict[str, str]
    final_agnostic_appeal: Dict[str, str]
    interview_script: Dict[str, str]


class AppConfigAbandonment(BaseModel):
    LEXTER_COPILOT_QA_BUCKET_NAME: str
    DYNAMO_TABLE_NAME: str
    LEXTER_BSP_BUCKET_NAME: str
    DATA_ENG_BUCKET_NAME: str
    FIVETRAN_GOOGLE_SHEETS_BUCKET_NAME: str


class JobConfig(BaseModel):
    """Configuration for a specific job."""

    name: str
    output: str
    memory_size: int = 1024  # in MiB
    eph_storage: Optional[int] = None  # in GiB
    timeout: int = 9 * 60  # in seconds
    step_function_timeout: int = 60  # in seconds
    cronjob_expressions: List[str] = []  # list of cron expressions for scheduled execution
    dockerfile_path: str  # Path to Dockerfile if using custom image
    enabled: bool


class UnansweredClaimsJobConfig(JobConfig):
    """Configuration for unanswered claims monitoring job."""

    min_hours_since_last_contact: Optional[int] = None
    max_days_since_last_contact: Optional[int] = None
    query_limit: Optional[int] = None


class AutoAbandonClaimsJobConfig(JobConfig):
    """Configuration for auto abandon claims job."""

    days_threshold: Optional[int] = 5
    query_limit: Optional[int] = 1000

    # Stage-specific configurations
    stage_configs: Optional[Dict[str, Dict]] = None

    # Global alert configuration (fallback)
    slack_channel_override: Optional[str] = None
    alert_frequency_limit: Optional[int] = None


class JobConfigSharedResources(BaseModel):
    LEXTER_COPILOT_QA_BUCKET_NAME: str
    LEXTER_BSP_BUCKET_NAME: str
    DATA_ENG_BUCKET_NAME: str
    FIVETRAN_GOOGLE_SHEETS_BUCKET_NAME: str
    DYNAMO_TABLE_NAME: str
    MONGO_LEGAL_CORE_BUCKET_NAME: str


class DailyConversationMetricsJobConfig(JobConfig):
    """Configuration for daily conversation metrics job."""

    candidate_claims_limit: Optional[int] = 2000
    batch_size: Optional[int] = 50
    message_limit_per_claim: Optional[int] = 100


class ClaimExecutionCleanupJobConfig(JobConfig):
    """Configuration for claim execution cleanup job."""

    max_processing_time_hours: int = 2
    auto_fail_stuck: bool = True
    alert_threshold: int = 1


class LaasAgentTaskExecutionStageConfig(BaseModel):
    message_threshold_hours: int  # Hours since last message before triggering execution
    message_analysis_enabled: bool  # Whether message analysis is enabled
    group_threshold_minutes: int  # Time threshold for grouping consecutive messages
    max_severity_score: float  # Maximum severity score for consecutive messages


class LaasAgentTaskExecutionJobRuntimeConfig(BaseModel):
    """Runtime configuration for LAAS agent task execution job."""

    query_limit: int
    slack_channel_override: Optional[str] = None
    default_config: LaasAgentTaskExecutionStageConfig
    stage_configs: Optional[Dict[str, LaasAgentTaskExecutionStageConfig]] = None


class LaasAgentTaskExecutionJobConfig(JobConfig):
    """Configuration for LAAS agent task execution job."""

    runtime_config: LaasAgentTaskExecutionJobRuntimeConfig


class AppConfigJobs(BaseModel):
    """Configuration for jobs that run on schedules."""

    shared_resources: JobConfigSharedResources

    laas_abandonment_classification: Optional[JobConfig] = None
    laas_social_security_classification: Optional[JobConfig] = None
    laas_fup_administrative_case_proceedings: Optional[JobConfig] = None
    laas_unanswered_claims_monitoring: Optional[UnansweredClaimsJobConfig] = None
    laas_auto_abandon_claims: Optional[AutoAbandonClaimsJobConfig] = None
    laas_agent_task_execution: Optional[LaasAgentTaskExecutionJobConfig] = None
    daily_conversation_metrics: Optional[DailyConversationMetricsJobConfig] = None
    oncall_rotation: Optional[JobConfig] = None
    claim_execution: Optional[JobConfig] = None
    claim_execution_cleanup: Optional[ClaimExecutionCleanupJobConfig] = None

    @property
    def enabled_jobs(self) -> Dict[str, JobConfig]:
        """Get only enabled job configurations."""
        return {
            field_name: field_value
            for field_name, field_value in self.__dict__.items()
            if field_name != "shared_resources" and isinstance(field_value, JobConfig) and field_value.enabled
        }


class AppConfigManager(ConfigManager):
    AUTH_KEY_SECRET_NAME: str = "AUTH_KEY_SECRET_NAME"
    FRONT_URL: Optional[str] = None
    GCP_LITE_LLM_API_URL: Optional[str] = None
    LLM_LOAD_BALANCER_API_URL: Optional[str] = None
    LAMBDA_NAME: Optional[str] = None

    DEBUG_MODE: bool = False
    PROCESS_SKILL_LOCAL: bool = False  # If True, process skills locally; if False, use Step Functions
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "lambda"
    FEATURE_FLAGS_ENABLED: bool = os.getenv("FEATURE_FLAGS_ENABLED", "true").lower() in ("true", "1", "yes")
    AWS_DEFAULT_REGION: str = "us-east-1"
    AWS_DEFAULT_ACCOUNT: str
    ATHENA_QUERY_RESULTS_BUCKET: str
    RUN_QA_TASKS: bool = False

    main: AppConfigMain
    handlers: AppConfigHandlers
    api: AppConfigApi
    external_services: AppConfigExternalServices
    front: AppConfigFront
    table: AppConfigTable
    qa_table: AppConfigTable
    assistant_table: AppConfigTable
    secrets: AppConfigSecrets
    agents: AppConfigAgents
    jobs: Optional[AppConfigJobs] = None
    data_lake: Optional[AppConfigDataLake] = None
    langfuse: LangfuseConfig

    DEFAULT_COMPANY_ID: str
    DEFAULT_PARTNER_ID: str


def get_config_by_stage(stage: Optional[str] = None) -> AppConfigManager:
    """Load configuration from .env file and YAML files, with .env taking precedence."""
    # Get stage from .env file if not provided
    if stage is None:
        temp_config = ConfigManager()
        stage = temp_config.STAGE

    # Load YAML configs as defaults
    base_config = get_config_file_by_stage("base")
    stage_config = get_config_file_by_stage(stage)
    merge_dict = deep_update(base_config, stage_config)

    # AppConfigManager will automatically read from .env and override YAML values
    return AppConfigManager(**merge_dict)


cfg = get_config_by_stage()
