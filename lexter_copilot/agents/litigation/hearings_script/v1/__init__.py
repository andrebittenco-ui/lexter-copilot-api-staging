import asyncio
from typing import Dict, List

from lexter_copilot.agents import base, utils
from lexter_copilot.agents.litigation.hearings_script import styles
from lexter_copilot.agents.litigation.hearings_script.schemas import AgentInput, AgentOutput
from lexter_copilot.agents_v2.logic.summarize_long_document import summarize_long_document
from lexter_copilot.core.app_logger import logger
from lexter_copilot.logic.check_files import get_content_from_user_input_process_skill
from lexter_copilot.schemas import LineMarkdown
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/hearings_script/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        # Create new event loop for Lambda environment
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            # Run prediction in event loop
            return loop.run_until_complete(self.skill_predict_async(input_))
        except Exception as e:
            logger.error(f"Error in prediction: {str(e)}")
            raise
        finally:
            # Proper cleanup
            try:
                # Cancel all running tasks
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()

                # Wait for tasks to finish cancellation
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))

                loop.run_until_complete(loop.shutdown_asyncgens())
                loop.close()
            except Exception as e:
                logger.error(f"Error cleaning up event loop: {str(e)}")

    async def skill_predict_async(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        script_cfg = self.agent_prompts["SCRIPT"]

        payload = AgentInput.model_validate(input_.payload)

        reference_piece_complaint_raw = get_content_from_user_input_process_skill(payload.reference_piece_complaint)
        reference_piece_answer_raw = get_content_from_user_input_process_skill(payload.reference_piece_answer)

        reference_piece_complaint = await self._get_summarized_document_async(reference_piece_complaint_raw, input_.header_args)
        reference_piece_answer = await self._get_summarized_document_async(reference_piece_answer_raw, input_.header_args)

        client = payload.client
        witness = payload.witness
        case_breakdown = payload.case_breakdown

        replace_map = {
            "{{reference_piece_complaint}}": reference_piece_complaint,
            "{{reference_piece_answer}}": reference_piece_answer,
            "{{client}}": client,
            "{{witness}}": witness,
            "{{case_breakdown}}": case_breakdown,
        }

        script_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            script_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        results = wait_multiple_execution(self.sfn_client, [script_exec])

        lines = get_lines_from_resps(results)

        agent_output = AgentOutput.model_validate({"hearings_script": lines, "stylesMap": styles.STYLES_MAP})

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output

    async def _get_summarized_document_async(self, document: str, header_args) -> str:
        """Summarize document if it's too large"""
        MAX_CHARS = 60000
        CHUNK_SIZE = 45000
        TOKEN_MAX = 60000
        if len(document) <= MAX_CHARS:
            return document

        try:
            logger.info("Document is large, summarizing...")
            case_context = "Resumo de peça processual para análise"
            summary_result = await summarize_long_document(
                self,
                document,
                case_context,
                llm_params={"temperature": 0.2, "deploymentName": "claude-3-5-haiku"},
                chunk_size=CHUNK_SIZE,
                token_max=TOKEN_MAX,
                header_args=header_args,
            )
            summary_str = "\n".join(summary_result.chunk_summaries)
            return summary_str[:MAX_CHARS]
        except Exception as e:
            logger.error(f"Error summarizing document: {e}")
            return document[:MAX_CHARS]


def get_lines_from_resps(results: Dict) -> List[LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines_script = utils.format_markdown(results["script"])

    return lines_script


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    agent = Agent()
    self = agent

    # Load execution data using utility function
    execution_id = "a7e415b3-77ff-46b3-8da9-5172122bfe69"
    input_, _ = try_get_execution_data(execution_id)

    output = agent.skill_predict(input_)
    for i in output.payload["hearings_script"]:
        print(i)
