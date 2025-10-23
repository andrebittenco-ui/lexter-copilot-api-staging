from typing import Dict, List

from lexter_copilot import schemas, styles
from lexter_copilot.agents import base, utils
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.logic.check_files import get_content_from_user_input
from lexter_copilot.skills.piece_sections import prepare_and_execute_single_prompt, wait_multiple_execution


class Agent(base.BaseAgent):
    def __init__(self):
        super().__init__(agent_location="pieces/interlocutory_agnostic_appeal/v3")
        self.STYLES_MAP = styles.STYLES_MAP_3

    def predict(  # noqa: C901
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
    ) -> schemas.OutputBody:
        facts_cfg = self.agent_prompts["FACTS"]
        parts_cfg = self.agent_prompts["PARTS"]
        list_merits_cfg = self.agent_prompts["LIST_MERITS"]
        strategy_cfg = self.agent_prompts["STRATEGY"]
        addressing_cfg = self.agent_prompts["ADDRESSING"]
        merits_cfg = self.agent_prompts["MERITS"]
        requests_cfg = self.agent_prompts["REQUESTS"]

        client = action.client
        decision_type = action.decision_type
        reference_piece = get_content_from_user_input(self.s3_client, action.reference_piece, input_)
        area = utils.if_other_get_content(action.area)
        legal_piece_micro_type = utils.if_other_get_content(action.legal_piece_micro_type)

        theses = action.theses
        requests = action.requests
        timeliness_text = action.timeliness_text

        if action.case_breakdown is None:
            case_breakdown = "Não."
        else:
            case_breakdown = get_content_from_user_input(self.s3_client, action.case_breakdown, input_)
            if case_breakdown == reference_piece:  # Removendo caso de arquivo duplicado.
                case_breakdown = "Não."

        replace_map = {
            "{{client}}": client,
            "{{case_breakdown}}": case_breakdown,
            "{{area}}": area,
            "{{legal_piece_micro_type}}": legal_piece_micro_type,
            "{{reference_piece}}": reference_piece[0:3000],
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

        replace_map.update({"{{reference_piece}}": reference_piece})

        addressing_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            addressing_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results = wait_multiple_execution(self.sfn_client, [addressing_exec, parts_exec])
        replace_map["{{parts}}"] = results["parts"]

        facts_exec = prepare_and_execute_single_prompt(
            self.sfn_client,
            facts_cfg,
            input_,
            replace_map,
            base_agent=self,
        )

        results_facts = wait_multiple_execution(self.sfn_client, [facts_exec, addressing_exec, parts_exec])
        results["facts"] = results_facts["facts"]
        replace_map.update({"{{facts}}": results["facts"]})

        remove_section = results["addressing"].lower().find("nestes termos")
        results["addressing"] = results["addressing"][0:remove_section]  # Caso não exista é -1 então ele pega tudo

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
        strategy = strategy_result["strategy"]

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
        results_request = wait_multiple_execution(self.sfn_client, [requests_exec])

        results_final = {
            "addressing": results["addressing"],
            "facts": results["facts"],
            "merits": results["merits"],
            "requests": results_request["requests"],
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
    lines_addressing = utils.format_addressing(results["addressing"])
    lines_facts = utils.format_markdown(results["facts"])

    lines_merits = utils.format_markdown(results["merits"])
    lines_requests = utils.format_markdown(results["requests"])

    if cfg.DEBUG_MODE:
        lines_strategy = utils.format_markdown(results["strategy"])
        return lines_addressing + [break_page_line] + lines_facts + lines_merits + lines_requests + [break_page_line] + lines_strategy

    return lines_addressing + [break_page_line] + lines_facts + lines_merits + lines_requests


if __name__ == "__main__":
    from lexter_copilot import enums
    from lexter_copilot.external_services.lexter_nlp_light.s3 import upload_object
    from lexter_copilot.logic.check_files import get_all_files_status_and_content
    from tests import samples as smp

    agent = Agent()
    self = agent

    client = "Banco Bradesco Financiamentos S/A."
    area = "civel"
    legal_piece_micro_type = "Agravo de Instrumento"
    decision_type = "decisoes_interlocutorias"
    case_breakdown = None
    requests = "Multa de 123mil reais"
    # Reference Piece

    d_id = "59198"
    file = schemas.File(id=d_id, cortexId=d_id, url="", name=d_id)
    reference_piece = schemas.FileUserInput(source=enums.SourceType.FILE, file=file)

    # File location
    _, content = get_all_files_status_and_content([file])
    files_content_location = upload_object(self.s3_client, content)

    output_check_files = {
        "files_content_location": files_content_location,
        "status": "PROCESSED",
    }

    action = schemas.CreateOnePieceAction(
        case_breakdown=case_breakdown,
        area=area,
        legal_piece_micro_type=legal_piece_micro_type,
        client=client,
        legal_piece_macro_type="recurso",
        reference_piece=reference_piece,
        decision_type=decision_type,
        requests=requests,
    )

    last_msg = schemas.Message(actions=[action], text="")
    input_ = schemas.PostChatMessageBody(messages=[last_msg], content="", output_check_files=output_check_files, header_args=smp.HEADER_ARGS)

    output = agent.predict(input_, action)

    for i in output.messages[0].actions[0].lines:
        print(i.text)
