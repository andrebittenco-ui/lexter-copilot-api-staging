from typing import Union

from lexter_copilot.services.laas_assistant.actions.send_slack_notification import SendSlackNotificationAction, send_slack_notification

__all__ = [
    "send_slack_notification",
    "SendSlackNotificationAction",
]
Actions = Union[SendSlackNotificationAction,]
