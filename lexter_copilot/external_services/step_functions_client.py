import time

from botocore import exceptions
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str

MAX_TIME = 5 * 60  # 5 minutes
INTERVAL = 5


def adjust_exec_name(exec_name: str, max_len: int = 80) -> str:
    """Removes accents, spaces, special characters from string and caps to 80 chars"""
    exec_name = "".join(ch for ch in exec_name if ch.isalnum() or ch == "-" or ch == "_")
    return exec_name[:max_len]


class BaseInput(BaseModel):
    external_id: str = Field(default_factory=get_uuid_str)


def start_execution(
    sfn_client,
    input_: BaseInput,
    stt_mch_arn: str,
    fail_if_exists: bool,
) -> str:
    exec_name = adjust_exec_name(input_.external_id)
    try:
        resp = sfn_client.start_execution(
            name=exec_name,
            stateMachineArn=stt_mch_arn,
            input=input_.model_dump_json(exclude_none=True),
        )
        exec_arn = resp["executionArn"]
        logger.info("Started execution: '%s'", exec_arn)
    except exceptions.ClientError as e:
        if e.response["Error"]["Code"] == "ExecutionAlreadyExists" and not fail_if_exists:
            logger.warning("Execution already exists. Returning response with executionArn")
            exec_arn = prepare_execution_arn(exec_name, stt_mch_arn)
        else:
            raise e
    return exec_arn


def prepare_execution_arn(exec_name: str, state_machine_arn: str) -> str:
    state_machine_name = state_machine_arn.split(":")[-1]
    exec_arn_base = ":".join(state_machine_arn.split(":")[:-2])
    exec_arn = f"{exec_arn_base}:execution:{state_machine_name}:{exec_name}"
    return exec_arn


def wait_execution(
    sfn_client,
    exec_arn: str,
    max_time: int = MAX_TIME,
    interval: float = INTERVAL,
) -> dict:
    start = time.time()
    # Wait for the execution to complete
    while True:
        time.sleep(interval)
        logger.debug("Checking execution status")

        try:
            output = sfn_client.describe_execution(executionArn=exec_arn)
        except sfn_client.exceptions.ExecutionDoesNotExist as e:
            logger.error("Execution does not exist")
            raise e
        except Exception as e:
            output = {"status": "UNKNOWN"}
            logger.debug("Unknown exception, ", e)

        execution_status = output["status"]
        if execution_status not in ["RUNNING", "UNKNOWN"]:
            logger.debug("Finished execution of state machine '%s' with status '%s'", exec_arn, execution_status)
            break
        # Add timeout
        if time.time() - start > max_time:
            logger.error("Timeout reached")
            raise TimeoutError("Timeout reached")
    return output
