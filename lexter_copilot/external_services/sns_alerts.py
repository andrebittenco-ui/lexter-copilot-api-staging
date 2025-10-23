import json
from typing import Any, Dict, Optional, Protocol, Union

import boto3

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.users_api import users_api
from lexter_copilot.front import urls
from lexter_copilot.schemas import PostChatMessageBody

sns_client = boto3.client("sns")

# Skip alerts for test and internal users
SKIP_ALERT_USER_IDS = {"test-user_id", "673fa3b63c215384759b6208"}


class BaseAgent(Protocol):
    """Protocol defining the required interface for BaseAgent"""

    __full_name__: str


def try_send_feature_flag_alert(
    input_: PostChatMessageBody,
    flag_key: str,
    agent: Optional[BaseAgent],
) -> None:
    """Sends feature flag alert with user and company metadata"""
    try:
        if input_.header_args and input_.header_args.user_id in SKIP_ALERT_USER_IDS:
            logger.info("Skipping feature flag alert for excluded user")
            return
        msg_dict = _build_feature_flag_message(input_, flag_key, agent)
        publish_alert(
            sns_client,
            msg_dict,
            channel_name=cfg.external_services.FEATURE_FLAGS_SLACK_CHANNEL_NAME,
        )
    except Exception as e:
        logger.error(f"Error sending feature flag alert: {str(e)}")


def _build_feature_flag_message(
    input_: PostChatMessageBody,
    flag_key: str,
    agent: Optional[BaseAgent],
) -> Dict[str, str]:
    message = ""
    agent_name = f"'{agent.__full_name__}'" if agent else "None"
    message = f"| Agent: {agent_name} | Feature flag: '{flag_key}' | Request ID: '{input_.header_args.request_id}' |"
    msg_dict = {"message": message}

    if input_.header_args:
        msg_dict = users_api.try_append_user_company_info(msg_dict, input_.header_args.user_id, input_.header_args.company_id)
        if input_.header_args.session_id and cfg.FRONT_URL:
            msg_dict["session_url"] = cfg.FRONT_URL + urls.session(input_.header_args.session_id)

    exec_arn = cfg.external_services.COPILOT_API_EXECUTION_ARN[:-1] + input_.header_args.request_id
    msg_dict["execution_url"] = get_execution_url(exec_arn)
    return msg_dict


def get_execution_url(
    exec_id: str,
    region=cfg.AWS_DEFAULT_REGION,
) -> str:
    base_url = f"https://{region}.console.aws.amazon.com/states/home?region={region}#/executions/details"
    return f"{base_url}/{exec_id}"


def send_error_alert(msg_dict: Dict[str, Any]) -> None:
    """Sends error alert to SNS topic"""
    try:
        channel_name = _get_channel_name(cfg.external_services.ALERT_SNS_TOPIC_ARN)
        publish_alert(
            sns_client,
            msg_dict,
            channel_name=channel_name,
        )
    except Exception as e:
        logger.error(f"Error sending error alert: {str(e)}")


def _get_channel_name(topic_arn: str) -> str:
    channel_name = topic_arn.split(":")[-1]
    return channel_name.replace("aws-alerts-", "") if channel_name.startswith("aws-alerts-") else channel_name


def publish_alert(
    sns_client,
    msg_dict: Union[dict, str],
    channel_name: str = "alertas",
    max_field_len: int = 500,
    topic_arn: Optional[str] = cfg.external_services.ALERT_SNS_TOPIC_ARN,
) -> Optional[Dict]:
    try:
        if not topic_arn:
            return None

        msg_dict_str = prepare_msg_dict_str(msg_dict, max_field_len) if isinstance(msg_dict, dict) else msg_dict
        msg = {"structuredMessage": {"message": msg_dict_str, "channelName": channel_name}}
        return sns_client.publish(TopicArn=topic_arn, Message=json.dumps(msg, indent=4))
    except Exception as e:
        logger.error("Failed to publish_alert", extra={"error": e, "alert_message": msg})


def prepare_msg_dict_str(msg_dict: dict, max_field_len: int = 500) -> str:
    msg_dict_str = "-" * 100 + "\n"
    for k, v in msg_dict.items():
        if isinstance(v, str) and v.startswith("https://"):
            msg_dict_str += f"> {k}: <{v}|{k}>\n"  # Slack link
        else:
            msg_dict_str += f"> {k}: `{str(v)[:max_field_len]}`\n"
    return msg_dict_str


def test_send_feature_flag_alert():
    """Test feature flag alert sending"""
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent
    from tests.samples import CREATE_INITIAL_PETITION_INPUT as input_

    flag_key = "test-feature-flag"
    agent = Agent()
    input_.header_args.user_id = "603d34158c4ec11478b775a2"
    input_.header_args.company_id = "5fd13c33e96a640f022410e6"
    try_send_feature_flag_alert(input_, flag_key, agent)
