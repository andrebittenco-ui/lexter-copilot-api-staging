from typing import Tuple

from lexter_copilot import agents, schemas
from lexter_copilot.agents.base import BaseAgent

# LEGAL PIECE MACRO TYPES
INITIAL_PLEADING = "peca_inaugural"
RESPONSE = "resposta"
REVIEW_MOTION = "recurso"

# LEGAL PIECE MICRO TYPES
COMPLAINT = "inicial"
ANSWER = "contestacao"
REPLY = "replica"
APPEAL = "apelacao"
ORDINARY_APPEAL = "recurso_ordinaio"

# AREAS
CIVIL = "civel"
LABOR = "trabalhista"

# DECISION TYPE
TERMINATIVE_DECISIONS = "decisoes_terminativas"
INTERLOCUTORY_DECISIONS = "decisoes_interlocutoria"

subject_folder = "pieces"


def prepare_action_and_agent(
    action: schemas.SERVER_ACTIONS,
) -> Tuple[schemas.SERVER_ACTIONS, BaseAgent]:
    """
    Prepare the action and agent for the server.
    If the action is a create one piece action, determine the legal piece macro type and route it to the appropriate agent.
    """

    if action.legal_piece_macro_type == INITIAL_PLEADING:
        agent = agents.load_agent_by_client_version(subject_folder, "agnostic_complaint", action.client_version)()
        return action, agent
    elif action.legal_piece_macro_type == RESPONSE:
        return prepare_response_action_and_agent(action)
    elif action.legal_piece_macro_type == REVIEW_MOTION:
        return prepare_review_motion_action_and_agent(action)
    else:
        raise ValueError(f"Invalid legal piece macro type: '{action.legal_piece_macro_type}'")


def prepare_response_action_and_agent(
    action: schemas.CreateOnePieceAction,
) -> Tuple[schemas.CreateOnePieceAction, BaseAgent]:
    """
    Prepare the action and agent for a response.
    If the action is a replication, contestation, or appeal, convert it to the appropriate action type.
    """
    routed_action = action
    agent = agents.load_agent_by_client_version(subject_folder, "agnostic_reply", action.client_version)()
    return routed_action, agent


def prepare_review_motion_action_and_agent(
    action: schemas.CreateOnePieceAction,
) -> Tuple[schemas.CreateOnePieceAction, BaseAgent]:
    """
    Prepare the action and agent for a review motion.
    If the action is an appeal or ordinary appeal, convert it to the appropriate action type.
    """
    if action.decision_type == TERMINATIVE_DECISIONS:
        routed_action = action
        agent = agents.load_agent_by_client_version(subject_folder, "final_agnostic_appeal", action.client_version)()
    elif action.decision_type == INTERLOCUTORY_DECISIONS:
        routed_action = action
        agent = agents.load_agent_by_client_version(subject_folder, "interlocutory_agnostic_appeal", action.client_version)()
    return routed_action, agent


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    request_id = "24f89cf6-86b1-413d-b0c8-51d061afeaef"
    input_, output = try_get_execution_data(request_id)

    print("Input data type:", type(input_))
    print("Input data keys:", input_.model_dump().keys())
    print("Output data type:", type(output))
    print("Output data keys:", output.model_dump().keys())

    # Get last message action
    last_msg = input_.messages[-1]
    action = last_msg.actions[0] if last_msg.actions else None
    action.client_version = "stable"

    if action:
        # Test prepare_action_and_agent
        routed_action, agent = prepare_action_and_agent(action)
        print(f"Routed action: {routed_action.__class__.__name__}")
        print(f"Agent: {agent.__class__.__name__}")
