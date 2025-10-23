import json
import time

import boto3

from lexter_copilot import schemas
from lexter_copilot.api_client import LexterCopilotApi
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from tests import samples as smp


def get_stack_output(output_key: str) -> str:
    client = boto3.client("cloudformation")
    response = client.describe_stacks(StackName=cfg.main.STACK_NAME)
    stack_outputs = response["Stacks"][0]["Outputs"]
    for value in stack_outputs:
        if str(value["OutputKey"]) == output_key:
            return value["OutputValue"]
    raise Exception(f"stack output {output_key} was not found")


def load_lc_client() -> LexterCopilotApi:
    if cfg.STAGE == "local":
        api_url = "http://localhost:8000"
        auth_token = "test-auth"
        lc_client = LexterCopilotApi(api_url=api_url, auth_token=auth_token)
    else:
        api_url = get_stack_output(cfg.api.API_URL_OUTPUT)
        auth_token = cfg.secrets.AUTH_TOKEN_SECRET_KEY.get_secret_value()
        lc_client = LexterCopilotApi(api_url=api_url, auth_token=auth_token)
    return lc_client


def post_and_wait(
    lc_client: LexterCopilotApi,
    input_: schemas.PostChatMessageBody,
) -> schemas.OutputBody:
    post_resp = lc_client.post_chat_message(input_)
    logger.info("Sent request to Copilot API")

    assert post_resp.status == "ACCEPTED"
    assert post_resp.error is None
    logger.info("Asserted response from Copilot API")

    exec_resp = _wait_for_execution(post_resp.executionArn)
    exec_resp_output = json.loads(exec_resp["output"])
    output = schemas.OutputBody.model_validate(exec_resp_output["output_chat_worker"]["Payload"])
    logger.info("Finished execution of state machine: %s", post_resp.executionArn)

    return output


def _wait_for_execution(execution_arn: str) -> dict:
    stepfunctions_client = boto3.client("stepfunctions")
    while True:
        time.sleep(10)
        logger.info("Checking execution status")
        exec_resp = stepfunctions_client.describe_execution(executionArn=execution_arn)
        if exec_resp["status"] != "RUNNING":
            break
    logger.info("Finished execution of state machine: %s", execution_arn)
    return exec_resp


def prepare_default_chat_input() -> schemas.PostChatMessageBody:
    message = schemas.Message(text="Qual é a capital do Cazaquistão?", context="Qual é a capital do Cazaquistão?", actions=[])
    input_ = schemas.PostChatMessageBody(
        messages=[message],
        content="Any",
        header_args=smp.HEADER_ARGS,
    )
    return input_


def prepare_interview_script_input() -> schemas.PostChatMessageBody:
    action = schemas.CreateInterviewScriptAction(client="Ana Silva", case_breakdown=smp.CLIENT_COMMUNICATION_INPUT)
    message = schemas.Message(text="Any", context="Any", actions=[action])
    input_ = schemas.PostChatMessageBody(
        messages=[message],
        content="Any",
        header_args=smp.HEADER_ARGS,
    )
    return input_
