from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.communication.case_summary_lawyer.schemas import AgentInput, AgentOutput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(agent_location="communication/case_summary_lawyer/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        agent_input = AgentInput.model_validate(input_.payload)
        SUMMARY_CFG = self.agent_prompts["CASE_SUMMARY_AGENT"]
        SUMMARY_EXPERT_CFG = self.agent_prompts["CASE_SUMMARY_EXPERT_AGENT"]

        replace_map = {
            "{{summary_text}}": agent_input.text,
        }

        # TODO: Check if it's the first Summary and pick prompt accordingly
        # Calling the conversational agent
        exec_arn = prepare_and_execute_single_prompt(
            self.sfn_client,
            SUMMARY_CFG,
            input_,
            replace_map=replace_map,
            use_proxy=True,
            base_agent=self,
        )
        logger.info(f"Started executions: {exec_arn}")

        summary_results = wait_multiple_execution(self.sfn_client, [exec_arn])
        logger.info("Got Summary Lawyer results")
        logger.info(summary_results)

        case_summary = summary_results["case_summary_agent"]

        replace_map = {
            "{{case_summary}}": case_summary,
        }

        exec_arn = prepare_and_execute_single_prompt(
            self.sfn_client,
            SUMMARY_EXPERT_CFG,
            input_,
            replace_map=replace_map,
            use_proxy=True,
            base_agent=self,
        )
        logger.info(f"Started executions: {exec_arn}")

        summary_results = wait_multiple_execution(self.sfn_client, [exec_arn])
        logger.info("Got Expert Summary Lawyer results")
        logger.info(summary_results)

        case_summary_expert_agent = summary_results["case_summary_expert_agent"]

        output_message = case_summary + "\n\n" + case_summary_expert_agent

        agent_output = AgentOutput(
            summary=output_message,
        )
        logger.info("Prepared agent_output")

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )
        logger.info("Prepared output")

        return output
