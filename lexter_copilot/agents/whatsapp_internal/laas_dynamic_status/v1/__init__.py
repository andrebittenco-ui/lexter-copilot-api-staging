import copy
import time
from datetime import datetime
from typing import Optional, Tuple

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.whatsapp_internal.laas_dynamic_status.v1.schemas import AgentInput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.laas_core.schemas import claims as claim_schemas
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer.schemas import DevMsg
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import FailedProcessSkillOutput, ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.services.claim_configs import crud as claim_config_crud
from lexter_copilot.services.claim_configs import logic as claim_config_logic
from lexter_copilot.services.claim_configs.schemas import GuidelineByStage, StageStatus
from lexter_copilot.services.partner_configs.crud import get_partner_config

table = get_assistant_table()


class Agent(BaseAgent):
    def __init__(self) -> None:
        agent_path = "whatsapp_internal/laas_dynamic_status/v1"
        super().__init__(agent_location=agent_path, load_prompts=False)

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        """Process chat data to classify abandonment."""
        self.execution_id = input_.execution_id
        self.header_args = input_.header_args
        agent_input = AgentInput.model_validate(input_.payload)
        self.partner_id = agent_input.partner_id
        self.claim_id = agent_input.claim_id

        try:
            common_params = {
                "partner_id": self.partner_id,
                "claim_id": self.claim_id,
                "execution_timestamp": input_.execution_timestamp,
                "header_args": input_.header_args,
            }
            claim_mem = ClaimMemoryPiece.model_validate(common_params)
            laas_messages_mem = LaasMessagesMemoryPiece.model_validate(common_params)
            claim_cfg_mem = ClaimCfgMemoryPiece(
                **common_params, claim_mem=claim_mem, laas_messages_mem=laas_messages_mem, partner_config=get_partner_config(self.partner_id)
            )
            header_args = input_.header_args
            stage_status = self.generate_and_update_dynamic_status(claim_mem, claim_cfg_mem, laas_messages_mem, header_args=header_args)
            output = self._prepare_success_output(stage_status)

        except Exception as e:
            error_msg = f"Failed to update dynamic status for partner_id={agent_input.partner_id}, claim_id={agent_input.claim_id}: {str(e)}"
            logger.error(error_msg)
            output = self._prepare_failure_output(str(e))

        logger.debug("Prepared output")
        return output

    def generate_and_update_dynamic_status(
        self,
        claim_mem: ClaimMemoryPiece,
        claim_cfg_mem: ClaimCfgMemoryPiece,
        laas_messages_mem: LaasMessagesMemoryPiece,
        guideline: Optional[GuidelineByStage] = None,
        header_args: HeaderArgs = HeaderArgs(),
    ) -> StageStatus:
        """Generate and update dynamic status for a claim"""
        # Get current claim stage, handling abandoned claims
        claim_stage = claim_mem.claim.stage
        if claim_mem.claim.stage == claim_schemas.ClaimStage.ABANDONED and claim_mem.claim.abandonment:
            claim_stage = claim_mem.claim.abandonment.previous_stage

        # Get guideline for current stage
        guideline = guideline or claim_config_logic.get_guideline(claim_mem.claim.benefit, claim_stage)
        if not guideline:
            raise ValueError(f"No guideline found for benefit/stage " f"{claim_mem.claim.benefit}/{claim_stage}")

        # Get current status, set to None for new conversations
        current_status = claim_cfg_mem.claim_config.dynamic_status_by_stage.get(claim_stage)
        if len(laas_messages_mem.laas_messages) <= 1:
            current_status = None

        # Generate new status
        status_str = self.generate_dynamic_status(laas_messages_mem, current_status, guideline, header_args)
        if not status_str:
            raise ValueError("Failed to generate dynamic status")

        # Update status in database
        stage_status = StageStatus(stage=claim_stage, content=status_str)
        claim_config_crud.update_claim_config_dynamic_status(table, claim_mem.claim.partner_id, claim_mem.claim.id, stage_status)

        logger.info(f"Updated dynamic status for {claim_mem.claim.id}")
        return stage_status

    def generate_dynamic_status(
        self,
        laas_messages_mem: LaasMessagesMemoryPiece,
        current_status: Optional[StageStatus],
        guideline: Optional[GuidelineByStage],
        header_args: HeaderArgs,
    ) -> Optional[str]:
        """Generate dynamic status using LLM."""
        agent_config = self.agent_config["dynamic_status"]
        messages_str = laas_messages_mem.get_info(last_n_messages=50)
        logger.debug(f"Loaded {len(laas_messages_mem.laas_messages)} messages with total length: {len(messages_str)}")

        llm_messages = copy.deepcopy(agent_config.complete_prompt)
        for llm_msg in llm_messages:
            llm_msg.content = llm_msg.content.replace("{{claim_messages}}", messages_str)
            llm_msg.content = llm_msg.content.replace("{{guideline_by_stage}}", guideline.guideline)
            llm_msg.content = llm_msg.content.replace("{{additional_guideline_by_stage}}", guideline.additional_guideline)
            current_status_str = current_status.content if current_status else "Sem status"
            llm_msg.content = llm_msg.content.replace("{{current_status_str}}", current_status_str)
            llm_msg.content = llm_msg.content.replace("{{current_date}}", str(datetime.now().date()))

        MAX_RETRIES = 3
        logger.debug(f"Starting dynamic status generation with {MAX_RETRIES} max retries")

        # attempt = 1
        for attempt in range(1, MAX_RETRIES + 1):
            logger.debug(f"Attempt {attempt}/{MAX_RETRIES} to generate dynamic status")

            try:
                # Add timeout logging
                logger.debug("Invoking LLM with 60s timeout")
                response = try_call_load_balancer_proxy(
                    llm_messages,
                    agent_config.chat_parameters,
                    self,
                    header_args=header_args,
                    action=f"{self.__full_name__} - Attempt {attempt}",
                )

                # Extract and validate the content
                status_str = response.chat_completion.choices[0].message.content.strip()

                # Validate content against stage
                is_valid, error_message = self._validate_dynamic_status_content(status_str)

                if not is_valid:
                    logger.error(f"Invalid dynamic status content: {error_message}")
                    if attempt == MAX_RETRIES:
                        return None

                    # Add error message to llm_messages for next attempt
                    error_msg = DevMsg(content=f"The previous response was invalid: {error_message}. Please fix it and try again.")
                    llm_messages.append(error_msg)
                    continue

                # Replace DDD_XXX with DOC-uuid format
                for doc_id, ddd_id in laas_messages_mem.doc_id_map.items():
                    status_str = status_str.replace(ddd_id, f"DOC-{doc_id}")
                    status_str = status_str.replace("DOC-DOC-", "DOC-")  # Sometimes the doc_id is duplicated

                return status_str

            except Exception as e:
                logger.error(f"Error in attempt {attempt}: {str(e)}")
                logger.error(f"Error type: {type(e).__name__}")
                if hasattr(e, "__traceback__"):
                    logger.error("Traceback:", exc_info=True)

                # If this was the last attempt, return None
                if attempt == MAX_RETRIES:
                    logger.warning("All retry attempts failed, returning None")
                    return None

                # Add error message to llm_messages for next attempt
                error_msg = DevMsg(content=f"An error occurred: {str(e)}. Please try again with a valid response.")
                llm_messages.append(error_msg)

                # Small delay before retry to prevent rapid failures
                time.sleep(1)

        return None

    def _validate_dynamic_status_content(self, content: str) -> Tuple[bool, Optional[str]]:
        """Validate content format for dynamic status by stage."""
        # Check if content exists and is non-empty
        if not content or not content.strip():
            return False, "O conteúdo não pode estar vazio"

        return True, None

    def _prepare_failure_output(self, error_message: str) -> ProcessSkillOutput:
        """Create failure output with error message."""
        return FailedProcessSkillOutput(execution_id=self.execution_id, error=error_message)

    def _prepare_success_output(self, stage_status: StageStatus) -> ProcessSkillOutput:
        """Create success output with status."""
        return SuccessProcessSkillOutput(
            execution_id=self.execution_id,
            payload=stage_status.model_dump(exclude_none=True),
        )


if __name__ == "__main__":
    import uuid

    partner_id = "68499de774ee334b8f741f98"
    claim_id = "686597d26c1d4d8f1dacbfbe"
    request_id = uuid.uuid4()
    input_ = ProcessSkillInput(
        skill_id="dynamic_status",
        payload=AgentInput(
            partner_id=partner_id,
            claim_id=claim_id,
        ).model_dump(exclude_none=True),
        execution_timestamp=int(datetime.now().timestamp() * 1000),
        header_args=HeaderArgs.model_validate({"request_id": str(request_id)}),
    )

    agent = Agent()
    self = agent

    result = agent.skill_predict(input_)
    print(result)
