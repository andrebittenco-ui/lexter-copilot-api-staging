import os
import tempfile

import boto3
from elevenlabs.client import ElevenLabs
from google import genai
from google.oauth2 import service_account
from openai import OpenAI

from lexter_copilot import api_client as cp
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.bsp_server.api_client import BSPServerApi
from lexter_copilot.external_services.copilot_api.api_client import CopilotApi
from lexter_copilot.external_services.documents_pipeline.api_client import DocumentsPipelineApi
from lexter_copilot.external_services.laas_core.api_client import LaasCoreApi
from lexter_copilot.external_services.laas_documents_pipeline.api_client import LaasDocumentsPipelineApi
from lexter_copilot.external_services.slack.app_client import get_slack_client


def get_google_service_account_credentials():
    """
    Gets Google Cloud service account credentials object.
    """
    service_account_key_json_content = cfg.secrets.GCP_SERVICE_ACCOUNT_SECRET_KEY.get_secret_value()

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as temp_file:
            temp_file.write(service_account_key_json_content.encode())
            temp_file_path = temp_file.name
    except Exception as e:
        raise RuntimeError(f"Erro ao criar o arquivo temporário: {e}")

    try:
        credentials = service_account.Credentials.from_service_account_file(
            temp_file_path,
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
        )
        return credentials
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)


documents_pipeline_client = DocumentsPipelineApi(
    api_url=cfg.external_services.DOCUMENTS_PIPELINE_API_URL,
    auth_token=cfg.secrets.DOCUMENTS_PIPELINE_AUTH_SECRET_KEY.get_secret_value(),
)

laas_documents_pipeline_client = LaasDocumentsPipelineApi(
    api_url=cfg.external_services.DOCUMENTS_PIPELINE_API_URL,
    auth_token=cfg.secrets.DOCUMENTS_PIPELINE_AUTH_SECRET_KEY.get_secret_value(),
)

lexter_copilot_client = cp.LexterCopilotApi(
    api_url=cfg.api.API_URL,
    auth_token=cfg.secrets.AUTH_TOKEN_SECRET_KEY.get_secret_value(),
)

copilot_client = CopilotApi(
    api_url=cfg.external_services.COPILOT_API_URL,
    auth_token=cfg.secrets.COPILOT_API_SECRET_KEY.get_secret_value(),
)

bsp_server_client = BSPServerApi(
    api_url=cfg.external_services.BSP_SERVER_API_URL,
    auth_token=cfg.secrets.BSP_SERVER_API_SECRET_KEY.get_secret_value(),
)

laas_client = LaasCoreApi(
    api_url=cfg.external_services.LAAS_CORE_API_URL,
    auth_token=cfg.secrets.LAAS_CORE_API_SECRET_KEY.get_secret_value(),
)

slack_client = get_slack_client()

# NOTE: autentique_client is now partner-specific. Use get_autentique_client_for_partner(partner_id) instead.

google_client = genai.Client(
    api_key=cfg.secrets.GOOGLE_GENAI_API_SECRET_KEY.get_secret_value(),
)

eleven_labs_client = ElevenLabs(
    api_key=cfg.secrets.ELEVEN_LABS_API_SECRET_KEY.get_secret_value(),
)

openai_client = OpenAI(
    api_key=cfg.secrets.GCP_LITE_LLM_API_SECRET_KEY.get_secret_value(),
    base_url=cfg.external_services.GCP_LITE_LLM_API_URL,
)

### Assume Role for LoadBalancer
if cfg.external_services.LLM_LOAD_BALANCER_ROLE_ARN:
    session = boto3.Session()
    sts = session.client("sts")
    response = sts.assume_role(RoleArn=cfg.external_services.LLM_LOAD_BALANCER_ROLE_ARN, RoleSessionName="copilot-sanbox-session")
    new_session = boto3.Session(
        aws_access_key_id=response["Credentials"]["AccessKeyId"],
        aws_secret_access_key=response["Credentials"]["SecretAccessKey"],
        aws_session_token=response["Credentials"]["SessionToken"],
    )
    load_balancer_stf_cliente = new_session.client("stepfunctions")
else:
    load_balancer_stf_cliente = boto3.client("stepfunctions")


sfn_client = boto3.client("stepfunctions")
