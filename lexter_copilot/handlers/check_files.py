import json
from typing import Any, Dict

from lexter_copilot import router
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.step_functions import LambdaContext, init_handler
from lexter_copilot.logic import check_files as cf_logic
from lexter_copilot.schemas.skills import ProcessSkillInput


def handler(event: Dict[str, Any], context: LambdaContext) -> dict:
    base_payload, _ = init_handler(event, context)  # noqa: F823

    if base_payload.Body.get("input_type") == "ProcessSkillInput":
        input_ = ProcessSkillInput.model_validate(base_payload.Body)
        agent, _ = router.load_agent_from_skill_input(input_)
        output = agent.check_files_process_skill(input_)
        logger.info("Done processing files")
    else:
        output = cf_logic.check_files(base_payload.Body, base_payload.Context)

    return output.model_dump(exclude_none=True)


if __name__ == "__main__":
    from lexter_copilot.experiments.utils import try_get_execution_data

    # Option 1: Use request_id to get execution data
    request_id = "6349b819-aa17-4843-aa5c-aa7b8380f65a"
    input_, output = try_get_execution_data(request_id)
    print("Input data type:", type(input_))
    print("Input data keys:", input_.model_dump().keys())

    # Option 2: Use json file
    from pathlib import Path

    fpath = Path("/workspaces/lexter-copilot-api/check_files_event.json")
    if fpath.exists():
        event = json.loads(fpath.read_text())["Payload"]
        context = LambdaContext()
        context._aws_request_id = "test"
        output = handler(event, context)
