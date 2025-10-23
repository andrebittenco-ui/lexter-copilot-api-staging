from lexter_copilot.agents import utils
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.property_deed.summarize.v1.schemas import AgentInput, AgentOutput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.logic.check_files import get_content_from_user_input_process_skill
from lexter_copilot.schemas import File, UserInput
from lexter_copilot.schemas.skills import ProcessSkillInput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt_base, wait_multiple_execution


class Agent(BaseAgent):
    __name__ = "property_deed_summarize"
    __version__ = "v1"

    def __init__(self):
        super().__init__(agent_location="property_deed/summarize/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ):
        agent_input = AgentInput.model_validate(input_.payload)

        property_desc_cfg: dict = self.agent_prompts["PROPERTY_DEED_DESCRIPTION"]
        property_acts_cfg: dict = self.agent_prompts["PROPERTY_DEED_ACTS"]
        consolidation_cfg: dict = self.agent_prompts["JOIN_SUMMARIZE_PROPERTY_DEED"]

        property_deed_str = get_content_from_user_input_process_skill(agent_input.property_deed)

        chunks = utils.chunk_property_deed(property_deed_str)

        executions = list()

        replace_map = {"{{document_content}}": chunks["property_description"]}
        property_description_execution = prepare_and_execute_single_prompt_base(
            self.sfn_client,
            property_desc_cfg,
            replace_map,
            input_.header_args,
            base_agent=self,
            use_proxy=True,
        )

        executions.append(property_description_execution)

        for i, act_chunk in enumerate(chunks["acts"]):
            replace_map = {"{{document_content}}": act_chunk}
            property_act_execution = prepare_and_execute_single_prompt_base(
                self.sfn_client,
                property_acts_cfg,
                replace_map,
                input_.header_args,
                base_agent=self,
                use_proxy=True,
                suffix=f"_{i}",
            )
            executions.append(property_act_execution)

        results = wait_multiple_execution(self.sfn_client, executions)
        logger.info("Got results")

        partial_results = [value for value in results.values()]

        join_replace_map = {
            "{{partial_results}}": "\n\n".join(partial_results),
        }
        join_exec = prepare_and_execute_single_prompt_base(
            self.sfn_client,
            consolidation_cfg,
            join_replace_map,
            input_.header_args,
            base_agent=self,
            use_proxy=True,
        )
        join_result = wait_multiple_execution(self.sfn_client, [join_exec], max_time=500)

        result = join_result["join_summarize_property_deed"].replace("**", "").replace("##", "")

        agent_output = AgentOutput(result=result)
        logger.info("Prepared agent_output")

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )
        logger.info("Prepared output")

        return output


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    # property_deed = UserInput(source="CONTENT", text=smp.PROPERTY_DEED_STR)
    property_deed = UserInput(source="FILE", file=File(documentId="3af41e5868c2495887111d446645606b"))
    agent_input = AgentInput(property_deed=property_deed)

    header_args = smp.HEADER_ARGS
    header_args.session_id = "summary_evaluator_test"

    input_ = ProcessSkillInput(
        skill_id="property_deed_summary",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)
    output.model_dump()
