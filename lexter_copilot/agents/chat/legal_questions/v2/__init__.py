from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.chat.legal_questions.schemas import AgentInput, AgentOutput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.online_search import OnlineSearch


class Agent(BaseAgent):
    def __init__(self) -> None:
        super().__init__(agent_location="chat/legal_questions/v2")
        self.online_search = OnlineSearch()

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        agent_input = AgentInput.model_validate(input_.payload)

        replace_map = {
            "question": agent_input.question,
            "area": agent_input.area,
        }

        online_answer = self.online_search.process_search(replace_map, base_agent=self, header_args=input_.header_args, verbose=False)
        logger.info("Processed online_search")

        agent_output = AgentOutput(answer=online_answer.output_text)
        logger.info("Prepared agent_output")

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )
        logger.info("Prepared output")

        return output


if __name__ == "__main__":
    from pprint import pprint

    from tests import samples as smp

    agent = Agent()
    self = agent

    header_args = smp.HEADER_ARGS
    agent_input = AgentInput.model_validate(smp.LEGAL_QUESTION_INPUT_DICT)
    input_ = ProcessSkillInput(
        skill_id="legal_questions",
        payload=smp.LEGAL_QUESTION_INPUT_DICT,
        header_args=header_args,
    )

    output = agent.skill_predict(input_)
    pprint(output.model_dump())
