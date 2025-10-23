import json

import requests

from lexter_copilot import enums, lexter_events, router
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput

# Get table
qa_table = get_qa_table()


def process_skill_handler(
    input_: ProcessSkillInput,
) -> dict:
    """Handler for processing a skill"""
    output = process_skill(input_)
    logger.info("Processed skill")

    output_dict = json.loads(output.model_dump_json(exclude_none=True))
    logger.info("Generated output_dict")

    if input_.callbackUrl:
        response = requests.put(input_.callbackUrl, json=output_dict)
        response.raise_for_status()
        logger.info("Callback to callback_url successful")

    return output_dict


def process_skill(input_: ProcessSkillInput) -> ProcessSkillOutput:
    """Process a skill and return the output"""
    agent, version = router.load_agent_from_skill_input(input_)

    send_start_event(input_, agent)
    logger.info("Sent start event")

    output = agent.skill_predict(input_)

    send_end_event(input_, output, agent)
    logger.info("Sent end event")

    output.payload.update({"version": version})
    return output


def send_start_event(input_: ProcessSkillInput, base_agent: BaseAgent):
    """Send a start event to the events pipeline"""
    logger.info("Sending start event")
    input_.payload.update({"agent_name": base_agent.__name__})
    input_.payload.update({"agent_version": base_agent.__version__})
    lexter_events.send_event(
        input_.header_args,
        action=input_.skill_id,
        sub_action=enums.SubAction.START,
        external_id=input_.execution_id,
        payload=input_.payload,
    )


def send_end_event(
    input_: ProcessSkillInput,
    output_: ProcessSkillOutput,
    base_agent: BaseAgent,
):
    """Send an end event to the events pipeline"""
    logger.info("Sending end event")

    if output_.payload is None:
        output_.payload = {}  # Quando dá erro pode vir como None.
    output_.payload.update({"agent_name": base_agent.__name__})
    output_.payload.update({"agent_version": base_agent.__version__})
    lexter_events.send_event(
        input_.header_args,
        action=input_.skill_id,
        sub_action=enums.SubAction.END,
        external_id=output_.execution_id,
        payload=output_.payload,
    )


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    request_id = "b1430843-c7be-483c-841e-443b26379ec6"
    input_, _ = try_get_execution_data(request_id)

    if input_ is None:
        print(f"No execution data found for request ID: {request_id}")
    else:
        output_dict = process_skill_handler(input_)
        print(output_dict)
