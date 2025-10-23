from typing import Dict, List

from lexter_copilot.agents import base, utils
from lexter_copilot.agents.advisory.fee_agreement import styles
from lexter_copilot.agents.advisory.fee_agreement.schemas import AgentInput, AgentOutput
from lexter_copilot.schemas import LineMarkdown
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="advisory/fee_agreement/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        cfgs = self.agent_prompts

        payload = AgentInput.model_validate(input_.payload)

        client = payload.client
        case_breakdown = payload.case_breakdown

        replace_map = {"{{client}}": client, "{{case_breakdown}}": case_breakdown}

        results = {}
        contract = ""

        for _, cfg in cfgs.items():
            exec = prepare_and_execute_single_prompt(
                self.sfn_client,
                cfg,
                input_,
                replace_map,
                base_agent=self,
            )
            result = wait_multiple_execution(self.sfn_client, [exec])

            contract = contract + list(result.values())[0] + "\n"
            replace_map.update({"{{contract}}": contract})
            results.update(result)

        lines = get_lines_from_resps(results)

        agent_output = AgentOutput.model_validate({"fee_agreement": lines, "stylesMap": styles.STYLES_MAP})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


def get_lines_from_resps(results: Dict) -> List[LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """
    lines = []

    for name, values in results.items():
        if name == "recitals":
            lines.extend(utils.format_markdown_with_header(values))
        else:
            lines.extend(utils.format_pure_text_with_section(values))

    return lines


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "Ana Souza"
    case_breakdown = """Trata-se de contratação de serviços advocatícios para atuar em processo de divórcio judicial entre a cliente e seu marido. "Para realização dos serviços nossos honorários são cobrados mensalmente, com base no tempo efetivamente despendido por nossos profissionais nos trabalhos demandados, conforme a tabela de honorários em vigor ao tempo da realização de cada trabalho, com limite mensal (cap) de R$ 10 mil reais:Profissional | Valor/horaSócio                     | R$ 750,00Advogado Sênior | R$ 575,00Advogado Pleno |R$ 450,00Advogado Júnior | R$ 350,00Estagiário             | R$ 200,00"""

    agent_input = AgentInput(case_breakdown=case_breakdown, client=client)

    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="fee_agreement",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)

    for i in output.payload["fee_agreement"]:
        print(i)
