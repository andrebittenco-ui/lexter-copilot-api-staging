from typing import Dict

from lexter_copilot import styles
from lexter_copilot.agents import utils
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.chat.update_entire_document.v1.schemas import AgentInput, AgentOutput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.logic.check_files import get_content_from_user_input_process_skill
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt_base, wait_multiple_execution


class Agent(BaseAgent):
    def __init__(self):
        super().__init__(agent_location="chat/update_entire_document/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        get_titles_cfg = self.agent_prompts["GET_TITLES"]
        get_context_cfg = self.agent_prompts["GET_CONTEXT"]
        get_update_cfg = self.agent_prompts["UPDATE_CONTEXT"]

        agent_input = AgentInput.model_validate(input_.payload)
        document = get_content_from_user_input_process_skill(agent_input.document)
        case_breakdown = agent_input.case_breakdown

        replace_map = {"{{document}}": document, "{{case_breakdown}}": case_breakdown}

        # GET TITLES
        exec = prepare_and_execute_single_prompt_base(self.sfn_client, get_titles_cfg, replace_map, input_.header_args, base_agent=self)
        logger.info(f"Started executions: {exec}")

        results_titles = wait_multiple_execution(self.sfn_client, [exec])
        logger.info("Got results")

        # GET CONTEXT
        titles = results_titles["get_titles"]

        replace_map.update(
            {
                "{{all_sections}}": titles,
            }
        )

        exec_list = []

        title_list = titles.split(";")
        for i, section in enumerate(title_list):
            section = section.strip()
            if i + 1 == len(title_list):
                parar = "Copiar até o final"
            elif i == 0:
                parar = f"Além do capítulo indicado, copiar o início da peça também e só parar no '{title_list[i+1].strip()}'."
            else:
                parar = f"Para antes do capítulo '{title_list[i+1].strip()}'"

            section = section.strip()
            replace_map.update({"{{section}}": section, "{{stop}}": parar})
            print(replace_map["{{stop}}"])
            exec = prepare_and_execute_single_prompt_base(self.sfn_client, get_context_cfg, replace_map, input_.header_args, base_agent=self)
            logger.info(f"Started executions: {exec}")
            exec_list.append({section: exec["get_context"]})

        results_context = wait_multiple_execution(self.sfn_client, exec_list)
        logger.info("Got context")

        replace_map.update(
            {
                "{{all_sections}}": titles,
            }
        )

        exec_list = []

        for k, v in results_context.items():
            replace_map.update(
                {
                    "{{section}}": v,
                }
            )

            exec = prepare_and_execute_single_prompt_base(self.sfn_client, get_update_cfg, replace_map, input_.header_args, base_agent=self)
            logger.info(f"Started executions: {exec}")
            exec_list.append({k: exec["update_context"]})

        results_update = wait_multiple_execution(self.sfn_client, exec_list)

        lines = get_lines_from_resps(results_update)
        agent_output = AgentOutput(document=lines, stylesMap=styles.STYLES_MAP_3)
        logger.info("Prepared agent_output")

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )
        logger.info("Prepared output")

        return output


def get_lines_from_resps(results: Dict):
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines = []

    for k, v in results.items():
        if k == list(results.keys())[0]:
            lines.extend(utils.format_addressing(v))
        else:
            lines.extend(utils.format_markdown(v, clean_numbers=False))

    return lines


if __name__ == "__main__":
    from lexter_copilot.schemas import File, FileUserInput
    from tests import samples as smp

    agent = Agent()
    self = agent

    # Reference Piece

    d_id = "61158"
    file = File(id=d_id, cortexId=d_id, url="", name=d_id)
    reference_piece = FileUserInput(source="FILE", file=file)
    case_breakdown = "O apelante é Alladin da Silva, o ocorrido aconteceu em 10 de janeiro de 2021, que acusaram ele de roubar um celular da Apple."

    payload = {"document": reference_piece, "case_breakdown": case_breakdown}
    agent_input = AgentInput.model_validate(payload)

    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="summary_procedural_documents",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)

    for i in output.payload["document"]:
        print(i.text)
