from lexter_copilot.external_services.slack.app_client import get_slack_client, get_slack_webhook_url
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackChannel, SlackField, SlackMessage, SlackUser
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.external_services.slack.users_channels import (
    get_slack_channel_by_name,
    get_slack_user_by_email,
    list_slack_channels,
    list_slack_users,
)

__all__ = [
    # Client functions
    "get_slack_client",
    "get_slack_webhook_url",
    # Schemas
    "SlackMessage",
    "SlackAttachment",
    "SlackField",
    "SlackUser",
    "SlackChannel",
    # Message sending
    "send_slack_message",
    # Users and channels
    "list_slack_users",
    "list_slack_channels",
    "get_slack_user_by_email",
    "get_slack_channel_by_name",
]
