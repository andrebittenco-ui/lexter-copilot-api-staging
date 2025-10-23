import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import boto3

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, ClaimStage
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.jobs.laas_fup_administrative_case_proceedings.schemas import AgentInput
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput

sfn_client = boto3.client("stepfunctions")


def handler(event: Dict, context: Dict) -> Dict:
    """Lambda handler for follow-up on administrative case proceedings."""
    logger.info("Starting follow-up job for administrative case proceedings")

    try:
        # Check if feature flag is enabled
        if not get_feature_flag_bool(feature_flags.FUP_ADMINISTRATIVE_CASE_PROCEEDINGS):
            logger.info("Feature flag FUP_ADMINISTRATIVE_CASE_PROCEEDINGS is disabled, skipping job")
            return {
                "statusCode": 200,
                "body": json.dumps(
                    {"message": "Job skipped - feature flag disabled", "feature_flag": feature_flags.FUP_ADMINISTRATIVE_CASE_PROCEEDINGS}
                ),
            }

        # Get eligible claims
        partner_id = event.get("partner_id") or cfg.DEFAULT_PARTNER_ID
        eligible_claims = get_eligible_claims(partner_id)

        if not eligible_claims:
            logger.info("No eligible claims found")
            return {
                "statusCode": 200,
                "body": json.dumps(
                    {"message": "No eligible claims found", "stats": {"total_claims": 0, "successful_executions": 0, "failed_executions": 0}}
                ),
            }

        # Process eligible claims inline
        stats = {"total_claims": len(eligible_claims), "successful_executions": 0, "failed_executions": 0}

        for claim in eligible_claims:
            logger.info(f"Processing valid claim: {claim.id}")

            started = start_whatsapp_execution(claim)
            if started:
                stats["successful_executions"] += 1
            else:
                stats["failed_executions"] += 1

        logger.info(f"Job completed with stats: {stats}")

        return {"statusCode": 200, "body": json.dumps({"message": "Follow-up job completed successfully", "stats": stats})}

    except Exception as e:
        logger.error(f"Error in follow-up job: {str(e)}")
        return {"statusCode": 500, "body": json.dumps({"message": "Job failed", "error": str(e)})}


def get_eligible_claims(partner_id: str) -> List[Claim]:
    """Get claims eligible for follow-up on administrative case proceedings."""
    logger.info("Fetching claims in EM_INSTRUCAO_CASO_ADMINISTRATIVO stage")

    # Get claims in the specific stage with AI mode
    claims = laas_client.get_claims(
        partner_id=partner_id,
        stage=ClaimStage.IN_ADMINISTRATIVE_PROCESS,
        ai_enabled=True,
        limit="100",
    )

    logger.info(f"Found {len(claims)} claims IN_ADMINISTRATIVE_PROCESS stage")
    # Convert cutoff time to milliseconds timestamp (Unix timestamp * 1000)
    cutoff_time = int((datetime.now() - timedelta(hours=24)).timestamp() * 1000)

    eligible_claims = []
    for claim in claims:
        # Check if claim meets basic criteria
        if not (claim.last_message and claim.last_message.agent_name == "Ask Docs to Client" and claim.last_message.timestamp < cutoff_time):
            continue

        logger.info(f"Claim {claim.id} has last message from Ask Docs to Client agent at {claim.last_message.timestamp}")
        messages, _ = laas_client.get_messages(claim.id, limit=10)

        if len(messages) < 2:
            # Only 1 message, skip
            continue

        # Check if any of the last 2 messages were from user
        has_user_message = any(msg.role == "user" for msg in messages[-2:])

        if has_user_message:
            eligible_claims.append(claim)

    logger.info(f"Found {len(eligible_claims)} eligible claims with legal_matter_type")
    return eligible_claims


def start_whatsapp_execution(claim: Claim) -> bool:
    """Start WhatsApp execution for a claim using step function."""
    try:
        # Create process skill input
        agent_input = _prepare_agent_input_from_claim(claim)
        process_input = _create_process_skill_input(agent_input)
        logger.info(f"Starting execution for claim {claim.id} with execution_id: {process_input.execution_id}")

        # Start step function execution
        response = sfn_client.start_execution(
            name=process_input.execution_id,
            stateMachineArn=cfg.external_services.CHAT_WORKER_STT_MCH_ARN,
            input=process_input.model_dump_json(exclude_none=True),
        )

        if response.get("executionArn"):
            logger.info(f"Successfully started execution for claim {claim.id}: {response['executionArn']}")
            return True
        else:
            logger.error(f"Failed to start execution for claim {claim.id}: {response}")
            return False

    except Exception as e:
        logger.error(f"Error starting execution for claim {claim.id}: {str(e)}")
        return False


def _prepare_agent_input_from_claim(claim: dict) -> AgentInput:
    """
    Prepares input for social security classification process
    """
    return AgentInput(
        partner_id=claim["partner_id"],
        claim_id=claim["claim_id"],
    )


def _create_process_skill_input(
    agent_input: AgentInput,
    execution_id: Optional[str] = None,
) -> ProcessSkillInput:
    """Creates a ProcessSkillInput from an AgentInput"""
    execution_id = execution_id or str(uuid.uuid4())

    # Check if we should skip the sleep delay
    skip_sleep = get_feature_flag_bool(feature_flags.SKIP_SLEEP_ENABLE)

    process_input = ProcessSkillInput(
        execution_id=execution_id,
        skill_id="whatsapp_chat",
        payload=agent_input.model_dump(),
        header_args=HeaderArgs(partner_id=agent_input.partner_id, claim_id=agent_input.claim_id, request_id=execution_id),
        initial_wait_seconds=None if skip_sleep else 240,  # 4 minutes delay for Ask Docs to Client follow-up
    )

    return process_input


if __name__ == "__main__":
    event = {}
    context = {}
    handler(event, context)
