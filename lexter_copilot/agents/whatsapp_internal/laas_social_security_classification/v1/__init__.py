import json
import time
from copy import deepcopy
from typing import List

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.communication.laas_whatsapp_internal.utils import prepare_messages_strs
from lexter_copilot.agents.schemas import AgentConfig
from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import crud as ss_crud
from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import schemas as ss_schemas
from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1.schemas import AgentInput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput

assistant_table = get_assistant_table()


class Agent(BaseAgent):
    def __init__(self) -> None:
        agent_path = "whatsapp_internal/laas_social_security_classification/v1"
        super().__init__(agent_location=agent_path, load_prompts=False)

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        """Process claim data to classify social security."""

        agent_config = deepcopy(self.agent_config["laas_social_security_classification"])
        agent_input = AgentInput.model_validate(input_.payload)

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

        # Update the claim lead stage with the social security classification
        try:
            # Process the prompt and get classification results
            fields = self._predict_social_security_classification_fields(input_, llm_messages, agent_config)

            ss_class = ss_schemas.SocialSecurityClassificationDB(
                partner_id=agent_input.partner_id,
                claim_id=agent_input.claim_id,
                **fields.model_dump(exclude_none=True),
            )
            ss_crud.insert_social_security_classification(assistant_table, social_security_classification=ss_class)
            logger.info(
                f"Classified: partner_id={agent_input.partner_id}, claim_id={agent_input.claim_id}, type={fields.legal_matter_type}, category={fields.legal_matter_category}"
            )

        except Exception as e:
            logger.error(f"Update failed: partner_id={agent_input.partner_id}, claim_id={agent_input.claim_id}: {str(e)}")
            raise

        output = SuccessProcessSkillOutput(execution_id=input_.execution_id, payload=fields.model_dump())
        logger.info("Output ready")

        return output

    def _predict_social_security_classification_fields(
        self,
        input_: ProcessSkillInput,
        llm_messages: List[llm_schemas.Message],
        agent_config: AgentConfig,
    ) -> ss_schemas.SocialSecurityClassificationFields:
        # use LLM classification with retry mechanism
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
                    # social_security_type = claim_schemas.UpdateChatOptions.model_validate(parsed_content)
                    # logger.info(f"Type: {social_security_type.type}, category: {social_security_type.type_category} - LLM classification")
                    social_security_class = ss_schemas.SocialSecurityClassificationFields.model_validate(parsed_content)
                    logger.info(
                        f"Type: {social_security_class.legal_matter_type}, category: {social_security_class.legal_matter_category} - LLM classification"
                    )
                    return social_security_class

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
                    # return claim_schemas.UpdateChatOptions(
                    #     type="OUTROS", type_category="Failed to classify social security type after multiple attempts"
                    # )
                    return ss_schemas.SocialSecurityClassificationFields(
                        legal_matter_type="OUTROS",
                        legal_matter_category="Failed to classify social security type after multiple attempts",
                        justification="Failed to classify social security type after multiple attempts",
                    )

                # Small delay before retry to prevent rapid failures
                time.sleep(1)


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data
    from lexter_copilot.services.partner_configs.crud import CARREIRA_PARTNER_CONFIG

    request_id = "018561a3-fe8c-4694-ab2a-3a021145210f"
    input_, _ = try_get_execution_data(request_id)

    partner_id = CARREIRA_PARTNER_CONFIG.partner_id
    # claim_id = "683702297ba30efd6c450039"
    claim_id = "683e1ad19ad72237f469d093"

    # feature_flags = None

    input_ = ProcessSkillInput(
        skill_id="laas_social_security_classification",
        execution_id="123",
        payload={"partner_id": partner_id, "claim_id": claim_id},
        header_args={},
    )

    agent = Agent()
    self = agent

    output = agent.skill_predict(input_)
    print(output.model_dump_json(indent=4))
