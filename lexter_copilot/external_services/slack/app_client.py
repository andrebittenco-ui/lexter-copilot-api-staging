import json
import traceback

from slack_sdk import WebClient

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg


def get_slack_client() -> WebClient:
    """Get Slack Web API client instance.

    Returns:
        WebClient: Initialized Slack client

    Raises:
        ValueError: If Slack API token is not properly configured
    """
    try:
        url_and_token_str = cfg.secrets.SLACK_WEBHOOK_URL_AND_TOKEN_SECRET_KEY.get_secret_value()
        token = json.loads(url_and_token_str).get("token", "any other token")

        return WebClient(token=token)
    except Exception as e:
        logger.error(f"Failed to initialize Slack client: {str(e)}\nTraceback: {traceback.format_exc()}")
        raise ValueError(f"Slack API token not properly configured: {str(e)}")


def get_slack_webhook_url() -> str:
    """Get Slack webhook URL from configuration.

    Returns:
        str: Slack webhook URL

    Raises:
        ValueError: If webhook URL is not properly configured
    """
    try:
        url_and_token_str = cfg.secrets.SLACK_WEBHOOK_URL_AND_TOKEN_SECRET_KEY.get_secret_value()
        webhook_url = json.loads(url_and_token_str)["webhook_url"]

        return webhook_url
    except Exception as e:
        logger.error(f"Failed to get Slack webhook URL: {str(e)}\nTraceback: {traceback.format_exc()}")
        raise ValueError(f"Slack webhook URL not properly configured: {str(e)}")


if __name__ == "__main__":
    slack_client = get_slack_client()
    print(slack_client.chat_postMessage(channel="internal-agent-lucas", text="Hello, world!"))
