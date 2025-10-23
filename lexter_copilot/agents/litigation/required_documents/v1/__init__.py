from lexter_copilot.agents import base
from lexter_copilot.agents.litigation.required_documents.schemas import AgentInput, AgentOutput
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/required_documents/v1")

        self.FAIL_MSG = (
            "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
        )

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        suggester_cfg = self.agent_prompts["SUGGESTER"]

        payload = AgentInput.model_validate(input_.payload)
        case_breakdown = payload.case_breakdown

        replace_map = {
            "{{case_breakdown}}": case_breakdown,
        }

        suggester_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            suggester_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        result = wait_multiple_execution(self.sfn_client, [suggester_exec])

        agent_output = AgentOutput.model_validate({"list_documents": result["suggester"]})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    payload = {
        "case_breakdown": "Dar entrada no BPC LOAS",
    }

    agent_input = AgentInput.model_validate(payload)
    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="required_documents",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)
    output.model_dump()
