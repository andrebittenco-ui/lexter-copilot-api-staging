import json
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import boto3

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import PROJ_DIR
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import SenderType
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.jobs.laas_unanswered_claims_monitoring.schemas import AgentInput, DataLakeClaimCandidate
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.services.data_lake import DataLakeClient
from lexter_copilot.services.data_lake.helpers import get_environment_specific_query
from lexter_copilot.services.partner_configs.crud import get_partner_config

sfn_client = boto3.client("stepfunctions")
QUERIES_DIR = PROJ_DIR / "lexter_copilot/jobs/laas_unanswered_claims_monitoring/queries"


def handler(event: Dict, context: Dict) -> Dict:
    """Lambda handler with hybrid approach: data lake + API validation."""
    logger.info("Starting unanswered claims monitoring job with hybrid approach")

    # Track overall performance
    job_start_time = time.time()
    performance_metrics = {}

    try:
        # 1. Query data lake for candidate claims
        logger.info("Step 1: Querying data lake for candidate claims")
        data_lake_start = time.time()

        candidate_claims = get_candidate_claims()

        data_lake_time = time.time() - data_lake_start
        performance_metrics["data_lake_query_time"] = f"{data_lake_time:.2f}s"

        if not candidate_claims:
            logger.info("No candidate claims found in data lake")
            return {
                "statusCode": 200,
                "body": json.dumps(
                    {
                        "message": "No candidate claims found",
                        "performance": performance_metrics,
                        "stats": {
                            "total_candidate_claims": 0,
                            "validated_claims": 0,
                            "eligible_claims": 0,
                            "successful_executions": 0,
                            "failed_executions": 0,
                        },
                    }
                ),
            }

        # 2. Validate candidates via API
        logger.info(f"Step 2: Validating {len(candidate_claims)} candidate claims via API")
        validation_start = time.time()

        validated_claims = validate_candidates_via_api(candidate_claims)

        validation_time = time.time() - validation_start
        performance_metrics["api_validation_time"] = f"{validation_time:.2f}s"

        if not validated_claims:
            logger.info(f"No eligible claims found after validation (from {len(candidate_claims)} candidates)")
            return {
                "statusCode": 200,
                "body": json.dumps(
                    {
                        "message": "No eligible claims found after validation",
                        "performance": performance_metrics,
                        "stats": {
                            "total_candidate_claims": len(candidate_claims),
                            "validated_claims": 0,
                            "eligible_claims": 0,
                            "successful_executions": 0,
                            "failed_executions": 0,
                            "validation_rate": "0%",
                        },
                    }
                ),
            }

        # 3. Process validated claims
        logger.info(f"Step 3: Processing {len(validated_claims)} validated claims")
        processing_start = time.time()

        stats = process_validated_claims(validated_claims)

        processing_time = time.time() - processing_start
        performance_metrics["processing_time"] = f"{processing_time:.2f}s"

        # Calculate final metrics
        total_time = time.time() - job_start_time
        performance_metrics["total_execution_time"] = f"{total_time:.2f}s"

        validation_rate = (len(validated_claims) / len(candidate_claims)) * 100
        eligibility_rate = (stats["eligible_claims"] / len(candidate_claims)) * 100

        final_stats = {
            "total_candidate_claims": len(candidate_claims),
            "validated_claims": len(validated_claims),
            "eligible_claims": stats["eligible_claims"],
            "successful_executions": stats["successful_executions"],
            "failed_executions": stats["failed_executions"],
            "validation_rate": f"{validation_rate:.1f}%",
            "eligibility_rate": f"{eligibility_rate:.1f}%",
        }

        logger.info(f"Unanswered claims monitoring job completed successfully with stats: {final_stats}")

        return {
            "statusCode": 200,
            "body": json.dumps(
                {"message": "Unanswered claims monitoring completed successfully", "performance": performance_metrics, "stats": final_stats}
            ),
        }

    except Exception as e:
        total_time = time.time() - job_start_time
        performance_metrics["total_execution_time"] = f"{total_time:.2f}s"

        logger.error(f"Error in unanswered claims monitoring job: {str(e)}")
        return {"statusCode": 500, "body": json.dumps({"message": "Job failed", "error": str(e), "performance": performance_metrics})}


def get_candidate_claims() -> List[DataLakeClaimCandidate]:
    """Get candidate claims from data lake using the generic service."""
    client = DataLakeClient()
    query_path = get_environment_specific_query(QUERIES_DIR, "unanswered_claims")

    if not query_path:
        logger.error("Query file not found")
        return []

    # Get job configuration parameters
    job_config = cfg.jobs.laas_unanswered_claims_monitoring if cfg.jobs else None
    if not job_config:
        logger.error("Job configuration not found")
        return []

    # Prepare custom parameters for the query
    query_params = {
        "MIN_HOURS_SINCE_LAST_CONTACT": job_config.min_hours_since_last_contact or 2,
        "MAX_DAYS_SINCE_LAST_CONTACT": job_config.max_days_since_last_contact or 7,
        "QUERY_LIMIT": job_config.query_limit or 1000,
    }

    logger.info(f"Executing data lake query: {query_path} with params: {query_params}")
    df = client.execute_query(query_path, params=query_params)

    if df.empty:
        logger.info("No candidate claims found in data lake")
        return []

    # Convert DataFrame to list of DataLakeClaimCandidate objects
    candidates = [DataLakeClaimCandidate(**row.to_dict()) for _, row in df.iterrows()]

    logger.info(f"Found {len(candidates)} candidate claims")
    return candidates


def validate_candidates_via_api(candidate_claims: List[DataLakeClaimCandidate]) -> List[Claim]:
    """Validate candidate claims via LAAS API to confirm eligibility."""
    logger.info(f"Validating {len(candidate_claims)} candidate claims via API")

    validated_claims = []

    # Group candidates by partner for efficient API calls
    candidates_by_partner = group_by_partner(candidate_claims)

    for partner_id, partner_claim_candidates in candidates_by_partner.items():
        logger.info(f"Validating {len(partner_claim_candidates)} claims for partner {partner_id}")

        try:
            partner_validated = validate_partner_claims(partner_id, partner_claim_candidates)
            validated_claims.extend(partner_validated)

            logger.info(f"Partner {partner_id}: {len(partner_validated)} eligible claims from {len(partner_claim_candidates)} candidates")

        except Exception as e:
            logger.error(f"Error validating claims for partner {partner_id}: {str(e)}")
            continue

    logger.info(f"API validation completed: {len(validated_claims)} claims eligible from {len(candidate_claims)} candidates")
    return validated_claims


def group_by_partner(candidates: List[DataLakeClaimCandidate]) -> Dict[str, List[DataLakeClaimCandidate]]:
    """Group candidate claims by partner ID."""
    grouped = defaultdict(list)
    for candidate in candidates:
        grouped[candidate.partner_id].append(candidate)
    return dict(grouped)


def validate_partner_claims(partner_id: str, partner_claim_candidates: List[DataLakeClaimCandidate]) -> List[Claim]:
    """Validate claims for a specific partner via individual API calls."""
    logger.info(f"Validating {len(partner_claim_candidates)} claims for partner {partner_id}")

    eligible_claims = []

    for candidate in partner_claim_candidates:
        try:
            # Fetch individual claim - more efficient than bulk operations
            claim = laas_client.get_claim(candidate.claim_id)

            # Validate claim meets all criteria
            if is_claim_eligible(claim):
                eligible_claims.append(claim)
                logger.debug(f"Claim {claim.id} eligible for processing")
            else:
                logger.debug(f"Claim {claim.id} not eligible")

        except Exception as e:
            logger.error(f"Error fetching claim {candidate.claim_id}: {e}")
            continue

    logger.info(f"Partner {partner_id}: {len(eligible_claims)} eligible claims from {len(partner_claim_candidates)} candidates")
    return eligible_claims


def is_claim_eligible(claim: Claim) -> bool:
    """Check if claim meets all eligibility criteria."""
    # Verify AI is enabled
    if not claim.ai_enabled:
        logger.debug(f"Claim {claim.id}: AI not enabled")
        return False

    # Check if last message exists and is from applicant
    if not (claim.last_message and claim.last_message.sender == SenderType.APPLICANT):
        logger.debug(f"Claim {claim.id}: Last message not from applicant")
        return False

    # Verify message is older than 2 hours
    two_hours_ago = datetime.now() - timedelta(hours=2)
    if claim.last_message.timestamp >= int(two_hours_ago.timestamp() * 1000):
        logger.debug(f"Claim {claim.id}: Last message too recent")
        return False

    logger.debug(f"Claim {claim.id}: Eligible for processing")
    return True


def send_claims_processing_notification(validated_claims: List[Claim]) -> None:
    """Envia notificação Slack sobre claims sem resposta sendo processados."""
    if not validated_claims:
        return

    try:
        # Group claims by partner for better organization
        claims_by_partner = defaultdict(list)
        for claim in validated_claims:
            claims_by_partner[claim.partner_id].append(claim)

        # Create claim list for the message
        claim_details = []
        for partner_id, partner_claims in claims_by_partner.items():
            # Get partner name
            partner_name = laas_client.try_get_partner_name(partner_id)
            partner_display = f"`{partner_name}`" if partner_name != "Unknown" else f"`Parceiro {partner_id}`"

            claim_details.append(f"{partner_display}: {len(partner_claims)} claims")

            # Create claim links with requester names
            claim_links = []
            for claim in partner_claims[:5]:  # Show first 5 claims
                requester_name = claim.requester.name if claim.requester.name else "Nome não disponível"
                claim_url = urls.claim(claim.id)
                claim_links.append(f"  • <{claim_url}|{requester_name}>")

            claim_details.extend(claim_links)

            if len(partner_claims) > 5:
                claim_details.append(f"  • ...e mais {len(partner_claims) - 5} claims")

        # Create Slack message
        message = SlackMessage(
            text="🤖 Detecção de Claims sem Resposta - Processamento Iniciado",
            attachments=[
                SlackAttachment(
                    color_name="yellow",
                    fallback="🤖 Detecção de Claims sem Resposta - Processamento Iniciado",
                    fields=[
                        SlackField(title="Total de Claims", value=str(len(validated_claims)), short=True),
                        SlackField(title="Parceiros Afetados", value=str(len(claims_by_partner)), short=True),
                        SlackField(title="Ação Tomada", value="```Agentes WhatsApp iniciados para resposta automática```", short=True),
                        SlackField(title="Claims por Parceiro", value="\n".join(claim_details), short=False),
                    ],
                    footer="Job de Monitoramento de Claims sem Resposta • Sistema de Resposta Automática",
                )
            ],
        )

        # Send to alerts channel
        success = send_slack_message(message, channel=cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME)
        if success:
            logger.info(f"Notificação Slack enviada com sucesso para {len(validated_claims)} claims")
        else:
            logger.error("Falha ao enviar notificação Slack")

    except Exception as e:
        logger.error(f"Erro ao enviar notificação Slack: {str(e)}")


def process_validated_claims(validated_claims: List[Claim]) -> Dict:
    """Process validated claims by starting WhatsApp executions."""

    # Send Slack notification about claims being processed
    send_claims_processing_notification(validated_claims)

    stats = {
        "eligible_claims": len(validated_claims),
        "successful_executions": 0,
        "failed_executions": 0,
    }

    for claim in validated_claims:
        logger.info(f"Processing eligible claim: {claim.id}")

        try:
            started = start_whatsapp_execution(claim)
            if started:
                stats["successful_executions"] += 1
            else:
                stats["failed_executions"] += 1

        except Exception as e:
            logger.error(f"Error processing claim {claim.id}: {str(e)}")
            stats["failed_executions"] += 1

    return stats


def start_whatsapp_execution(claim: Claim) -> bool:
    """Start WhatsApp execution for a claim using step function."""
    try:
        # Calculate hours without response
        hours_without_response = (int(datetime.now().timestamp() * 1000) - (claim.last_message.timestamp if claim.last_message else 0)) // (
            1000 * 60 * 60
        )

        # Create process skill input
        agent_input = _prepare_agent_input_from_claim(claim, hours_without_response)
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


def _prepare_agent_input_from_claim(claim: Claim, hours_without_response: int) -> AgentInput:
    """Prepares input for unanswered claims monitoring process."""
    return AgentInput(
        partner_id=claim.partner_id,
        claim_id=claim.id,
        last_message_timestamp=claim.last_message.timestamp if claim.last_message else 0,
        hours_without_response=hours_without_response,
    )


def _create_process_skill_input(
    agent_input: AgentInput,
    execution_id: Optional[str] = None,
) -> ProcessSkillInput:
    """Creates a ProcessSkillInput from an AgentInput."""
    execution_id = execution_id or str(uuid.uuid4())

    # Get partner config for company name
    partner_config = get_partner_config(agent_input.partner_id)
    company_name = partner_config.name if partner_config else "Unknown"

    process_input = ProcessSkillInput(
        execution_id=execution_id,
        skill_id="laas_whatsapp_chat",
        payload=agent_input.model_dump(),
        header_args=HeaderArgs.model_validate(
            {
                "x-partner-id": agent_input.partner_id,
                "x-claim-id": agent_input.claim_id,
                "x-company-name": company_name,
                "x-lexter-origin": "unanswered-claims-monitoring",
                "x-session-id": agent_input.claim_id,  # Using claim_id as session_id
                "x-request-id": execution_id,
                "x-platform": "whatsapp",
                "x-company-product": "LAAS",
                "x-device": "system",
                "x-source": "unanswered-claims-monitoring-job",
            }
        ),
    )

    return process_input


if __name__ == "__main__":
    event = {}
    context = {}
    handler(event, context)
