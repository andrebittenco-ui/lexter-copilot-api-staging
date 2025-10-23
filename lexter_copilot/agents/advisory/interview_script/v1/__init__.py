from typing import Dict, List

from lexter_copilot import msgs, schemas, styles
from lexter_copilot.agents import base, utils
from lexter_copilot.core.app_logger import logger
from lexter_copilot.logic.check_files import get_content_from_user_input
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="advisory/interview_script/v1")

        self.STYLES_MAP = styles.STYLES_MAP_3

    def predict(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateInterviewScriptAction,
    ) -> schemas.OutputBody:
        script_cfg = self.agent_prompts["SCRIPT"]

        client = action.client
        case_breakdown = get_content_from_user_input(self.s3_client, action.case_breakdown, input_)

        replace_map = {"{{client}}": client, "{{case_breakdown}}": case_breakdown}

        script_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            script_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        results = wait_multiple_execution(self.sfn_client, [script_exec])
        lines = get_lines_from_resps(results)

        action = schemas.ReplaceEntireDocumentActionFormatted(lines=lines, stylesMap=self.STYLES_MAP)
        resp_msg = schemas.Message(text="Sua ação foi concluída.", actions=[action])
        output = schemas.OutputBody(success=True, messages=[resp_msg])

        return output


def get_lines_from_resps(results: Dict) -> List[schemas.LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """
    lines_script = utils.format_markdown(results["script"])

    return lines_script


def prepare_output_failure(error: str) -> schemas.OutputBody:
    logger.warning(f"Failed to create interview script: {error}")
    resp_msg = schemas.Message(text=msgs.FAIL_MSG)
    return schemas.OutputBody(success=False, messages=[resp_msg], error=error)


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "Ana Silva"
    case_breakdown = smp.CLIENT_COMMUNICATION_INPUT

    action = schemas.CreateInterviewScriptAction(
        case_breakdown=case_breakdown,
        client=client,
    )
    last_msg = schemas.Message(actions=[action], text="")
    input_ = schemas.PostChatMessageBody(messages=[last_msg], content="", header_args=smp.HEADER_ARGS)

    output = agent.predict(input_, action)

    for i in output.messages[0].actions[0].lines:
        print(i)
