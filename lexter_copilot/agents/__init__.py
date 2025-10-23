import importlib  # noqa F401
from typing import Optional

from lexter_copilot import enums
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import AGENTS_BASE_DIR

# TODO: This code should be deprecated after the ONE_PIECE_ROUTER is implemented

SERVER_AGENT_SUBJECT_MAP = {
    enums.Action.CREATE_LABOR_COMPLAINT: "pieces",
    enums.Action.CREATE_ONE_PIECE: "pieces",
    enums.Action.CREATE_NOTICE_ACTION: "advisory",
    enums.Action.CREATE_CONTRACTS_ACTION: "advisory",
    enums.Action.CREATE_EVIDENCE_AND_REQUIRED_DOCUMENT: "litigation",
    enums.Action.CREATE_INTERVIEW_SCRIPT_ACTION: "advisory",
}

SERVER_AGENT_ADVISORY_MAP = {
    enums.Action.CREATE_NOTICE_ACTION: "notice",
    enums.Action.CREATE_CONTRACTS_ACTION: "create_contracts",
    enums.Action.CREATE_INTERVIEW_SCRIPT_ACTION: "interview_script",
}

SERVER_AGENT_LITIGATION_MAP = {
    enums.Action.CREATE_EVIDENCE_AND_REQUIRED_DOCUMENT: "evidence_and_required_documents",
}


def load_agent_by_client_version(
    subject_folder: str,
    agent_name: str,
    client_version: str,
) -> BaseAgent:
    """
    Load agent by name and client version (stable, beta, etc.)
    """
    agent_cfg = getattr(cfg.agents, agent_name, {})
    if not agent_cfg:
        logger.warning(f"Config for agent '{agent_name}' not found. Using latest version as stable.")
        latest_version = get_latest_version_in_agent_folder(subject_folder, agent_name)
        if not latest_version:
            logger.error(f"Agent '{agent_name}' not found.")
            raise ValueError(f"Agent '{agent_name}' not found.")
        agent_cfg = {"stable": latest_version}

    if client_version not in agent_cfg:
        client_version = "stable"
        logger.warning(f"Agent '{agent_name}' with version '{client_version}' not found. Loading stable version.")

    agent_version = agent_cfg[client_version]

    try:
        Agent = eval(f'importlib.import_module("lexter_copilot.agents_v2.{subject_folder}.{agent_name}.{agent_version}").Agent')
    except (ImportError, AttributeError) as e:
        logger.warning(f"Agent '{agent_name}' with version '{agent_version}' not found in agents_v2. Details: {e}")
        try:
            Agent = eval(f'importlib.import_module("lexter_copilot.agents.{subject_folder}.{agent_name}.{agent_version}").Agent')
        except (ImportError, AttributeError) as e:
            logger.error(f"Agent '{agent_name}' with version '{agent_version}' not found in agents. Details: {e}")
            raise ValueError(f"Agent '{agent_name}' with version '{agent_version}' not found.")
    return Agent


def get_latest_version_in_agent_folder(
    subject_folder: str,
    agent_name: str,
) -> Optional[str]:
    """Get the latest version of an agent in the agents folder"""
    agent_folder = AGENTS_BASE_DIR / subject_folder / agent_name
    if not agent_folder.exists():
        logger.warning(f"Agent folder '{agent_folder}' not found.")
        return
    agent_versions = [p.name for p in agent_folder.iterdir() if p.is_dir() and p.name.startswith("v")]
    sorted_agent_versions = sorted(agent_versions, key=lambda x: int(x.split("v")[-1]))
    latest_version = sorted_agent_versions[-1] if sorted_agent_versions else None
    return latest_version


if __name__ == "__main__":
    subject_folder = "pieces"
    agent_name = "agnostic_complaint"
    client_version = "stable"
    Agent = load_agent_by_client_version(subject_folder, agent_name, client_version)
    agent = Agent()
