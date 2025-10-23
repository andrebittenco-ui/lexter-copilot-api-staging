from typing import Dict, List

from lexter_copilot.agents import base, utils
from lexter_copilot.agents.pieces.intercurrent_motion import styles
from lexter_copilot.agents.pieces.intercurrent_motion.schemas import AgentInput, AgentOutput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas import LineMarkdown
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="pieces/intercurrent_motion/v2")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        addressing_cfg = self.agent_prompts["ADDRESSING"]
        motion_cfg = self.agent_prompts["MOTION"]
        parts_cfg = self.agent_prompts["PARTS"]

        payload = AgentInput.model_validate(input_.payload)

        client = payload.client
        case_breakdown = payload.case_breakdown
        theses = payload.theses
        evidence_text = payload.evidence_text
        requests = payload.requests

        replace_map = {"{{client}}": client, "{{case_breakdown}}": case_breakdown}

        addressing_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            addressing_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        parts_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            parts_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results = wait_multiple_execution(self.sfn_client, [addressing_exec, parts_exec])

        if theses:
            if len(theses) > 3:
                case_breakdown = case_breakdown + f"\n Adicionar o seguinte fundamento Jurídico: {theses}"

        if evidence_text:
            if len(evidence_text) > 3:
                case_breakdown = case_breakdown + f"\n Falar sobre essas evidências: {evidence_text}"

        if requests:
            if len(requests) > 3:
                case_breakdown = case_breakdown + f"\n Fazer esses pedidos: {requests}"

        logger.info(f"case_breakdown: {case_breakdown}")
        replace_map.update({"{{case_breakdown}}": case_breakdown})
        replace_map.update({"{{parts}}": results["parts"]})

        motion_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            motion_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results_motion = wait_multiple_execution(self.sfn_client, [motion_exec])
        results["motion"] = results_motion["motion"]

        lines = get_lines_from_resps(results)

        agent_output = AgentOutput.model_validate({"piece": lines, "stylesMap": styles.STYLES_MAP})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output


def get_lines_from_resps(results: Dict) -> List[LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines_addressing = utils.format_markdown_with_header(results["addressing"])
    lines_motion = utils.format_markdown_with_header(results["motion"])

    return lines_addressing + lines_motion


if __name__ == "__main__":
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "Lucia"
    case_breakdown = """A parte concorda com a realização da audiência na forma virtural. Apresentação do comprovante de recolhimento das custas inicias Regualização da representação """
    evidence_text = "Tenho foto do macaco Tião provando que ele existe"

    agent_input = AgentInput(case_breakdown=case_breakdown, client=client, evidence_text=evidence_text)

    header_args = smp.HEADER_ARGS
    input_ = ProcessSkillInput(
        skill_id="intercurrent_motion",
        payload=agent_input.model_dump(),
        header_args=header_args,
    )

    output = agent.skill_predict(input_)

    for i in output.payload["piece"]:
        print(i.text)
