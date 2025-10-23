from typing import Any, Dict, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.slack.app_client import get_slack_client
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage

ONCALL_USER_GROUP_ID = "S070RKAQ69W"
LEGAL_OPS_USER_GROUP_ID = "S0494L90528"
TEST_USER_GROUP_ID = "S093E4JP4K0"


def send_slack_message(message: SlackMessage, channel: Optional[str] = None) -> bool:
    """Send message to Slack channel.

    Args:
        message: Slack message with text and/or attachments
        channel: Optional channel override

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        slack_client = get_slack_client()
        target_channel = f"#{channel or 'alertas'}"

        # Build the message parameters
        message_params: Dict[str, Any] = {
            "channel": target_channel,
            "username": "Lexter Webhooks",
            "icon_emoji": ":lexter:",
        }

        # Add message text if provided
        if message.text:
            message_params["text"] = message.text

        # Add attachments if provided
        if message.attachments:
            message_params["attachments"] = [attachment.model_dump(exclude_none=True) for attachment in message.attachments]

        # Ensure we have either text or attachments
        if not message.text and not message.attachments:
            message_params["text"] = "Empty message - no text or attachments provided"
            logger.warning("Sending empty Slack message with fallback text")

        response = slack_client.chat_postMessage(**message_params)

        if not response["ok"]:
            logger.error(f"Failed to send Slack message: {response.get('error', 'Unknown error')}")
            # Try sending error to default channel
            slack_client.chat_postMessage(
                channel="#alertas",
                username="Lexter Webhooks",
                icon_emoji=":lexter:",
                text=f"Failed to send alert to channel {target_channel}. Check logs for details.",
            )
            return False

        return True

    except Exception as e:
        logger.exception(f"Error sending Slack message: {str(e)}")
        return False


if __name__ == "__main__":
    CHANNEL_NAME = "lia-stg-test-slack"

    # Red alert - for urgent actions (like screenshot example)
    send_slack_message(
        SlackMessage(
            text="🚨 Documentos coletados - Análise necessária",
            attachments=[
                SlackAttachment(
                    color_name="red",
                    fallback="🚨 Documentos coletados - Análise necessária",
                    fields=[
                        SlackField(title="Nome do Cliente", value="João da Silva", short=True),
                        SlackField(title="Tipo do Processo", value="BPC/LOAS", short=True),
                        SlackField(title="Status", value="Documentação completa para análise", short=True),
                        SlackField(
                            title="Documentos Recebidos",
                            value="✓ RG\n✓ CPF\n✓ Comprovante de Residência\n✓ Comprovante de Renda Familiar",
                            short=False,
                        ),
                    ],
                    footer="<https://example.com/claim/123|👉 Abrir Claim> • Responsável: Igor R. Romanelli",
                )
            ],
        ),
        CHANNEL_NAME,
    )

    # Yellow alert - for warnings/attention (like screenshot example)
    send_slack_message(
        SlackMessage(
            text=":bell: Lembrete de Perícia em 3 dias :bell:",
            attachments=[
                SlackAttachment(
                    color_name="yellow",
                    fallback=":bell: Lembrete de Perícia em 3 dias :bell:",
                    fields=[
                        SlackField(title="Nome do Cliente", value="(Elaine) Gabriel Pimenta dos Santos", short=True),
                        SlackField(title="Data da Perícia", value="03/07/2025", short=True),
                        SlackField(title="Tipo da Perícia", value="Perícia Médica", short=True),
                        SlackField(title="Status", value="Notificação Automática via Google Apps Script", short=True),
                    ],
                    footer="<https://example.com/claim/123|👉 Abrir Claim> • Responsável: Igor R. Romanelli • Enviado por Ask Docs to Client",
                )
            ],
        ),
        CHANNEL_NAME,
    )

    # Green alert - for success/informational
    send_slack_message(
        SlackMessage(
            text="✅ Perícia realizada com sucesso",
            attachments=[
                SlackAttachment(
                    color_name="green",
                    fallback="✅ Perícia realizada com sucesso",
                    fields=[
                        SlackField(title="Nome do Cliente", value="João da Silva", short=True),
                        SlackField(title="Data da Perícia", value="28/06/2025", short=True),
                        SlackField(title="Tipo da Perícia", value="Perícia Médica INSS", short=True),
                        SlackField(title="Status", value="Documentação completa para análise", short=True),
                    ],
                    footer="<https://example.com/claim/123|👉 Abrir Claim> • Responsável: Carlos Oliveira • Enviado por Front Desk",
                )
            ],
        ),
        CHANNEL_NAME,
    )
