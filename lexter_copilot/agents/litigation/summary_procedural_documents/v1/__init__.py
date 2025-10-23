import asyncio
from typing import Dict, List

from lexter_copilot.agents import utils
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.agents.litigation.summary_procedural_documents.styles import STYLES_MAP
from lexter_copilot.agents.litigation.summary_procedural_documents.v1.schemas import AgentInput, AgentOutput
from lexter_copilot.agents_v2.logic.summarize_long_document import summarize_long_document
from lexter_copilot.core.app_logger import logger
from lexter_copilot.logic.check_files import get_content_from_user_input_process_skill
from lexter_copilot.schemas.skills import ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(BaseAgent):
    def __init__(self):
        super().__init__(agent_location="litigation/summary_procedural_documents/v1")

    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:
        """Execute the async prediction function."""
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
        addressing_cfg = self.agent_prompts["ADDRESSING"]
        facts_cfg = self.agent_prompts["FACTS"]
        merits_cfg = self.agent_prompts["MERITS"]
        proof_cfg = self.agent_prompts["PROOF"]
        requests_cfg = self.agent_prompts["REQUESTS"]
        summary_cfg = self.agent_prompts["SUMMARY"]

        payload = AgentInput.model_validate(input_.payload)
        procedural_document = get_content_from_user_input_process_skill(payload.procedural_document)

        procedural_document_for_prompt = await self._get_summarized_document_async(procedural_document, input_.header_args)

        replace_map = {
            "{{procedural_document}}": procedural_document_for_prompt,
        }

        addressing_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            addressing_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        facts_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            facts_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        merits_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            merits_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        proof_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            proof_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        requests_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            requests_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        result_query = wait_multiple_execution(self.sfn_client, [addressing_exec, facts_exec, merits_exec, proof_exec, requests_exec])

        replace_map.update(
            {
                "{{addressing}}": result_query["addressing"],
                "{{facts}}": result_query["facts"],
                "{{merits}}": result_query["merits"],
                "{{proof}}": result_query["proof"],
                "{{requests}}": result_query["requests"],
            }
        )

        summary_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            summary_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        result_summary = wait_multiple_execution(self.sfn_client, [summary_exec])

        lines = get_lines_from_resps(result_summary)

        agent_output = AgentOutput(summary=lines, stylesMap=STYLES_MAP)

        output = SuccessProcessSkillOutput(
            execution_id=input_.execution_id,
            payload=agent_output.model_dump(),
        )

        return output

    async def _get_summarized_document_async(self, procedural_document: str, header_args) -> str:
        """Summarize document if it's too large"""
        MAX_CHARS = 100000
        CHUNK_SIZE = 45000
        TOKEN_MAX = 60000
        if len(procedural_document) <= MAX_CHARS:
            return procedural_document

        try:
            logger.info("Procedural document is large, summarizing...")
            case_context = "Resumo de peça processual para análise"
            summary_result = await summarize_long_document(
                self,
                procedural_document,
                case_context,
                llm_params={"temperature": 0.2, "deploymentName": "gemini-1.5-flash"},
                chunk_size=CHUNK_SIZE,
                token_max=TOKEN_MAX,
                header_args=header_args,
            )
            summary_str = "\n".join(summary_result.chunk_summaries)
            return summary_str[:MAX_CHARS]
        except Exception as e:
            logger.error(f"Error summarizing procedural document: {e}")
            return procedural_document[:MAX_CHARS]


def get_lines_from_resps(results: Dict) -> List:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """

    lines = []
    for name in results.keys():
        lines.extend(utils.format_markdown_with_header(results[name]))

    return lines


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    agent = Agent()
    self = agent

    # Get inputs from request ID in step function
    request_id = "b612026c-fbc2-4e6c-984b-a3077c3b1c71"
    input_, _ = try_get_execution_data(request_id)

    # predict
    check_files_output = agent.check_files_process_skill(input_)
    assert check_files_output.status == "PROCESSED"
    assert check_files_output.files_content_location
    output = agent.skill_predict(input_)

    for line in output.payload["summary"]:
        print(line["text"])
