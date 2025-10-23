from typing import Dict, List, Literal, Optional

from pydantic import Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.sns_alerts import publish_alert, sns_client
from lexter_copilot.services.laas_assistant.schemas import ActionStatus, BaseAction


class SendSlackNotificationAction(BaseAction):
    """Action for sending a notification to a Slack channel."""

    type: Literal["SLACK_NOTIFICATION"] = "SLACK_NOTIFICATION"
    message: str = Field(..., description="Main message content for the notification")
    channel_name: str = Field(..., description="Name of the Slack channel to send the notification to")
    additional_info: Dict[str, str] = Field(default={}, description="Additional information to include in the notification as key-value pairs")
    message_type: Literal["AVISO", "ATENÇÃO", "AÇÃO", "PR"] = Field(
        default="AVISO", description="Type of message: AVISO (information), ATENÇÃO (warning), AÇÃO (action required), or PR (pull request)"
    )
    responsible_person: Optional[str] = Field(default=None, description="Person responsible for the action (for ATENÇÃO and AÇÃO types)")
    deadline: Optional[str] = Field(default=None, description="Deadline information (for AÇÃO type)")


def _process_context_replacements(text: str, context: Dict[str, str]) -> str:
    """Replace placeholders in text with corresponding values from context."""
    if not context or not text:
        return text

    result = text
    for placeholder, value in context.items():
        result = result.replace(f"<<{placeholder}>>", value)
    return result


def _get_header_emoji(message_type: str) -> str:
    """Get the appropriate emoji for a message type."""
    if message_type == "ATENÇÃO":
        return ":warning:"
    elif message_type == "AÇÃO":
        return ":rotating_light:"
    elif message_type == "PR":
        return ":beers:"
    else:  # Default for "AVISO"
        return ":information_source:"


def _format_header(message: str, message_type: str, user_email: Optional[str] = None, partner_name: Optional[str] = None) -> str:
    """Format the header line with emoji, message type, and user/partner info."""
    emoji = _get_header_emoji(message_type)

    if user_email and partner_name:
        return f"{emoji} [{message_type}] {message} por {user_email} ({partner_name})"
    elif user_email:
        return f"{emoji} [{message_type}] {message} por {user_email}"
    elif partner_name:
        return f"{emoji} [{message_type}] {message} ({partner_name})"
    else:
        return f"{emoji} [{message_type}] {message}"


def _process_additional_info(additional_info: Dict[str, str], context: Optional[Dict[str, str]] = None) -> List[str]:
    """Process additional info into formatted links."""
    links = []

    if not additional_info:
        return links

    for key, value in additional_info.items():
        if not value:
            continue

        processed_value = value
        if context:
            processed_value = _process_context_replacements(processed_value, context)

        if processed_value:
            links.append(f":link: <{processed_value}|{key}>")

    return links


def _format_slack_message(
    header: str,
    responsible_person: Optional[str] = None,
    deadline: Optional[str] = None,
    message_type: str = "AVISO",
    additional_links: Optional[List[str]] = None,
) -> str:
    """Format the complete slack message with proper prefixing."""
    message_parts = [header]

    # Add deadline for AÇÃO type
    if deadline and message_type == "AÇÃO":
        message_parts.append(f"• Prazo: {deadline}")

    # Add responsible person for ATENÇÃO and AÇÃO types
    if responsible_person and message_type in ["ATENÇÃO", "AÇÃO"]:
        message_parts.append(f":bust_in_silhouette: Responsável: {responsible_person}")

    # Add links
    if additional_links:
        message_parts.extend(additional_links)

    # Add "> " prefix to all lines
    formatted_lines = []
    for part in message_parts:
        part_lines = part.split("\n")
        formatted_lines.extend([f"> {line}" for line in part_lines])

    return "\n".join(formatted_lines)


def send_slack_notification(action: SendSlackNotificationAction) -> SendSlackNotificationAction:
    """Handler for sending notifications to Slack channels."""
    logger.info(f"Sending Slack notification to channel: {action.channel_name}")

    if action.status != ActionStatus.PENDING:
        logger.info(f"Skipping Slack notification to channel: {action.channel_name} because it's not pending")
        return action

    # 1. Process message with context replacements
    message = _process_context_replacements(action.message, action.context)

    # 2. Get user and partner information
    user_email = None
    partner_name = None

    if action.context and action.context.get("user_id"):
        user_id = action.context.get("user_id")
        user_email = laas_client.try_get_user_email(user_id)

    if action.context and action.context.get("partner_id"):
        partner_id = action.context.get("partner_id")
        partner_name = laas_client.try_get_partner_name(partner_id)

    # 3. Create header with user/partner info
    header = _format_header(message, action.message_type, user_email, partner_name)

    # 4. Process additional info as links
    links = _process_additional_info(action.additional_info, action.context)

    # 5. Format complete message
    formatted_message = _format_slack_message(
        header=header,
        responsible_person=action.responsible_person,
        deadline=action.deadline,
        message_type=action.message_type,
        additional_links=links,
    )

    # 6. Send the notification
    alert_res = publish_alert(
        sns_client=sns_client,
        msg_dict=formatted_message,
        channel_name=action.channel_name,
    )

    logger.info(f"Slack notification result: {alert_res}")

    action.status = ActionStatus.COMPLETED
    return action


if __name__ == "__main__":
    action = SendSlackNotificationAction(
        channel_name=cfg.external_services.LIA_DOCUMENTS_SLACK_CHANNEL_NAME,
        message="Test notification <<applicant_name>>",
        message_type="AVISO",
        additional_info={"Acessar Chat": "https://assistente-staging.lexter.ai/app/internal-whatsapp-assistant/chats?phoneNumber=<<phone_number>>"},
        context={"applicant_name": "John Doe", "phone_number": "5511999999999"},
    )
    send_slack_notification(action)
