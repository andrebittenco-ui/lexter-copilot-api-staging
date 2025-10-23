from typing import Dict, List

from lexter_copilot import schemas
from lexter_copilot.agents import base, utils
from lexter_copilot.agents.advisory.create_contracts import styles
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="advisory/create_contracts/v2")

        self.STYLES_MAP = {
            style.type: style
            for style in [styles.H1_STYLE, styles.P_STYLE, styles.ENDERECAMENTO_STYLE, styles.ACTION_TITLE_STYLE, styles.PROCESS_ADDRESSING]
        }

        self.FAIL_MSG = (
            "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
        )

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateContractsAction,
    ) -> schemas.OutputBody:
        list_sections_cfg = self.agent_prompts["LIST_SECTIONS"]
        strategy_cfg = self.agent_prompts["STRATEGY"]
        recitals_cfg = self.agent_prompts["RECITALS"]  # Qualificação das Partes

        party_1 = action.party_1
        party_2 = action.party_2
        contract_micro_type = action.contract_micro_type
        case_breakdown = action.case_breakdown

        replace_map = {
            "{{party_1}}": party_1,
            "{{party_2}}": party_2,
            "{{case_breakdown}}": case_breakdown,
            "{{contract_micro_type}}": contract_micro_type,
        }

        list_section_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            list_sections_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        list_section_result = wait_multiple_execution(self.sfn_client, [list_section_exec])
        list_section = [replace_numeral(string) for string in list_section_result["list_sections"].split("\n")]

        replace_map.update({"{{list_sections}}": "\n".join(list_section)})

        strategy_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            strategy_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        recitals_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            recitals_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        strategy_recitals_result = wait_multiple_execution(self.sfn_client, [strategy_exec, recitals_exec])

        replace_map.update({"{{strategy}}": strategy_recitals_result["strategy"]})

        results = {"recitals": strategy_recitals_result["recitals"]}
        replace_map.update({"{{contract}}": results["recitals"]})

        for section in list_section[1:]:
            replace_map.update({"{{section}}": section})

            agent_prompts = self.load_prompts()
            sections_cfg = agent_prompts["SECTIONS"]
            exec = prepare_and_execute_single_prompt(self.sfn_client, sections_cfg, input_, replace_map, base_agent=self)
            result = wait_multiple_execution(self.sfn_client, [exec])

            replace_map.update({"{{contract}}": replace_map["{{contract}}"] + result["sections"]})

            results.update({section: result["sections"]})

        lines = get_lines_from_resps(results)

        # assinatura

        action = schemas.ReplaceEntireDocumentActionFormatted(lines=lines, stylesMap=self.STYLES_MAP)
        resp_msg = schemas.Message(text="Sua ação foi concluída.", actions=[action])
        output = schemas.OutputBody(success=True, messages=[resp_msg])

        return output


def get_lines_from_resps(results: Dict) -> List[schemas.LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    signatures = """\n\nE por estarem assim justas e contratadas, as PARTES assinam o presente CONTRATO em 02 (duas) vias de igual teor ou, se for o caso, assinado eletronicamente, em perfeito atendimento à legislação pertinente, na presença das testemunhas abaixo.
\nLocal, Data.
\n__________________________
CONTRATANTE
\n__________________________
CONTRATADA
\n\nTestemunhas:
\n1. __________________________
Nome:
CPF:
\n2. __________________________
Nome:
CPF:"""

    lines = []
    for name in results.keys():
        if "recitals" in name:
            lines.extend(utils.format_markdown_with_header(results[name]))
        else:
            lines.extend(utils.format_pure_text_with_section(results[name], clean_numbers_section=False))
    lines.extend(utils.format_markdown(signatures, clean_text=False))

    return lines


def replace_numeral(string):
    "Formato esperado 'Numero. texto'"

    dot_pos = string.find(".")
    digit = int(string[:dot_pos])
    new_digit = digit - 1

    if new_digit == 0:
        string = string[dot_pos + 1 :].strip()
    else:
        string = str(new_digit) + string[dot_pos:]
    return string


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    party_1 = "Empresa X"
    party_2 = "Empresa Y, Empresa H, João Da Silva"
    case_breakdown = """A Empresa X contratou a Empresa Y, Empresa H e João Da Silva para prestar serviços de informática pelo valor mensal de três mil reais, por 12 meses."""
    contract_micro_type = "Contrato de prestação de serviço"

    action = schemas.CreateContractsAction(
        case_breakdown=case_breakdown,
        party_1=party_1,
        party_2=party_2,
        contract_micro_type=contract_micro_type,
    )

    last_msg = schemas.Message(actions=[action], text="")
    input_ = schemas.PostChatMessageBody(messages=[last_msg], content="", header_args=smp.HEADER_ARGS)

    output = agent.predict(input_, action)

    for i in output.messages[0].actions[0].lines:
        print(i)
