import json
import time
from copy import deepcopy
from typing import List

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.utils import prepare_messages_strs
from lexter_copilot.agents.schemas import AgentConfig
from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import crud as ab_crud
from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import schemas as ab_schemas
from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.schemas import AgentInput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas import conversations as conversation_schemas
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput

assistant_table = get_assistant_table()


class Agent(BaseAgent):
    def __init__(self) -> None:
        agent_path = "whatsapp_internal/laas_abandonment_classification/v1"
        super().__init__(
            agent_location=agent_path,
            load_prompts=False,
        )

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        """Process claims data to classify abandonment."""

        # self.execution_id = input_.execution_id
        # self.header_args = input_.header_args

        agent_config = deepcopy(self.agent_config["laas_abandonment_classification"])
        agent_input = AgentInput.model_validate(input_.payload)

        self.partner_id = agent_input.partner_id
        self.claim_id = agent_input.claim_id

        # Get and prepare claim messages
        messages = laas_client.get_all_messages(
            agent_input.claim_id,
        )
        messages_strs, _ = prepare_messages_strs(messages)
        messages_str = "\n".join(messages_strs)
        logger.info(f"Messages: {len(messages)}, length: {len(messages_str)}")

        llm_messages = deepcopy(agent_config.complete_prompt)
        for llm_message in llm_messages:
            llm_message.content = llm_message.content.replace("{{chat_messages}}", messages_str)

        # Update the claim lead stage with the abandonment reason
        try:
            # Process the prompt and get classification results
            abandonment_reason = self._classify_abandonment_reason(
                input_,
                llm_messages,
                messages,
                agent_config,
            )

            ab_class = ab_schemas.AbandonClassificationDB(
                partner_id=agent_input.partner_id,
                claim_id=agent_input.claim_id,
                reason=abandonment_reason.reason,
                reason_details=abandonment_reason.reason_details,
                previous_lead_stage=agent_input.previous_lead_stage,
                abandonment_timestamp=agent_input.abandonment_timestamp,
                last_applicant_event_timestamp=agent_input.last_applicant_event_timestamp,
            )
            ab_crud.insert_abandon_classification(assistant_table, abandon_classification=ab_class)
            logger.info(f"Classified: claim_id={agent_input.claim_id}, partner_id={agent_input.partner_id}, reason={abandonment_reason.reason}")

        except Exception as e:
            logger.error(f"Update failed: claim_id={agent_input.claim_id}, partner_id={agent_input.partner_id}: {str(e)}")
            raise

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=abandonment_reason.model_dump(),
        )
        logger.info("Output ready")

        return output

    def _classify_abandonment_reason(
        self,
        input_: ProcessSkillInput,
        llm_messages: List[llm_schemas.Message],
        messages: List[conversation_schemas.Message],
        agent_config: AgentConfig,
    ) -> ab_schemas.LlmAbandonmentClassification:
        # Handle simple classification cases without needing LLM
        # Case 1: User only sent one message
        user_messages_count = sum(1 for msg in messages if msg.role == "user")
        if user_messages_count == 1:
            reason = "ABANDONED_AFTER_1_APPLICANT_MESSAGE"
            logger.info(f"Reason: {reason} - Only one user message")
            return ab_schemas.LlmAbandonmentClassification(
                reason=reason,
                reason_details="Cliente enviou apenas uma mensagem",
            )

        # Case 2: User explicitly opted out
        check_opt_out = _check_opt_out(messages)
        if check_opt_out:
            reason = "CLIENT_OPT_OUT"
            logger.info(f"Reason: {reason} - User opted out")
            return ab_schemas.LlmAbandonmentClassification(
                reason=reason,
                reason_details="Cliente optou por não receber mais mensagens",
            )

        # Case 3: Error occurred and lawyer did not took over
        check_error_transfer = _check_error_transfer(messages)
        if check_error_transfer:
            reason = "ASSISTENT_INFORMED_ERROR"
            logger.info(f"Reason: {reason} - Error without lawyer takeover")
            return ab_schemas.LlmAbandonmentClassification(
                reason=reason,
                reason_details="Assistente informou que ocorreu um erro que impede seguir com a conversa",
            )

        # For complex cases, use LLM classification with retry mechanism
        MAX_RETRIES = 3
        logger.info(f"Using LLM classification (max {MAX_RETRIES} attempts)")

        for attempt in range(1, MAX_RETRIES + 1):
            logger.info(f"Attempt {attempt}/{MAX_RETRIES}")
            try:
                response = try_call_load_balancer_proxy(
                    llm_messages,
                    agent_config.chat_parameters,
                    self,
                    header_args=input_.header_args,
                    action=f"{self.__full_name__} - Attempt {attempt}",
                )

                response_content = response.chat_completion.choices[0].message.content
                logger.debug(f"LLM response preview: {response_content[:50]}...")

                try:
                    content = response_content.replace("```json", "").replace("```", "").strip()
                    parsed_content = json.loads(content)

                    # Use the schema for validation and parsing
                    abandonment_reason = ab_schemas.LlmAbandonmentClassification.model_validate(parsed_content)
                    logger.info(f"Reason: {abandonment_reason.reason} - LLM classification")
                    return abandonment_reason

                except json.JSONDecodeError as je:
                    logger.error(f"JSON error: {str(je)[:100]}")
                    raise
                except ValueError as ve:
                    logger.error(f"Schema error: {str(ve)[:100]}")
                    raise

            except Exception as e:
                logger.error(f"Attempt {attempt} failed: {str(e)[:100]}")

                # If this was the last attempt, use the fallback
                if attempt == MAX_RETRIES:
                    logger.warning("All attempts failed, using fallback")
                    return ab_schemas.LlmAbandonmentClassification(
                        reason="OTHER",
                        reason_details="Failed to classify abandonment reason after multiple attempts",
                    )

                # Small delay before retry to prevent rapid failures
                time.sleep(1)


# Check if there was an error message followed by a lawyer taking over the conversation
def _check_error_transfer(messages: List[conversation_schemas.Message]) -> bool:
    error_text = "erro que me impede de seguir esta conversa"
    for i, msg in enumerate(messages):
        if msg.role == "assistant" and error_text in msg.content:
            # Check if any subsequent message is from a lawyer
            has_lawyer = any(m.role == "lawyer" for m in messages[i:])
            if has_lawyer:
                return False
            else:
                return True
    return False


# Check if the client explicitly opted out after being given the option
def _check_opt_out(messages: List[conversation_schemas.Message]) -> bool:
    for i, msg in enumerate(messages[:-1]):
        # Look for pattern: assistant offers opt-out -> user responds with "sair"
        if (
            msg.role == "assistant"
            and "se preferir, responda sair" in msg.content
            and messages[i + 1].role == "user"
            and "sair" in messages[i + 1].content
        ):
            return True
    return False


if __name__ == "__main__":
    from lexter_copilot.services.partner_configs.crud import CARREIRA_PARTNER_CONFIG

    partner_id = CARREIRA_PARTNER_CONFIG.partner_id
    # claim_id = "683702297ba30efd6c450039"
    claim_id = "683e1ad19ad72237f469d093"

    # feature_flags = None

    input_ = ProcessSkillInput(
        skill_id="laas_abandonment_classification",
        execution_id="123",
        payload={"partner_id": partner_id, "claim_id": claim_id, "last_applicant_event_timestamp": "2025-06-10T10:00:00Z"},
        header_args={},
    )

    agent = Agent()
    self = agent

    output = agent.skill_predict(input_)
    print(output.model_dump_json(indent=4))
