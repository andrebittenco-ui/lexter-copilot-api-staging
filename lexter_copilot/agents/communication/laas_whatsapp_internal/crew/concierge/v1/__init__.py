from copy import deepcopy

from lexter_copilot.agents.communication.laas_whatsapp_internal.base import ConversationStepStatus, LaasWhatsappInternalBaseAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.concierge.v1 import agents
from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.concierge.v1.tools import NO_ARGS_TOOL_NAMES, TOOLS_MAP
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.support_docs import get_all, load_support_docs

agent_location = "communication/laas_whatsapp_internal/crew/concierge/v1"
support_docs_fpath = AGENTS_BASE_DIR / agent_location / "support_docs.yml"
support_docs = load_support_docs(support_docs_fpath)
shared_support_docs = get_all()
support_docs.update(shared_support_docs)


class Agent(LaasWhatsappInternalBaseAgent):
    """Concierge specific agent implementation."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(agent_location=agent_location, load_prompts=False, skip_agent_config_load=True, is_laas=True, *args, **kwargs)

    def initialize_crew_params(self) -> None:
        """Initialize Concierge crew-specific parameters."""
        self.AGENT_MAP = deepcopy(agents.AGENT_MAP)
        self.VALID_AGENTS_BY_STAGE = agents.VALID_AGENTS_BY_STAGE
        self.DEFAULT_INITIAL_AGENT = agents.DEFAULT_INITIAL_AGENT
        self.support_docs = support_docs
        self.NO_ARGS_TOOL_NAMES = NO_ARGS_TOOL_NAMES
        self.TOOLS_MAP = TOOLS_MAP
        self.iteractive_messages = []
        self.appended_messages = []

    def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:  # noqa: C901
        """
        Main method to process input and generate appropriate responses.

        Handles the conversation flow by invoking the LLM, executing tool calls,
        and preparing the final output.
        """
        self.initialize_crew_params()
        self.initialize_conversation_context(input_)
        self._update_claim_execution_status(ClaimExecutionStatus.PROCESSING)

        self.try_update_tasks()

        early_return = self.determine_initial_agent_and_check_validity()
        if early_return:
            self._finalize_execution_and_cleanup()
            return early_return

        # Update claim config memory
        self.claim_cfg_mem.update_benefit_classification()
        self.claim_cfg_mem.update_audio_preference()
        self.claim_cfg_mem.update_conversation_analysis()
        self.claim_cfg_mem.update_legal_context_classification()
        self.claim_cfg_mem.update_applicant_persona_classification()
        self.claim_cfg_mem.update_dynamic_status()

        # iteractive_messages is the history we will use to invoke the LLM during this execution
        self.iteractive_messages = deepcopy(self.laas_messages_mem.get_formatted_chat_history())

        image_eval_output = self._handle_image_evaluation()
        if image_eval_output:
            self._finalize_execution_and_cleanup()
            return image_eval_output

        # Main conversation loop
        max_iterations = 4
        iteration_count = 0
        last_status = None

        while iteration_count < max_iterations:
            iteration_count += 1
            logger.info(f"Starting conversation iteration {iteration_count}/{max_iterations}")

            status, output = self._conversation_step()
            last_status = status

            if status == ConversationStepStatus.CONTINUE:
                continue
            if status == ConversationStepStatus.BREAK:
                break
            if status == ConversationStepStatus.RETURN:
                if not isinstance(output, ProcessSkillOutput):
                    raise ValueError(f"Expected ProcessSkillOutput, got {type(output)}")
                self._finalize_execution_and_cleanup()
                return output

        # If we reach here, we've hit the max iterations limit
        if iteration_count >= max_iterations and last_status != ConversationStepStatus.BREAK:
            logger.warning(f"Reached maximum iterations limit ({max_iterations}) in conversation loop")
            self.publish_alert(
                "⚠️ Limite de iterações atingido", f"Loop de conversa atingiu o limite máximo de {max_iterations} iterações", color_name="yellow"
            )

        output = self.send_messages_and_prepare_output()
        self._finalize_execution_and_cleanup()
        return output


if __name__ == "__main__":
    from uuid import uuid4

    from lexter_copilot.experiments.utils import try_get_process_skill_input_output
    from lexter_copilot.external_services import urls
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.services.partner_configs.crud import get_partner_config

    print("How would you like to process?")
    print("1. Using request_id")
    print("2. Using claim_id")

    # choice = input("Enter your choice (1 or 2): ")
    choice = "2"

    if choice == "1":
        request_id = "a834b673-27f8-4247-80a5-b509423135d2"
        input_, _ = try_get_process_skill_input_output(request_id)
        print(input_.header_args.claim_id)
    elif choice == "2":
        claim_id = "68815eecccad8334e9757a70"  # Hardcoded claim ID for testing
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
