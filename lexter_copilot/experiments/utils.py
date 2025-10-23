"""
Utility functions for experimental purposes.

For development and debugging only. Do not use in production.
"""

import json
from typing import Optional, Tuple, Union

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import get_config_file_by_stage
from lexter_copilot.external_services.clients import sfn_client
from lexter_copilot.schemas import OutputBody, PostChatMessageBody
from lexter_copilot.schemas.skills import FailedProcessSkillOutput, ProcessSkillInput, ProcessSkillOutput, SuccessProcessSkillOutput


def try_get_execution_data(
    request_id: str,
) -> Tuple[Union[PostChatMessageBody, ProcessSkillInput], Optional[Union[OutputBody, ProcessSkillOutput]]]:
    for stage in ["sandbox", "staging", "production"]:
        try:
            logger.info(f"{request_id}: Trying to get execution data in stage: {stage}")
            input_data, output_data = get_execution_input_output(request_id, stage=stage)
            if input_data is not None:
                logger.info(f"{request_id}: Successfully got execution data in stage: {stage}")
                break
        except Exception as e:
            logger.error(f"{request_id}: Error getting execution data in stage: {stage}. Error: {e}")
            continue
    if not input_data:
        raise ValueError(f"No input data found for request ID: {request_id}")
    return input_data, output_data


def try_get_process_skill_input_output(
    request_id: str,
) -> Tuple[ProcessSkillInput, Optional[ProcessSkillOutput]]:
    """Get ProcessSkill input/output data across stages.

    Args:
        request_id: The request ID to fetch data for

    Returns:
        Tuple of ProcessSkillInput and optional ProcessSkillOutput

    Raises:
        ValueError: If no ProcessSkill input data found for the request ID
    """
    for stage in ["sandbox", "staging", "production"]:
        try:
            logger.info(f"{request_id}: Trying to get ProcessSkill execution data in stage: {stage}")
            input_data, output_data = get_execution_input_output(request_id, stage=stage)
            if input_data is not None and isinstance(input_data, ProcessSkillInput):
                logger.info(f"{request_id}: Successfully got ProcessSkill execution data in stage: {stage}")
                # Ensure output_data is ProcessSkillOutput or None
                process_skill_output = output_data if isinstance(output_data, ProcessSkillOutput) else None
                return input_data, process_skill_output
        except Exception as e:
            logger.error(f"{request_id}: Error getting ProcessSkill execution data in stage: {stage}. Error: {e}")
            continue
    raise ValueError(f"No ProcessSkill input data found for request ID: {request_id}")


def get_execution_input_output(
    request_id: str,
    stage: str = cfg.STAGE,
) -> Tuple[Optional[Union[PostChatMessageBody, ProcessSkillInput]], Optional[Union[OutputBody, ProcessSkillOutput]]]:
    """Fetch execution data for a given request ID."""
    execution_data = get_execution_data(request_id, stage)
    if execution_data is None:
        return None, None

    start_date = execution_data.get("startDate")
    execution_timestamp = start_date.timestamp() if start_date else None
    input_raw = json.loads(execution_data["input"])
    input_type = input_raw.get("input_type")

    if input_type == "ProcessSkillInput":
        input_data = ProcessSkillInput.model_validate(input_raw)
        input_data.execution_timestamp = execution_timestamp
    else:
        input_data = PostChatMessageBody.model_validate_json(execution_data["input"])

    if execution_data["status"] != "SUCCEEDED":
        logger.info(f"{request_id}: Execution status is {execution_data['status']}")
        return input_data, None

    output_dict = json.loads(execution_data["output"])
    logger.debug(f"{request_id}: Got output data with keys: {list(output_dict.keys())}")

    try:
        if input_type == "ProcessSkillInput":
            payload = output_dict["output_chat_worker"]["Payload"]
            if payload.get("success"):
                output_data = SuccessProcessSkillOutput.model_validate(payload)
            else:
                output_data = FailedProcessSkillOutput.model_validate(payload)
        else:
            output_data = OutputBody.model_validate(output_dict["output_chat_worker"]["Payload"])
    except Exception as e:
        logger.error(f"{request_id}: Error parsing output data: {e}")
        output_data = None

    logger.info(f"{request_id}: Successfully parsed output data")
    return input_data, output_data


def get_execution_data(
    request_id: str,
    stage: str = cfg.STAGE,
) -> Optional[dict]:
    """Get execution data from Step Functions using the request ID."""
    execution_arn = prepare_execution_arn_from_id(request_id, stage=stage)
    try:
        execution_data = sfn_client.describe_execution(executionArn=execution_arn)
        logger.debug(f"{request_id}: Got execution data")
        return execution_data
    except sfn_client.exceptions.ExecutionDoesNotExist:
        logger.warning(f"{request_id}: Execution not found")
        return None


def prepare_execution_arn_from_id(
    execution_id: str,
    stage: str = cfg.STAGE,
) -> str:
    """Prepare execution ARN from execution ID."""
    execution_prefix = prepare_execution_prefix_from_stage(stage)
    return f"{execution_prefix}:{execution_id}"


def prepare_execution_prefix_from_stage(
    stage: str = cfg.STAGE,
) -> str:
    stage_config = get_config_file_by_stage(stage)

    aws_region = "us-east-1"
    aws_account = stage_config["AWS_DEFAULT_ACCOUNT"]
    stack_name = stage_config["main"]["STACK_NAME"]
    return f"arn:aws:states:{aws_region}:{aws_account}:execution:{stack_name}"


def print_case_details(case_id: str) -> None:
    """Print details of a case including documents and task executions.

    Args:
        case_id: ID of the case to retrieve
    """
    from lexter_copilot.core.database import get_table
    from lexter_copilot.crud import cases

    # Get table and case with all fields loaded
    table = get_table()
    case = cases.get_case(table, case_id, load_documents=True, load_task_executions=True)

    if not case:
        print(f"Case {case_id} not found")
        return

    print(f"\nCase ID: {case.id}")

    print("\nDocuments:")
    for doc in case.documents:
        print(f"- Document {doc.document_id}: {doc.doc_type}")

    print("\nTask Executions:")
    for exec_name, execution in case.task_executions.items():
        print(f"- Task {exec_name}: {execution.status}")


if __name__ == "__main__":
    request_id = "454cd1a1-5f73-4913-8364-22a8f5293fc2"
    input_data, output_data = try_get_execution_data(request_id)
    print(input_data)
    print(output_data)

    case_id = "34e86abf-abb5-4597-a58a-e6264524d6fe"
    print_case_details(case_id)
