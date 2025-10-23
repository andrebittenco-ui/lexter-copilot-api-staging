import json
import re
from typing import Any, Dict, Tuple, Union

import requests

from lexter_copilot import enums, lexter_events, msgs, router, schemas, utils
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.core.step_functions import BaseLambdaPayload, LambdaContext, init_handler, logger
from lexter_copilot.external_services import urls as external_urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.external_services.sns_alerts import get_execution_url, send_error_alert
from lexter_copilot.external_services.users_api import users_api
from lexter_copilot.front import urls as front_urls
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.simple_utils import flatten_multiline_text

table = get_table()


def handler(event: Dict[str, Any], context: LambdaContext) -> dict:
    base_payload, _ = init_handler(event, context)  # noqa: F823

    if base_payload.Body.get("input_type") == "ProcessSkillInput":
        input_ = ProcessSkillInput.model_validate(base_payload.Body)
        return process_skill_error(base_payload, input_)

    body = base_payload.Body
    header_args = HeaderArgs.model_validate(body.get("header_args", {}))

    send_event_start(base_payload, header_args)

    exec_arn = cfg.external_services.COPILOT_API_EXECUTION_ARN[:-1] + base_payload.Context.Execution.Name
    msg_dict = {
        "message": f"| Service: '{base_payload.Context.StateMachine.Name}' | Request ID: '{header_args.request_id}' |",
        "execution_url": get_execution_url(exec_arn),
    }
    msg_dict = users_api.try_append_user_company_info(msg_dict, header_args.user_id, header_args.company_id)

    errors_dict = {k: v for k, v in body.items() if "error" in k}
    msg_dict = try_append_agents_info(msg_dict, errors_dict)
    msg_dict.update(errors_dict)

    if header_args.claim_id:
        claim = laas_client.get_claim(header_args.claim_id)
        msg_dict["Requerente"] = f"{claim.requester.name} ({claim.requester.phone})"
        msg_dict["URL do Caso"] = external_urls.claim(claim.id)

    if header_args.session_id and not header_args.claim_id:
        if "agents_found" in msg_dict and any("whatsapp_internal" in agent for agent in msg_dict["agents_found"]):
            phone_number = header_args.session_id
            msg_dict[
                f"Chat do Requerente ({phone_number})"
            ] = f"{cfg.external_services.ADDIN_URL}/app/internal-whatsapp-assistant/chats?phoneNumber={phone_number}"
        elif cfg.FRONT_URL:
            msg_dict["session_url"] = cfg.FRONT_URL + front_urls.session(header_args.session_id)

    msg_dict, output_dict = process_chat_worker_error(body, msg_dict)

    send_error_alert(msg_dict)

    send_event_end(base_payload, output_dict)

    return output_dict


def send_event_start(
    base_payload: BaseLambdaPayload,
    header_args: HeaderArgs,
):
    """Send start event"""
    input_, action_enum = prepare_input_and_action_enum(base_payload)
    if isinstance(input_, schemas.PostChatMessageBody) and hasattr(input_, "messages"):
        last_msg = input_.messages[-1]
        payload = {"msg_text": last_msg.text}
    else:
        payload = {}
    lexter_events.send_event(header_args, action_enum, enums.SubAction.START, external_id=base_payload.Context.Execution.Name, payload=payload)
    logger.info("start event sent")


def send_event_end(
    base_payload: BaseLambdaPayload,
    output_dict: dict,
):
    """Send end event"""
    input_, action_enum = prepare_input_and_action_enum(base_payload)
    payload = {
        "msg_text": output_dict["messages"][-1]["text"] if output_dict["messages"] else None,
        "msg_error": base_payload.Body.get("chat_worker_error") or base_payload.Body.get("check_files_error"),
    }
    lexter_events.send_event(input_.header_args, action_enum, enums.SubAction.END, external_id=base_payload.Context.Execution.Name, payload=payload)
    logger.info("end event sent")


def prepare_input_and_action_enum(
    base_payload: BaseLambdaPayload,
) -> Tuple[Union[schemas.PostChatMessageBody, ProcessSkillInput], enums.Action]:
    """Prepare input and action enum for chat worker"""
    if base_payload.Body.get("input_type") == "ProcessSkillInput":
        input_ = ProcessSkillInput.model_validate(base_payload.Body)
        action_enum = enums.Action(input_.skill_id)
    else:
        input_ = schemas.PostChatMessageBody.model_validate(base_payload.Body)
        input_.id_ = base_payload.Context.Execution.Name
        action_enum = utils.get_action_from_input_messages(input_.messages)
    return input_, action_enum


def try_append_agents_info(msg_dict: dict, errors_dict: dict) -> dict:
    """Try to append agents info to msg_dict"""
    text = str(errors_dict)
    pattern = r"agents/([^/]+/[^/]+/v\d+)"
    agents_strs = re.findall(pattern, text)
    if agents_strs:
        agents_strs = sorted(set(agents_strs))
        msg_dict["agents_found"] = agents_strs
    return msg_dict


def process_chat_worker_error(body: dict, msg_dict: dict) -> Tuple[dict, dict]:
    """Process error for chat worker"""
    if body.get("input_type") == "ProcessSkillInput":
        input_ = ProcessSkillInput.model_validate(body)
    else:
        input_ = schemas.PostChatMessageBody.model_validate(body)
        msg_dict["message_ids"] = [msg.id for msg in input_.messages]

    output = schemas.OutputBody(success=False, messages=[schemas.Message(text=msgs.DEFAULT_ERROR)])
    output_dict = json.loads(output.model_dump_json())
    logger.info("Error response generated")

    if input_.callbackUrl:
        response = requests.put(input_.callbackUrl, json=output_dict)
        response.raise_for_status()
        logger.info("Callback to error_callback_url successful")

    return msg_dict, output_dict


def process_skill_error(base_payload: BaseLambdaPayload, input_: ProcessSkillInput) -> dict:
    """Process error for skill"""
    try:
        agent, _ = router.load_agent_from_skill_input(input_)
        logger.info(f"Loaded agent {agent.__full_name__} for error handling")
        # self = agent
        agent.error_callback(base_payload, input_)
        output = schemas.OutputBody(success=False, messages=[schemas.Message(text=msgs.DEFAULT_ERROR)])
        return json.loads(output.model_dump_json())
    except Exception as e:
        logger.exception(f"Error processing skill error: {e}")
        return publish_fail_to_process_error(base_payload)


def publish_fail_to_process_error(base_payload: BaseLambdaPayload) -> dict:
    """Generate and publish generic error message with execution context"""
    # Build footer with URLs
    exec_arn = cfg.external_services.COPILOT_API_EXECUTION_ARN[:-1] + base_payload.Context.Execution.Name
    footer = f"<{get_execution_url(exec_arn)}|👉 Abrir Step Function>"

    # Extract error context from base payload
    error_context = {
        "state_machine": base_payload.Context.StateMachine.Name,
        "execution_id": base_payload.Context.Execution.Name,
        "input_type": base_payload.Body.get("input_type"),
        "errors": {k: v for k, v in base_payload.Body.items() if "error" in k},
    }

    # Create error fields for Slack message
    error_fields = [
        SlackField(title="Error Type", value="Execution Failure", short=True),
        SlackField(title="State Machine", value=error_context["state_machine"], short=True),
        SlackField(title="Input Type", value=error_context["input_type"] or "Unknown", short=True),
    ]

    # Add error details if present
    if error_context["errors"]:
        for error_key, error_value in error_context["errors"].items():
            error_str = flatten_multiline_text(str(error_value)).replace("`", " ")[:200]
            error_fields.append(SlackField(title=error_key, value=f"`{error_str}`", short=False))
    # Create Slack message with enhanced context
    message = SlackMessage(
        text=f"🚨 Execution failed: `{error_context['execution_id']}`",
        attachments=[
            SlackAttachment(
                color_name="red",
                fallback=f"Execution failed: {error_context['execution_id']}",
                fields=error_fields,
                footer=footer,
            )
        ],
    )

    # Send the Slack message
    success = send_slack_message(message, channel=cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME)

    if success:
        logger.info(f"Slack alert sent for execution failure: {error_context['execution_id']}", extra=error_context)
    else:
        logger.error(f"Failed to send Slack alert for execution failure: {error_context['execution_id']}", extra=error_context)

    # Return error response
    output = schemas.OutputBody(success=False, messages=[schemas.Message(text=msgs.DEFAULT_ERROR)])
    return json.loads(output.model_dump_json())


if __name__ == "__main__":
    from lexter_copilot.core.settings import PROJ_DIR
    from lexter_copilot.core.step_functions import LambdaContext

    fpath = PROJ_DIR / "error_callback_event.json"
    event = json.loads(fpath.read_text())["Payload"]

    context = LambdaContext()
    context._aws_request_id = "test"

    output = handler(event, context)
