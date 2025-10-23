from typing import Dict, List

from lexter_copilot import schemas
from lexter_copilot.agents import base, utils
from lexter_copilot.agents.advisory.notice import styles
from lexter_copilot.logic.check_files import get_content_from_user_input
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="advisory/notice/v1")

        self.STYLES_MAP = styles.STYLES_MAP_6

        self.FAIL_MSG = (
            "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
        )

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateNoticeAction,
    ) -> schemas.OutputBody:
        addressing_cfg = self.agent_prompts["ADDRESSING"]
        notice_cfg = self.agent_prompts["NOTICE"]

        client = action.client
        case_breakdown = action.case_breakdown

        if action.reference_piece is None:
            reference_piece = "Não."
        else:
            reference_piece = get_content_from_user_input(self.s3_client, action.reference_piece, input_)

        replace_map = {
            "{{client}}": client,
            "{{case_breakdown}}": case_breakdown,
            "{{reference_piece}}": reference_piece,
        }

        addressing_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            addressing_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        notice_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            notice_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results = wait_multiple_execution(self.sfn_client, [addressing_exec, notice_exec])

        lines = get_lines_from_resps(results)

        action = schemas.ReplaceEntireDocumentActionFormatted(lines=lines, stylesMap=self.STYLES_MAP)
        resp_msg = schemas.Message(text="Sua ação foi concluída.", actions=[action])
        output = schemas.OutputBody(success=True, messages=[resp_msg])

        return output


def get_lines_from_resps(results: Dict) -> List[schemas.LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    signature = "\n\n[Nome]\nOAB/XX nº XXXXX"

    break_page_line = schemas.LineMarkdown(type=styles.PAGE_BREAK, text="")
    lines_addressing = utils.format_markdown_with_header(results["addressing"])
    lines_notice = utils.format_markdown(results["notice"])
    lines_signature = utils.format_markdown(signature, clean_text=False)

    return lines_addressing + [break_page_line] + lines_notice + lines_signature


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "Rodrico Campos"
    reference_piece = None

    case_breakdown = """Meu nome é Rodrigo e sou locador de um apartamento na Rua Teste, número 123, apto 11, em Santos/SP. Referido apartamento está locado para Marcos desde o dia 01/02/2023, com valor mensal de R$ 2.500,00. Acontece que desde o dia 01/01/2024 o locatário está sem pagar o aluguel e preciso despejá-lo."""

    action = schemas.CreateNoticeAction(
        case_breakdown=case_breakdown,
        client=client,
        reference_piece=reference_piece,
    )

    last_msg = schemas.Message(actions=[action], text="")
    input_ = schemas.PostChatMessageBody(messages=[last_msg], content="", header_args=smp.HEADER_ARGS)

    output = agent.predict(input_, action)

    for i in output.messages[0].actions[0].lines:
        print(i)
