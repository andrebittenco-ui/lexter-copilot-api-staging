import re

from bs4 import BeautifulSoup

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.chat.edit_document.v2.schemas import AgentInput, AgentOutput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt_base, wait_multiple_execution


class Agent(BaseAgent):
    def __init__(self):
        super().__init__(agent_location="chat/edit_document/v2")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        def cleanhtml(raw_html):
            soup = BeautifulSoup(raw_html, "html.parser")
            cleantext = soup.get_text()
            cleantext = re.sub(r"\s+", " ", cleantext).strip()
            cleantext = re.sub(r"[^\w\s]", "", cleantext)
            if cleantext.lower().startswith("html"):
                cleantext = cleantext[4:].strip()
            return cleantext

        agent_input = AgentInput.model_validate(input_.payload)

        main_sys_cfg = self.agent_prompts["EDIT_DOCUMENT"]
        replace_map = {
            "{{to_edit_text}}": agent_input.to_edit_text,
            "{{user_instructions}}": agent_input.user_instructions,
            "{{document_text}}": agent_input.document_text,
        }
        main_exec = prepare_and_execute_single_prompt_base(self.sfn_client, main_sys_cfg, replace_map, input_.header_args, base_agent=self)
        logger.info(f"Started executions: {main_exec}")

        results = wait_multiple_execution(self.sfn_client, [main_exec])
        logger.info("Got results")

        suggested_text_html = results["edit_document"]
        suggested_text = cleanhtml(suggested_text_html)
        agent_output = AgentOutput(suggested_text=suggested_text, suggested_text_html=suggested_text_html)
        logger.info("Prepared agent_output")

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )
        logger.info("Prepared output")

        return output


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    request_id = "test-request_id-cecd10c8a7474655badfb9d41589d63e"
    input_, _ = try_get_execution_data(request_id)

    agent = Agent()
    self = agent

    output = agent.skill_predict(input_)
    print(output.model_dump_json(indent=2))
