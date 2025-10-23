from typing import Dict, List

from lexter_copilot.agents import base, utils
from lexter_copilot.agents.litigation.create_case_strategy import styles
from lexter_copilot.agents.litigation.create_case_strategy.schemas import AgentInput, AgentOutput
from lexter_copilot.schemas import LineMarkdown
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/create_case_strategy/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        cfgs = self.agent_prompts

        payload = AgentInput.model_validate(input_.payload)

        area = payload.area
        client = payload.client
        evidences_list = payload.evidences_list
        case_breakdown = payload.case_breakdown

        if evidences_list is None:
            evidences_list = "Não"

        replace_map = {"{{client}}": client, "{{case_breakdown}}": case_breakdown, "{{area}}": area, "{{evidences_list}}": evidences_list}

        results = {}

        for _, cfg in cfgs.items():
            exec = prepare_and_execute_single_prompt(
                self.sfn_client,
                cfg,
                input_,
                replace_map,
                base_agent=self,
            )
            result = wait_multiple_execution(self.sfn_client, [exec])

            k_result, v_result = tuple(result.items())[0]

            replace_map.update(
                {
                    "{{" + k_result + "}}": v_result,
                }
            )

            results.update(result)

        lines = get_lines_from_resps(results)

        agent_output = AgentOutput.model_validate({"strategy": lines, "stylesMap": styles.STYLES_MAP})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


def get_lines_from_resps(results: Dict) -> List[LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines = utils.format_markdown_with_header(results["strategy"])

    return lines


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "Lucia"
    case_breakdown = """Lucia é pensionista do estado do rio de Janeiro e recebe seu beneficio em virtude de ser filha maior solteira. Seu Pai era escrivão da policia civil. O Estado do Rio realizou uma parceria com o INSS e cruzou dados que apresentam a Lucia como também beneficiária do INSS na qualidade de companheira. Ocorre que as pensões recebidas são de regimes diferentes, uma especial e outra geral. Outro ponto são as datas. O primeiro beneficio foi concedido em 15.07.1995 e o segundo em 11.10.2000."""
    area = "Direito Previdênciário"
    evidences_list = "Comprovantes"

    agent_input = AgentInput(case_breakdown=case_breakdown, client=client, area=area, evidences_list=evidences_list)

    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="create_case_strategy",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)

    for i in output.payload["strategy"]:
        print(i)
