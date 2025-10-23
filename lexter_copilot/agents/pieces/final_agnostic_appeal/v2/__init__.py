import asyncio
from typing import Dict, List

from lexter_copilot import schemas, styles
from lexter_copilot.agents import base, utils
from lexter_copilot.agents_v2.logic.summarize_long_document import summarize_long_document
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.logic.check_files import get_content_from_user_input
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="pieces/final_agnostic_appeal/v2")
        self.STYLES_MAP = styles.STYLES_MAP_4

    def predict(  # noqa: C901
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
    ) -> schemas.OutputBody:
        # Create new event loop for Lambda environment
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            return loop.run_until_complete(self.apredict(input_, action))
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
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            finally:
                loop.close()

    async def apredict(  # noqa: C901
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
    ) -> schemas.OutputBody:
        reason_facts_cfg = self.agent_prompts["REASON_FACTS"]
        reason_facts_addressing_cfg = self.agent_prompts["REASON_FACTS_ADDRESSING"]
        parts_cfg = self.agent_prompts["PARTS"]
        list_merits_cfg = self.agent_prompts["LIST_MERITS"]
        strategy_cfg = self.agent_prompts["STRATEGY"]
        strategy_cleanup_cfg = self.agent_prompts["STRATEGY_CLEANUP"]
        interposition_cfg = self.agent_prompts["INTERPOSITION"]
        merits_cfg = self.agent_prompts["MERITS"]
        requests_cfg = self.agent_prompts["REQUESTS"]

        client = action.client
        decision_type = action.decision_type
        reference_piece = get_content_from_user_input(self.s3_client, action.reference_piece, input_)
        area = utils.if_other_get_content(action.area)
        legal_piece_micro_type = utils.if_other_get_content(action.legal_piece_micro_type)

        if action.case_breakdown is None:
            case_breakdown = "Não."
        else:
            case_breakdown = get_content_from_user_input(self.s3_client, action.case_breakdown, input_)
            if case_breakdown == reference_piece:  # Removendo caso de arquivo duplicado.
                case_breakdown = "Não."

        theses = action.theses
        requests = action.requests
        timeliness_text = action.timeliness_text

        # If reference_piece is larger than MAX_CHARS chars, summarize it
        MAX_CHARS = 30000
        if len(reference_piece) > MAX_CHARS:
            try:
                logger.info("Reference piece is large, summarizing...")
                case_context = (
                    f"Área: {area}\nTipo de peça: {legal_piece_micro_type}\nTipo de decisão: {decision_type}\nBreakdown do caso: {case_breakdown}"
                )
                summary_result = await summarize_long_document(
                    self,
                    reference_piece,
                    case_context,
                    llm_params={"temperature": 0.2, "deploymentName": "gemini-1.5-flash"},
                    chunk_size=45000,
                    token_max=60000,
                    header_args=input_.header_args,
                )
                summary_str = "\n".join(summary_result.chunk_summaries)
                reference_piece_for_prompt = summary_str[:MAX_CHARS]
            except Exception as e:
                logger.error(f"Error summarizing reference piece: {e}")
                reference_piece_for_prompt = reference_piece[0:MAX_CHARS]
        else:
            reference_piece_for_prompt = reference_piece

        replace_map = {
            "{{client}}": client,
            "{{case_breakdown}}": case_breakdown,
            "{{area}}": area,
            "{{legal_piece_micro_type}}": legal_piece_micro_type,
            "{{reference_piece}}": reference_piece_for_prompt,
            "{{decision_type}}": decision_type,
        }

        case_breakdown_with_theses = case_breakdown
        if theses:
            if len(theses) > 3:
                if case_breakdown == "Não.":
                    case_breakdown_with_theses = f"Adicionar o seguinte fundamento Jurídico: {theses}"
                else:
                    case_breakdown_with_theses = case_breakdown + f"\n Adicionar o seguinte fundamento Jurídico: {theses}"

        if timeliness_text:
            if len(timeliness_text) > 3:
                if case_breakdown_with_theses == "Não.":
                    case_breakdown_with_theses = f"Adicionar o seguinte no capítulo Tempestividade: {timeliness_text}"
                else:
                    case_breakdown_with_theses = case_breakdown_with_theses + f"\n Adicionar o seguinte no capítulo Tempestividade: {timeliness_text}"

        logger.info(f"case_breakdown_with_theses: {case_breakdown_with_theses}")
        replace_map.update({"{{case_breakdown_with_theses}}": case_breakdown_with_theses})

        case_breakdown_with_requests = case_breakdown
        if requests:
            if len(requests) > 3:
                if case_breakdown == "Não.":
                    case_breakdown_with_requests = f"Fazer os seguintes pedidos: {requests}"
                else:
                    case_breakdown_with_requests = case_breakdown + f"\n Fazer os seguintes pedidos: {requests}"

        logger.info(f"case_breakdown_with_requests: {case_breakdown_with_requests}")
        replace_map.update({"{{case_breakdown_with_requests}}": case_breakdown_with_requests})

        parts_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            parts_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        replace_map.update({"{{reference_piece}}": reference_piece_for_prompt})

        reason_facts_addressing_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            reason_facts_addressing_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        reason_facts_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            reason_facts_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results = wait_multiple_execution(self.sfn_client, [reason_facts_exec, reason_facts_addressing_exec, parts_exec])
        replace_map.update({"{{reason_facts}}": results["reason_facts_addressing"] + "\n\n" + results["reason_facts"]})
        replace_map.update({"{{parts}}": results["parts"]})

        list_merit_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            list_merits_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        list_merits_result = wait_multiple_execution(self.sfn_client, [list_merit_exec])
        list_merits = [string for string in list_merits_result["list_merits"].split("\n")]
        replace_map.update({"{{list_merits}}": "\n".join(list_merits)})

        strategy_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            strategy_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        strategy_result = wait_multiple_execution(self.sfn_client, [strategy_exec])
        replace_map.update({"{{strategy}}": strategy_result["strategy"]})

        cleanup_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            strategy_cleanup_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        cleanup_result = wait_multiple_execution(self.sfn_client, [cleanup_exec])
        strategy = cleanup_result["strategy_cleanup"]
        replace_map.update({"{{strategy}}": strategy})
        results.update({"strategy": strategy})
        if cfg.DEBUG_MODE:
            logger.info("STRATEGY")
            logger.info(strategy)

        strategy_titles = []
        for string in strategy.split("\n"):
            if string.startswith("#"):
                strategy_titles.append(string)

        replace_map.update({"{{strategy_titles}}": strategy_titles})

        strategy_list = strategy.split("#")
        strategy_list = [s for s in strategy_list if s.strip()]
        if len(strategy_list) == 1:
            strategy_list = strategy.split("\n")
        if cfg.DEBUG_MODE:
            logger.info("STRATEGY LIST")
            logger.info(strategy_list)

        interpostion_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            interposition_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results.update({"merits": ""})

        merits_execs = []
        for idx, merit in enumerate(replace_map["{{strategy_titles}}"]):
            print("Executando MERITO: ", merit)
            replace_map.update({"{{merit}}": merit})
            if idx >= len(strategy_list):
                logger.warning("Strategy list is smaller than the number of merits")
                replace_map.update({"{{chap_strat}}": ""})
            else:
                replace_map.update({"{{chap_strat}}": strategy_list[idx]})
            merits_cfg["name"] = f"merit_{idx}"
            merits_execs.append(
                prepare_and_execute_single_prompt(
                    self.sfn_client,
                    merits_cfg,
                    input_,
                    replace_map,
                    base_agent=self,
                )
            )
        merits_results = wait_multiple_execution(self.sfn_client, merits_execs)

        for idx, merit_result in enumerate(merits_results.values()):
            results.update({f"merit_{idx}": merit_result})

        results.update({"merits": results["merits"] + "\n\n" + "\n\n".join([results[f"merit_{idx}"] for idx in range(len(merits_results.keys()))])})
        replace_map.update({"{{merits}}": results["merits"]})

        requests_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            requests_cfg,
            input_,
            replace_map,
            base_agent=self,
        )
        results_interposition_request = wait_multiple_execution(self.sfn_client, [interpostion_exec, requests_exec])

        results_final = {
            "interposition": results_interposition_request["interposition"],
            "reason_facts_addressing": results["reason_facts_addressing"],
            "reason_facts": results["reason_facts"],
            "merits": results["merits"],
            "requests": results_interposition_request["requests"],
            "strategy": results["strategy"],
        }

        lines = get_lines_from_resps(results_final)

        action = schemas.ReplaceEntireDocumentActionFormatted(lines=lines, stylesMap=self.STYLES_MAP)
        resp_msg = schemas.Message(text="Sua peça foi criada.", actions=[action])
        output = schemas.OutputBody(success=True, messages=[resp_msg])

        return output


def get_lines_from_resps(results: Dict) -> List[schemas.LineMarkdown]:
    """
    Prepare lines from enderecamento, contrato, meritos and pedidos.
    """
    break_page_line = schemas.LineMarkdown(type=styles.PAGE_BREAK, text="")
    lines_addressing = utils.format_addressing(results["interposition"])
    lines_facts_addressing = utils.format_addressing(results["reason_facts_addressing"])
    lines_facts = utils.format_markdown(results["reason_facts"])
    lines_merits = utils.format_markdown(results["merits"])
    lines_requets = utils.format_markdown(results["requests"])

    if cfg.DEBUG_MODE:
        lines_strategy = utils.format_markdown(results["strategy"])
        return (
            lines_addressing
            + [break_page_line]
            + lines_facts_addressing
            + lines_facts
            + lines_merits
            + lines_requets
            + [break_page_line]
            + lines_strategy
        )

    return lines_addressing + [break_page_line] + lines_facts_addressing + lines_facts + lines_merits + lines_requets


if __name__ == "__main__":
    import uuid

    from lexter_copilot.agents_v2 import helper

    agent = Agent()
    self = agent
    request_id = "9aab8a3e-5f4b-4a54-a0d4-3c6668b4dba9"  # Example request ID

    input_, action = helper.get_inputs_from_request_id_in_step_function(request_id)
    input_.header_args.request_id = uuid.uuid4().hex
    output = agent.predict(input_, action)

    for i in output.messages[0].actions[0].lines:
        print(i.text)
