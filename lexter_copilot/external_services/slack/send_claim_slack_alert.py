from typing import List, Literal, Optional

from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, get_stage_description
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message


def send_claim_slack_alert(
    title: str,
    fields: List[SlackField],
    claim: Claim,
    request_id: str,
    agent_name: str,
    channel: str,
    color_name: Literal["green", "yellow", "red"] = "yellow",
    user_group_id: Optional[str] = None,
    execution_id: Optional[str] = None,
    aba: Optional[Literal["arquivos", "anotacoes", "historico", "conversa", "resumo", "tarefas"]] = None,
) -> bool:
    """Send standardized claim alert to Slack."""

    # Add stage and agent info field at the beginning
    stage_description = get_stage_description(claim.stage) if claim.stage else "Não especificado"
    fields.insert(0, SlackField(title="Etapa / Agente atual", value=f"`{stage_description}` / `{agent_name}`", short=True))

    # Prepare assignee info
    assignees_str = "Sem responsável"
    if claim.assignees:
        assignees_users = laas_client.get_users([a.id for a in claim.assignees])
        assignees_str = " | ".join([f"{u.name} ({u.email})" for u in assignees_users])

    # Add assignees field
    assignees_parts = [assignees_str]
    if user_group_id:
        assignees_parts.append(f"<!subteam^{user_group_id}>")
    assignees_value = " | ".join(assignees_parts)
    fields.append(SlackField(title="Responsáveis", value=assignees_value, short=True))

    # Add requester name field
    fields.append(SlackField(title="Requerente", value=claim.requester.name, short=True))

    # Add Step Function field if execution_id is provided
    if execution_id:
        step_function_url = urls.step_function(execution_id)
        fields.append(SlackField(title="Step Function", value=f"<{step_function_url}|👉 Abrir Step Function>"))

    # Build footer with claim URL, langfuse trace, and agent info (step function link moved to field)
    claim_url = urls.claim(claim.id, aba=aba)
    langfuse_url = urls.langfuse_trace(request_id)
    footer_agent_str = f"Enviado por {agent_name}" if agent_name else None
    footer_claim_str = f"<{claim_url}|👉 Abrir Claim>" if claim_url else None
    footer_langfuse_str = f"<{langfuse_url}|👉 Abrir Trace>" if langfuse_url else None
    footer_str = " • ".join([part for part in [footer_agent_str, footer_claim_str, footer_langfuse_str] if part])

    # Create the Slack message
    attachment = SlackAttachment(
        fallback=title,
        color_name=color_name,
        fields=fields,
        footer=footer_str,
    )

    slack_message = SlackMessage(text=title, attachments=[attachment])

    return send_slack_message(slack_message, channel)
