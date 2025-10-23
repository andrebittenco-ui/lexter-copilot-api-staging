from typing import Dict, List

from lexter_copilot.agents import base, utils
from lexter_copilot.agents.advisory.legal_advice import styles
from lexter_copilot.agents.advisory.legal_advice.schemas import AgentInput, AgentOutput
from lexter_copilot.schemas import LineMarkdown
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="advisory/legal_advice/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        intro_cfg = self.agent_prompts["INTRO"]
        advice_cfg = self.agent_prompts["ADVICE"]

        client = input_.payload["client"]
        case_breakdown = input_.payload["case_breakdown"]

        replace_map = {"{{client}}": client, "{{case_breakdown}}": case_breakdown}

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

        advice_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            advice_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        advice_results = wait_multiple_execution(self.sfn_client, [advice_exec])

        results = {"intro": intro_results["intro"], "advice": advice_results["advice"]}
        lines = get_lines_from_resps(results)

        agent_output = AgentOutput.model_validate({"legal_advice": lines, "stylesMap": styles.STYLES_MAP})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


def get_lines_from_resps(results: Dict) -> List[LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines_intro = utils.format_markdown_with_header(results["intro"])
    lines_advice = utils.format_markdown(results["advice"])

    return lines_intro + lines_advice


if __name__ == "__main__":
    import json
    from pathlib import Path

    from tests import samples as smp

    fpath = Path("/workspaces/lexter-copilot-api/chat_worker_event.json")
    event = json.loads(fpath.read_text())["Payload"]
    input_ = ProcessSkillInput.model_validate(event["Body"])

    agent = Agent()
    self = agent

    client = "ABC Empreendimentos Imobiliários LTDA"
    case_breakdown = """A legalidade da implementação de jornada de trabalho 12x36 em uma empresa de vigilância."""

    agent_input = AgentInput(
        case_breakdown=case_breakdown,
        client=client,
    )

    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="legal_advice",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)

    for i in output.payload["legal_advice"]:
        print(i)
