from typing import List

import requests

from lexter_copilot.agents.litigation.juit_api_config import JUIT_ENDPOINT
from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.skills import FailedProcessSkillOutput, ProcessSkillInput, ProcessSkillOutput


def request_precedent(
    input_,
    query: str,
    limit=30,
    search_on: List = ["headnote"],
    court_code: List = [],
    min_date: str = "",
    sort_field: List = ["score", "order_date", "juit_id"],
    sort_direction: List = ["desc", "desc", "desc"],
):
    api_base = JUIT_ENDPOINT["jurisprudence"]["api_base"]
    header = JUIT_ENDPOINT["jurisprudence"]["header"]
    auth = (JUIT_ENDPOINT["jurisprudence"]["auth"]["user"], JUIT_ENDPOINT["jurisprudence"]["auth"]["secret"])

    if min_date:
        min_date = "$gte" + min_date[:10].replace("-", "")

    degree = ["Tribunal Superior", "2ª Instância", "Administrativo"]

    ### PARAMS
    params = {
        "query": query,
        "owner": "assistant.lexter@lexter.ai",
        "search_on": search_on,
        "disable_synonym_on": search_on,
        "sort_by_field": sort_field,
        "sort_by_direction": sort_direction,
        "degree": degree,
        "court_code": court_code,
        "order_date": min_date,
        "limit": limit,
    }

    logger.info("Fazendo chamada na API da JUIT.")
    response = requests.get(api_base, headers=header, auth=auth, params=params)

    if response.status_code != 200:
        return prepare_output_failure(input_, str(f"Status code {response.status_code}"))

    total_n_juris = response.json()["total"]
    response = response.json()["items"]

    logger.info(f"Total de Juris encontradas: {total_n_juris}")

    # # Send to lexter_events
    # header_args = HeaderArgs(**input_.header_args) if hasattr(input_, "header_args") else HeaderArgs.model_validate({})
    # # Send SUCCESS event
    # lexter_events.send_event(
    #     header_args=header_args,
    #     action=enums.Action.SEARCH_PRECEDENTS,
    #     sub_action=enums.SubAction.END,
    #     external_id=header_args.request_id,
    #     payload={"total_results": total_n_juris},
    # )

    return response


def prepare_output_failure(input_: ProcessSkillInput, error: str) -> ProcessSkillOutput:
    logger.warning(f"Failed: {error}")
    return FailedProcessSkillOutput(
        execution_id=input_.execution_id,
        error=error,
    )
