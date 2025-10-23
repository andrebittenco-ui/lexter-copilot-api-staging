from typing import List, Literal, Optional

from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.services.laas_assistant.schemas import ThreadMessageEnhanced


def send_thread_message_slack_alert(
    title: str,
    fields: List[SlackField],
    thread_message: ThreadMessageEnhanced,
    request_id: str,
    channel: str = cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
    color_name: Literal["green", "yellow", "red"] = "red",
    user_group_id: Optional[str] = None,
) -> bool:
    """Helper function to send standardized alerts to Slack using send_slack_message.

    Args:
        title: Alert title
        fields: Alert message content
        thread_message: Thread message object to get thread and user info
        request_id: Request ID for langfuse trace URL
        channel: Slack channel to send to
        color_name: Color for the attachment ("green", "yellow", "red")
        user_group_id: Optional Slack user group ID to mention

    Returns:
        bool: True if successful, False otherwise
    """
    # Add user info field
    user = laas_client.get_user(thread_message.user_id)
    user_info = f"{user.name} ({user.email})"
    fields.append(SlackField(title="User Info", value=user_info))

    # Build footer with thread URL, langfuse trace, and agent info
    langfuse_url = urls.langfuse_trace(request_id)
    thread_url = urls.thread(thread_message.thread_id)
    agent_name = thread_message.agent_name or "Unknown Agent"
    footer_agent_str = f"Enviado por {agent_name}"
    footer_thread_str = f"<{thread_url}|👉 Abrir Thread>"
    footer_langfuse_str = f"<{langfuse_url}|👉 Abrir Trace>" if langfuse_url else None
    footer_str = " • ".join([part for part in [footer_agent_str, footer_thread_str, footer_langfuse_str] if part])

    # Create the Slack message
    attachment = SlackAttachment(
        fallback=title,
        color_name=color_name,
        fields=fields,
        footer=footer_str,
    )

    slack_message = SlackMessage(text=title, attachments=[attachment])

    return send_slack_message(slack_message, channel)


if __name__ == "__main__":
    from datetime import datetime

    from lexter_copilot.core.config import cfg
    from lexter_copilot.schemas.whatsapp import SimpleResponseResult, ToolResult, ToolResultType
    from lexter_copilot.services.laas_assistant.schemas import MessageRole, ThreadMessageEnhanced, ToolStepOperation

    tool_result = ToolResult(type=ToolResultType.SIMPLE_RESPONSE, content=SimpleResponseResult(message="Test result"))
    step_operation = ToolStepOperation(
        step_operation_id="step123",
        message_id="123",
        current_agent_name="TestAgent",
        timestamp=datetime.now(),
        tool_name="test_tool",
        tool_args={},
        tool_result=tool_result,
    )
    user_id = "68278e62c4c640674ec28138"  # test user id
    thread_message = ThreadMessageEnhanced.model_validate(
        {
            "message_id": "123",
            "thread_id": "456",
            "timestamp": datetime.now(),
            "role": MessageRole.USER,
            "user_id": user_id,
            "content": "Test content",
            "metadata": {},
            "step_operations": [step_operation],
        }
    )

    title = "Test Alert"
    request_id = "test-123"
    channel = cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME
    fields = [SlackField(title="Test Field", value="Test Value", short=True)]
    color_name = "green"

    success = send_thread_message_slack_alert(
        title=title,
        fields=fields,
        thread_message=thread_message,
        request_id=request_id,
        channel=channel,
        color_name=color_name,
    )

    print(f"Message sent successfully: {success}")
