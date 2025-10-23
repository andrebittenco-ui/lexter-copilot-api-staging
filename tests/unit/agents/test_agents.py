import importlib  # noqa

from lexter_copilot import agents
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import get_config_by_stage
from lexter_copilot.core.settings import AGENTS_BASE_DIR


def test_load_agent_by_client_version():
    """Checks if all agents listed in config files can be loaded."""
    cfg = get_config_by_stage()
    for agent_name, agent_cfg in cfg.agents:
        for client_version in agent_cfg:
            if agent_name in ["notice", "create_contracts", "interview_script"]:
                agent = agents.load_agent_by_client_version("advisory", agent_name, client_version)()
            elif agent_name in ["intent_clf", "fallback_default"]:
                agent = agents.load_agent_by_client_version("chat", agent_name, client_version)()
            elif agent_name in ["evidence_and_required_documents"]:
                agent = agents.load_agent_by_client_version("litigation", agent_name, client_version)()
            else:
                agent = agents.load_agent_by_client_version("pieces", agent_name, client_version)()
            assert agent is not None


def test_load_agents():
    agents_files = sorted([f for f in AGENTS_BASE_DIR.rglob("*/*/v*/__init__.py") if len(f.parts) - len(AGENTS_BASE_DIR.parts) == 4])
    failed_agents = []
    for agent_file in agents_files:
        try:
            subject_folder = agent_file.parent.parent.parent.name
            agent_name = agent_file.parent.parent.name
            agent_version = agent_file.parent.name
            agent = eval(f'importlib.import_module("lexter_copilot.agents.{subject_folder}.{agent_name}.{agent_version}").Agent')()
            assert agent.__subject_folder__ == subject_folder
            assert agent.__name__ == agent_name
            assert agent.__version__ == agent_version
        except Exception as e:
            failed_agents.append((agent_file, str(e)))
            logger.error(f"Failed to load {agent_file}: {e}")
    if failed_agents:
        error_details = "\n".join([f"- {agent_path}: {error}" for agent_path, error in failed_agents])
        raise Exception(f"Failed to load {len(failed_agents)} agents:\n{error_details}")
