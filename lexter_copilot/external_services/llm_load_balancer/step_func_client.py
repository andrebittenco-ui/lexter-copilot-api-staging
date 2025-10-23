import json

import boto3

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import step_functions_client as sfc
from lexter_copilot.external_services.lexter_nlp_light import s3
from lexter_copilot.external_services.llm_load_balancer import schemas, utils

DEFAULT_EXPIRATION = 60 * 60 * 8  # in seconds
MAX_TIME = 5 * 60  # in seconds
s3_client = boto3.client("s3")


def start_execution(
    sfn_client,
    input_: schemas.Input,
    apply_filter_messages_list: bool = True,
    use_messages_list_location: bool = False,
    state_machine_arn: str = cfg.LLM_LOAD_BALANCER_STT_MCH_ARN,
    fail_if_exists: bool = True,
    bucket: str = cfg.BUCKET_ML_WORKER,
    expiration: int = DEFAULT_EXPIRATION,
) -> str:
    """Starts a state machine execution with the given input."""
    if apply_filter_messages_list:
        input_.messages_list = utils.filter_messages_list(input_.messages_list, input_.chat_parameters.past_messages_to_include)
    if use_messages_list_location:
        input_ = adapt_input_with_messages_list_signed_url_location(input_, expiration=expiration, bucket=bucket)
    return sfc.start_execution(sfn_client, input_, state_machine_arn, fail_if_exists=fail_if_exists)


def adapt_input_with_messages_list_signed_url_location(
    input_: schemas.Input,
    expiration: int = DEFAULT_EXPIRATION,
    bucket: str = cfg.BUCKET_ML_WORKER,
) -> schemas.Input:
    """Uploads messages_list to S3 and updates input with messages_list_signed_url_location"""
    if input_.messages_list_signed_url_location and not input_.messages_list:
        logger.info("Already has messages_list_signed_url_location and no messages_list")
        return input_
    location = s3.upload_object(s3_client, json.dumps(input_.model_dump(exclude_none=True)["messages_list"]), bucket=bucket)
    input_.messages_list_signed_url_location = s3.get_presigned_url_from_location(s3_client, location, expiration=expiration)
    input_.messages_list = None
    return input_


def wait_execution(
    sfn_client,
    exec_arn: str,
    max_time: int = MAX_TIME,
    interval: float = 5,
) -> schemas.CompletionOutput:
    exec_output = sfc.wait_execution(sfn_client, exec_arn, max_time=max_time, interval=interval)
    return schemas.CompletionOutput.model_validate_json(exec_output["output"])


if __name__ == "__main__":
    sfn_client = boto3.client("stepfunctions")

    exec_arn = "arn:aws:states:us-east-1:216495393214:execution:llm-load-balancer-staging:skills-602fb6360d767fce978a11d6c14bd4e7-c9c7f17ddbe3a02d7467da3a31a9dd33"
    output = wait_execution(sfn_client, exec_arn)
    print(output)
