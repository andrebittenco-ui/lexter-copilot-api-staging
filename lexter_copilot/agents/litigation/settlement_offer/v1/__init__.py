from typing import Dict, List

from lexter_copilot.agents import base, utils
from lexter_copilot.agents.litigation.settlement_offer import styles
from lexter_copilot.agents.litigation.settlement_offer.schemas import AgentInput, AgentOutput
from lexter_copilot.logic.check_files import get_content_from_user_input_process_skill
from lexter_copilot.schemas import LineMarkdown
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/settlement_offer/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        intro_cfg = self.agent_prompts["INTRO"]
        requests_cfg = self.agent_prompts["REQUESTS"]

        payload = AgentInput.model_validate(input_.payload)

        area = payload.area
        client = payload.client
        reference_piece = get_content_from_user_input_process_skill(payload.reference_piece)
        case_breakdown = payload.case_breakdown

        if case_breakdown is None:
            case_breakdown = "Não"

        replace_map = {"{{client}}": client, "{{case_breakdown}}": case_breakdown, "{{area}}": area, "{{reference_piece}}": reference_piece}

        intro_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            intro_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        intro_results = wait_multiple_execution(self.sfn_client, [intro_exec])

        replace_map.update(
            {
                "{{intro}}": intro_results["intro"],
            }
        )

        requests_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            requests_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        requests_results = wait_multiple_execution(self.sfn_client, [requests_exec])

        results = {"intro": intro_results["intro"], "requests": requests_results["requests"]}
        lines = get_lines_from_resps(results)

        agent_output = AgentOutput.model_validate({"settlement_offer": lines, "stylesMap": styles.STYLES_MAP})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


def get_lines_from_resps(results: Dict) -> List[LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines_intro = utils.format_markdown(results["intro"])
    lines_requests = utils.format_markdown(results["requests"])

    return lines_intro + lines_requests


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    request_id = "f47c1d59-fba1-473a-a426-4f76c729d5cf"
    input_, _ = try_get_execution_data(request_id)

    agent = Agent()
    self = agent

    output = agent.skill_predict(input_)

    for i in output.payload["settlement_offer"]:
        print(i)
