"""Chat session logic for WhatsApp Chat Simulator."""

from typing import Optional

from rich.console import Console

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew import CrewManager
from lexter_copilot.agents.communication.laas_whatsapp_internal.reset_claim import reset_claim
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.api import post_user_message_to_laas
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.display import display_agent_debug_panels
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import load_chat_history_from_file, post_chat_history_to_laas
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.styling import create_welcome_panel, get_user_input
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.utils import setup_colorful_logging
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.services.claim_configs.crud import update_claim_config_current_agent
from lexter_copilot.services.partner_configs.crud import CARREIRA_PARTNER_CONFIG
from tests import samples as smp


def setup_environment_validation():
    """Validate that we're running in the correct environment."""
    if cfg.STAGE != "staging":
        logger.error("This function can only be run in staging environment")
        return False
    return True


def setup_header_args(claim_id: Optional[str] = None) -> HeaderArgs:
    """Set up header arguments for the chat session."""
    header_args = smp.HEADER_ARGS

    # Get partner_id from claim if claim_id is provided, otherwise use default
    if claim_id:
        try:
            claim = laas_client.get_claim(claim_id)
            header_args.partner_id = claim.partner_id
            logger.info(f"Using partner_id from claim: {claim.partner_id}")
        except Exception as e:
            logger.error(f"Failed to get claim {claim_id}: {e}. Using default partner_id")
            header_args.partner_id = CARREIRA_PARTNER_CONFIG.partner_id
    else:
        header_args.partner_id = CARREIRA_PARTNER_CONFIG.partner_id

    header_args.claim_id = claim_id
    header_args.session_id = claim_id if claim_id else "5511950206297"
    header_args.user_id = "test-user_id"
    return header_args


def setup_claim_config(
    header_args: HeaderArgs,
    claim_id: str,
    reset_config: Optional[bool],
    stage: Optional[ClaimStage],
    force_ai_mode: Optional[bool],
):
    """Set up claim configuration."""
    # Reset claim config if requested
    if reset_config and header_args.partner_id and claim_id:
        success = reset_claim(header_args.partner_id, claim_id)
        if success:
            logger.info(f"Claim config for {claim_id} has been reset")
        else:
            logger.error("Failed to reset claim config")

    if stage:
        laas_client.update_claim_stage(
            claim_id=claim_id,
            stage=stage,
        )
        logger.info(f"Claim stage updated to: {stage.value}")

    # Update chat mode to AI if requested
    if force_ai_mode:
        logger.info("Chat mode updated to AI")


def update_claim_current_agent(
    claim_id: str,
    agent_name: Optional[str],
    partner_id: str,
):
    """Update the current agent for a claim using local CRUD operations."""
    if not claim_id or not agent_name:
        logger.warning("No claim_id or agent_name provided, cannot update current agent")
        return

    try:
        table = get_assistant_table()
        success = update_claim_config_current_agent(
            table=table,
            partner_id=partner_id,
            claim_id=claim_id,
            current_agent_name=agent_name,
        )
        if success:
            logger.info(f"Claim current agent updated to: {agent_name}")
        else:
            logger.error("Failed to update claim current agent")
    except Exception as e:
        logger.error(f"Failed to update claim current agent: {e}")


def run_claim(
    claim_id: str,
    initial_subagent_name: Optional[str],
    history_file: Optional[str],
    reset_config: Optional[bool],
    stage: Optional[ClaimStage],
    force_ai_mode: Optional[bool],
):
    """Run a chat session with the WhatsApp internal agent.

    Args:
        initial_subagent_name: Name of the initial agent to start the chat with
        history_file: Path to a JSON file containing previous chat history (optional)
        claim_id: Applicant claim ID to use as session ID (optional)
        reset_config: Whether to reset (delete) the applicant config before starting
        stage: Initial claim stage for the chat (ClaimStage enum)
        force_ai_mode: Whether to force chat mode to AI to ensure proper processing (default: True)
    """
    # Set up colorful logging first
    setup_colorful_logging()

    # Only allow execution in staging environment
    if not setup_environment_validation():
        return

    # Initialize console for rich output
    console = Console()

    # Set up header arguments for the chat session
    header_args = setup_header_args(claim_id)

    # Load chat history from file if provided
    if history_file:
        chat_history = load_chat_history_from_file(history_file)
        laas_client.reset_claim(claim_id)
        reset_claim(chat_history.claim.partner_id, claim_id)
        post_chat_history_to_laas(chat_history, claim_id)

    # Setup applicant configuration
    setup_claim_config(header_args, claim_id, reset_config, stage, force_ai_mode)

    # Update the claim's current agent using local CRUD operations
    if header_args.partner_id:
        update_claim_current_agent(claim_id, initial_subagent_name, header_args.partner_id)

    # Prepare the initial skill input (no longer need subagent_name in payload)
    input_ = ProcessSkillInput(
        skill_id="laas_whatsapp_chat",
        payload={},
        header_args=header_args,
    )

    # Print welcome message
    console.print(create_welcome_panel(claim_id, initial_subagent_name, reset_config))

    while True:
        new_message = get_user_input(console)
        post_user_message_to_laas(claim_id=claim_id, message_text=new_message, console=console)

        # Use CrewManager to select the appropriate agent based on claim benefit type
        crew_manager = CrewManager(input_)
        agent = crew_manager.select_crew()

        agent.skill_predict(input_)
        display_agent_debug_panels(console, agent)


if __name__ == "__main__":
    claim_id = "68815eecccad8334e9757a70"
    initial_subagent_name = None
    history_file = None
    reset_config = None
    stage = None
    force_ai_mode = None
    run_claim(
        claim_id=claim_id,
        initial_subagent_name=None,
        history_file=None,
        reset_config=None,
        stage=None,
        force_ai_mode=None,
    )
