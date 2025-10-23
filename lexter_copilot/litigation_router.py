from typing import Tuple

from lexter_copilot import agents, schemas
from lexter_copilot.agents.base import BaseAgent

subject_folder = "litigation"


def prepare_action_and_agent(
    action: schemas.SERVER_ACTIONS,
) -> Tuple[schemas.SERVER_ACTIONS, BaseAgent]:
    """
    Prepare the action and agent for the server.
    If the action is a create one piece action, determine the legal piece macro type and route it to the appropriate agent.
    """

    name = agents.SERVER_AGENT_LITIGATION_MAP[action.id]
    agent = agents.load_agent_by_client_version(subject_folder, name, action.client_version)()

    return action, agent
