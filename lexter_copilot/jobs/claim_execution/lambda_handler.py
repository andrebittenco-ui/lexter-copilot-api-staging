import json
from typing import Dict, List

import boto3

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.sns_alerts import send_error_alert
from lexter_copilot.jobs.claim_execution.schemas import FailedJobResponse, SingleExecutionResult, SingleStatus, SuccessJobResponse
from lexter_copilot.services.claim_execution import crud
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import ClaimExecutionOut
from lexter_copilot.simple_utils import flatten_multiline_text

assistant_table = get_assistant_table()
sfn_client = boto3.client("stepfunctions")


def handler(event: Dict, context: Dict) -> dict:
    """Job para processar execuções de claims enfileiradas."""
    logger.info("Starting claim execution job")
    try:
        accepted_executions = crud.get_all_claim_executions_by_status(table=assistant_table, status=ClaimExecutionStatus.ACCEPTED)
        logger.info(f"Found {len(accepted_executions)} ACCEPTED executions")
        if not accepted_executions:
            return SuccessJobResponse(message="No ACCEPTED executions to process").model_dump()

        claim_ids_to_process = sorted(set([execution.claim_id for execution in accepted_executions]))
        logger.info(f"Found {len(claim_ids_to_process)} claims to process")

        results = process_claims(claim_ids_to_process)
        logger.info(f"Processed {len(results)} claims")

        return SuccessJobResponse(message="Claim execution job completed", results=results).model_dump(exclude_none=True)

    except Exception as e:
        error_msg = f"Error in claim execution job: {str(e)}"
        logger.error(error_msg)
        _send_job_failure_alert(error_msg, event)
        return FailedJobResponse(message="Job failed", error_msg=error_msg).model_dump()


def process_claims(claim_ids_to_process: List[str]) -> List[SingleExecutionResult]:
    """Process all claims and return counts and errors."""
    results = []
    for claim_id in claim_ids_to_process:
        result = _try_process_single_claim(claim_id)
        results.append(result)
    return results


def _try_process_single_claim(claim_id: str) -> SingleExecutionResult:
    """Try to process a single claim. Returns SingleExecutionResult."""
    try:
        return _process_single_claim(claim_id)
    except Exception as e:
        error_msg = f"Error processing claim {claim_id}: {str(e)}"
        logger.error(error_msg)
        return SingleExecutionResult(claim_id=claim_id, status=SingleStatus.FAILED, error_msg=error_msg)


def _process_single_claim(claim_id: str) -> SingleExecutionResult:
    """Process a single claim with its executions. Returns SingleExecutionResult."""
    claim_executions = crud.get_all_claim_executions_by_claim(assistant_table, claim_id)

    has_processing_execution = any(exec.status == ClaimExecutionStatus.PROCESSING for exec in claim_executions)
    if has_processing_execution:
        logger.info(f"Claim {claim_id} already has a PROCESSING execution, skipping")
        return SingleExecutionResult(claim_id=claim_id, status=SingleStatus.SKIPPED)

    # Get the ordered executions (latest first, but don't delete duplicates yet)
    ordered_executions = sorted(claim_executions, key=lambda x: x.timestamp, reverse=True)
    latest_execution, *duplicate_executions = ordered_executions
    logger.info(f"Found {len(duplicate_executions)} duplicate executions for claim {claim_id}")

    # Start processing the latest execution
    started = _start_step_function_execution(latest_execution)
    if started:
        # Status will be updated in the step function once started
        # Delete duplicate executions
        for execution in duplicate_executions:
            crud.delete_claim_execution(
                table=assistant_table,
                claim_id=claim_id,
                execution_id=execution.execution_id,
            )

        return SingleExecutionResult(claim_id=claim_id, status=SingleStatus.PROCESSED)
    else:
        error_msg = f"Failed to start step function execution for claim {claim_id}"
        logger.error(error_msg)
        return SingleExecutionResult(claim_id=claim_id, status=SingleStatus.FAILED, error_msg=error_msg)


def _start_step_function_execution(claim_execution: ClaimExecutionOut) -> bool:
    """Start step function execution."""
    response = sfn_client.start_execution(
        name=claim_execution.execution_id,
        stateMachineArn=cfg.external_services.CHAT_WORKER_STT_MCH_ARN,
        input=claim_execution.input.model_dump_json(exclude_none=True),
    )

    if response.get("executionArn"):
        logger.info(f"Successfully started execution for claim {claim_execution.claim_id}: {response['executionArn']}")
        return True
    else:
        logger.error(f"Failed to start execution for claim {claim_execution.claim_id}")
        return False


# Alert functions
def _send_job_failure_alert(error_msg: str, event: Dict) -> None:
    """Send alert for job failure."""
    try:
        msg_dict = {
            "message": "Claim Execution Job Failed",
            "service": "claim_execution_job",
            "error": flatten_multiline_text(error_msg),
            "event": json.dumps(event),
        }
        send_error_alert(msg_dict)
    except Exception as e:
        logger.error(f"Failed to send job failure alert: {str(e)}")


if __name__ == "__main__":
    event = {}
    context = {}
    handler(event, context)
