import json
from typing import Any, Dict, Optional, Tuple

import requests

from lexter_copilot import enums, lexter_events, router, schemas, utils
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.chat.intent_clf.v1 import NON_BILLABLE_INTENTS
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.core.step_functions import BaseLambdaPayload, LambdaContext, init_handler, logger
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.logic.process_skill import process_skill_handler
from lexter_copilot.schemas.skills import ProcessSkillInput


def handler(event: Dict[str, Any], context: LambdaContext) -> dict:
    base_payload, _ = init_handler(event, context)

    if base_payload.Body.get("input_type") == "ProcessSkillInput":
        logger.info("Processing skill")
        input_ = ProcessSkillInput.model_validate(base_payload.Body)
        input_.execution_timestamp = base_payload.Context.Execution.StartTime.timestamp()
        output_dict = process_skill_handler(input_)
        return output_dict

    input_ = schemas.PostChatMessageBody.model_validate(base_payload.Body)
    input_.id_ = base_payload.Context.Execution.Name
    logger.info("Parsed event input")

    # Process last message
    last_msg = input_.messages[-1]
    if last_msg.actions:
        logger.info("Processing action")
        action = last_msg.actions[0]
        output = process_server_action(base_payload, input_, action)
    else:
        logger.info("Processing message without action")
        output = process_msg_wo_action(base_payload, input_)

    try_upsert_db(input_, output)
    logger.info("Inserted session and messages")

    output_dict = json.loads(output.model_dump_json(exclude_none=True))
    logger.info("Generated output_dict")

    if input_.callbackUrl:
        response = requests.put(input_.callbackUrl, json=output_dict)
        response.raise_for_status()
        logger.info("Callback to callback_url successful")

    if cfg.DEBUG_MODE and last_msg.actions:
        action = last_msg.actions[0]
        if action.__class__.__name__ != "CreateSummaryPetitionAction":
            send_debug_msg(input_, action)

    return output_dict


def process_server_action(
    base_payload: BaseLambdaPayload,
    input_: schemas.PostChatMessageBody,
    action: schemas.SERVER_ACTIONS,
) -> Tuple[schemas.OutputBody, schemas.SERVER_ACTIONS]:
    """
    Process the message with the server agent
    Use the action to determine which agent to use
    """
    routed_action, agent = router.prepare_action_and_agent(input_, action)
    send_start_event(input_, agent)
    output = agent.predict(input_, routed_action)
    send_end_event(base_payload, input_, output, routed_action=routed_action, base_agent=agent)

    return output


def send_debug_msg(
    input_: schemas.PostChatMessageBody,
    action: schemas.SERVER_ACTIONS,
):
    """Send a debug message to the callbackUrl with the agent and action info"""
    try:
        routed_action, agent = router.prepare_action_and_agent(input_, action)

        text = f"""[MENSAGEM DE DEBUG]
        - Id da mensagem: {input_.id_}
        - Agente carregado: {agent.__class__.__name__}
        - Ação carregada: {action.__class__.__name__}
        - Ação roteada: {routed_action.__class__.__name__}
        """
        for k, v in dict(routed_action).items():
            text = text + f"   - {k}: {v} \n"
        text = text + "Obs: id do agente tem que ser o mesmo da ação"
        msg = schemas.Message(text=text)
        debug_text = schemas.OutputBody(messages=[msg], billable=False)
        debug_text_dict = json.loads(debug_text.model_dump_json())
        if input_.callbackUrl:
            requests.put(input_.callbackUrl, json=debug_text_dict)
    except Exception as e:
        logger.error(f"Erro ao enviar mensagem de debug: {e}")


def process_msg_wo_action(
    base_payload: BaseLambdaPayload,
    input_: schemas.PostChatMessageBody,
) -> Tuple[schemas.OutputBody, schemas.IntentClfOutput]:
    """
    If message has no action, process it with intent_clf
    If intent_clf returns no message, process it with fallback
    """
    send_start_event(input_)

    ic_output = process_intent_clf(input_)
    resp_msg = ic_output.message

    if not resp_msg:
        resp_msg = process_fallback(input_)

    output = schemas.OutputBody(messages=[resp_msg], billable=is_billable(input_, resp_msg, ic_output))
    send_end_event(base_payload, input_, output, ic_output=ic_output)
    return output


def process_intent_clf(
    input_: schemas.PostChatMessageBody,
) -> schemas.IntentClfOutput:
    from lexter_copilot.agents.chat.intent_clf.v1 import Agent as IntentClfAgent

    ic_agent = IntentClfAgent()
    ic_output = ic_agent.predict(input_)
    return ic_output


def is_billable(
    input_: schemas.PostChatMessageBody,
    resp_msg: schemas.Message,
    ic_output: schemas.IntentClfOutput,
) -> bool:
    """Determine if the message is billable based on input and output message string, and intent_clf IntentClfOutput"""

    msg_input = input_.messages[-1].text
    len_msg_input = len(msg_input)
    len_msg_output = len(resp_msg.text)

    if any(intent in NON_BILLABLE_INTENTS for intent in ic_output.intents):
        billable = False
    elif (
        "oi" in msg_input.lower()
        or "olá" in msg_input.lower()
        or "olá" in msg_input.lower()
        or "obrigad" in msg_input.lower()
        or "valeu" in msg_input.lower()
        or len_msg_input < 5
    ) and (len_msg_input <= 30 and len_msg_output <= 250):
        billable = False
    else:
        billable = True
    return billable


def process_fallback(
    input_: schemas.PostChatMessageBody,
) -> schemas.Message:
    from lexter_copilot.agents.chat.fallback_default.v1 import Agent as FallbackDefaultAgent

    fd_agent = FallbackDefaultAgent()
    text = fd_agent.predict(input_)
    actions = []
    resp_msg = schemas.Message(text=text, actions=actions)
    return resp_msg


def send_start_event(input_: schemas.PostChatMessageBody, base_agent: Optional[BaseAgent] = None):
    """Send a start event to the events pipeline"""
    logger.info("Sending start event")
    last_msg = input_.messages[-1]
    start_payload = {
        "msg_text": last_msg.text,
        "agent_name": base_agent.__name__ if base_agent else None,
        "agent_version": base_agent.__version__ if base_agent else None,
        "action": {},
    }
    if last_msg.actions:
        action = last_msg.actions[0]
        start_payload["action"] = prepare_action_payload(action)

    lexter_events.send_event(
        input_.header_args,
        action=utils.get_action_from_input_messages(input_.messages),
        sub_action=enums.SubAction.START,
        external_id=input_.id_,
        payload=start_payload,
    )


def prepare_action_payload(action: schemas.SERVER_ACTIONS) -> dict:
    """Prepare the action payload for the start event"""
    action_payload = {}
    for key, value in dict(action).items():
        if isinstance(value, enums.Action):
            action_payload.update({key: value.name})
        elif isinstance(value, schemas.FileUserInput):
            action_payload.update(
                {
                    key: {
                        "source": value.source.name,
                        "cortexId": value.file.cortexId,
                        "documentId": value.file.documentId,
                    }
                }
            )

        elif isinstance(value, schemas.UserInput):
            source_name = value.source.name
            action_payload.update({key: {"source": source_name}})
            if source_name == "FILE":
                action_payload.update(
                    {
                        key: {
                            "cortexId": value.file.cortexId,
                            "documentId": value.file.documentId,
                        }
                    }
                )
        else:
            action_payload.update({key: value})
    return action_payload


def send_end_event(
    base_payload: BaseLambdaPayload,
    input_: schemas.PostChatMessageBody,
    output: schemas.OutputBody,
    routed_action: Optional[schemas.SERVER_ACTIONS] = None,
    ic_output: Optional[schemas.IntentClfOutput] = None,
    base_agent: Optional[BaseAgent] = None,
):
    """Send an end event to the events pipeline"""
    logger.info("Sending end event")
    end_payload = {
        "msg_intents": [i.id for i in ic_output.intents] if ic_output else None,
        "msg_text": output.messages[-1].text if output.messages else None,
        "retry_count": base_payload.Context.State.RetryCount,
        "action_id": routed_action.id.name if routed_action else None,
        "agent_name": base_agent.__name__ if base_agent else None,
        "agent_version": base_agent.__version__ if base_agent else None,
        **(output.metadata if output.metadata is not None else {}),
    }
    lexter_events.send_event(
        input_.header_args,
        utils.get_action_from_input_messages(input_.messages),
        enums.SubAction.END,
        external_id=input_.id_,
        payload=end_payload,
    )


def try_upsert_db(
    input_: schemas.PostChatMessageBody,
    output: schemas.PostChatMessageBody,
):
    """Try to upsert the session and messages in the database"""
    table = get_table()
    session_id = input_.header_args.session_id
    company_id = input_.header_args.company_id
    user_id = input_.header_args.user_id
    messages = output.messages

    m_crud.try_upsert_session_and_messages(table, session_id, company_id, user_id, messages)


if __name__ == "__main__":
    from lexter_copilot.core.settings import PROJ_DIR
    from lexter_copilot.core.step_functions import LambdaContext
    from lexter_copilot.experiments.utils import try_get_execution_data

    # Option 1: Use request_id to get execution data
    request_id = "b1430843-c7be-483c-841e-443b26379ec6"
    input_, output = try_get_execution_data(request_id)
    print("Input data type:", type(input_))
    print("Input data keys:", input_.model_dump().keys())

    # Option 2: Use json file
    fpath = PROJ_DIR / "chat_worker_event.json"
    if fpath.exists():
        event = json.loads(fpath.read_text())["Payload"]
        context = LambdaContext()
        context._aws_request_id = "test"
        output = handler(event, context)
        # print("Output from json file:", output)
