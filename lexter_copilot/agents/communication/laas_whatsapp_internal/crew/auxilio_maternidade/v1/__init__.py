from copy import deepcopy

from lexter_copilot.agents.communication.laas_whatsapp_internal.base import LaasWhatsappInternalBaseAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.auxilio_maternidade.v1 import agents
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.auxilio_maternidade.v1.tools import NO_ARGS_TOOL_NAMES, TOOLS_MAP
from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.services.support_docs import get_all, load_support_docs

agent_location = "communication/laas_whatsapp_internal/crew/auxilio_maternidade/v1"
support_docs_fpath = AGENTS_BASE_DIR / agent_location / "support_docs.yml"
support_docs = load_support_docs(support_docs_fpath)
shared_support_docs = get_all()
support_docs.update(shared_support_docs)


class Agent(LaasWhatsappInternalBaseAgent):
    """Auxilio Maternidade specific agent implementation."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(agent_location=agent_location, load_prompts=False, skip_agent_config_load=True, is_laas=True, *args, **kwargs)

    def initialize_crew_params(self) -> None:
        """Initialize Auxilio Maternidade crew-specific parameters."""
        self.AGENT_MAP = deepcopy(agents.AGENT_MAP)
        self.VALID_AGENTS_BY_STAGE = agents.VALID_AGENTS_BY_STAGE
        self.DEFAULT_INITIAL_AGENT = agents.DEFAULT_INITIAL_AGENT
        self.support_docs = support_docs
        self.NO_ARGS_TOOL_NAMES = NO_ARGS_TOOL_NAMES
        self.TOOLS_MAP = TOOLS_MAP
        self.iteractive_messages = []
        self.appended_messages = []


if __name__ == "__main__":
    from uuid import uuid4

    from lexter_copilot.core.app_logger import logger
    from lexter_copilot.experiments.utils import try_get_process_skill_input_output
    from lexter_copilot.external_services import urls
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.services.partner_configs.crud import get_partner_config

    print("How would you like to process?")
    print("1. Using request_id")
    print("2. Using claim_id")

    choice = input("Enter your choice (1 or 2): ")
    choice = "1"

    if choice == "1":
        request_id = "ec05450b-cfe9-481b-ae52-19165f3caa13"
        input_, _ = try_get_process_skill_input_output(request_id)
    elif choice == "2":
        claim_id = "685d7bc164c1f299637e06f1"  # Hardcoded claim ID for testing
        claim = laas_client.get_claim(claim_id)
        partner_id = claim.partner_id
        partner_config = get_partner_config(partner_id)

        session_id = uuid4().hex
        request_id = uuid4().hex
        logger.info(f"Check traces at {urls.langfuse_trace(request_id)}")
        input_ = ProcessSkillInput.model_validate(
            {
                "skill_id": "laas_whatsapp_chat",
                "payload": {},
                "header_args": {
                    "partner_id": partner_id,
                    "claim_id": claim_id,
                    "company_name": partner_config.name,
                    "lexter_origin": "local",
                    "session_id": session_id,
                    "request_id": request_id,
                    "product": "LAAS",
                    "source": "local",
                },
            }
        )
    else:
        raise ValueError("Invalid choice. Please select 1 or 2.")

    agent = Agent()
    self = agent

    output = agent.skill_predict(input_)
    print("#" * 50)
    print(output.model_dump_json(indent=2))
