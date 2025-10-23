"""Core business logic for agent task execution job."""

import uuid
from collections import defaultdict
from datetime import timedelta
from typing import Dict, List, Tuple

import boto3

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import LaasAgentTaskExecutionJobRuntimeConfig, LaasAgentTaskExecutionStageConfig, cfg
from lexter_copilot.core.settings import PROJ_DIR
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.llm_load_balancer.schemas import Message
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.jobs.laas_agent_task_execution.schemas import TaskExecutionCandidate, TaskExecutionJobStats
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.memory.pieces.tasks import TasksMemoryPiece
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.schemas.whatsapp import LaasWhatsappInternalAgentInput
from lexter_copilot.services.data_lake import DataLakeClient
from lexter_copilot.services.data_lake.helpers import get_environment_specific_query

QUERIES_DIR = PROJ_DIR / "lexter_copilot/jobs/laas_agent_task_execution/queries"

# Initialize step functions client
sfn_client = boto3.client("stepfunctions")


def process_task_execution_candidates() -> TaskExecutionJobStats:
    """Process claims that are candidates for agent task execution."""
    logger.info("Processing agent task execution candidates")

    if not cfg.jobs.laas_agent_task_execution.enabled:
        logger.info("Agent task execution is disabled")
        return TaskExecutionJobStats()

    runtime_config = cfg.jobs.laas_agent_task_execution.runtime_config

    candidates = get_task_execution_candidates(runtime_config)
    if not candidates:
        logger.info("No task execution candidates found")
        return TaskExecutionJobStats()

    validated_claims, behavior_filtered_count = validate_task_execution_candidates(candidates, runtime_config)
    if not validated_claims:
        logger.info(f"No eligible claims found after validation (from {len(candidates)} candidates)")
        return TaskExecutionJobStats(total_candidates=len(candidates), behavior_filtered=behavior_filtered_count)

    execution_stats = process_agent_executions(validated_claims, runtime_config)

    return TaskExecutionJobStats(
        total_candidates=len(candidates),
        validated_candidates=len(validated_claims),
        behavior_filtered=behavior_filtered_count,
        successful_executions=execution_stats.successful_executions,
        failed_executions=execution_stats.failed_executions,
    )


def get_task_execution_candidates(runtime_config: LaasAgentTaskExecutionJobRuntimeConfig) -> List[TaskExecutionCandidate]:
    """Get task execution candidates from data lake."""
    client = DataLakeClient()
    query_path = get_environment_specific_query(QUERIES_DIR, "task_execution_candidates")

    if not query_path:
        logger.error("Task execution candidates query file not found")
        return []

    # Calculate minimum message threshold to be most permissive in the SQL filter
    min_message_threshold_hours = get_minimum_message_threshold_hours(runtime_config)

    # Build query parameters - including message threshold for SQL filtering
    query_params = {
        "QUERY_LIMIT": runtime_config.query_limit,
        "MESSAGE_THRESHOLD_HOURS": min_message_threshold_hours,
    }

    logger.info(f"Executing task execution candidates query: {query_path} with params: {query_params}")
    df = client.execute_query(query_path, params=query_params, should_print_query=True)

    if df.empty:
        logger.info("No task execution candidates found in data lake")
        return []

    # Convert DataFrame to list of TaskExecutionCandidate objects
    candidates = [TaskExecutionCandidate(**row.to_dict()) for _, row in df.iterrows()]

    logger.info(f"Found {len(candidates)} task execution candidates")

    claim_id = "686dded86e3948a35b475de4"
    [c for c in candidates if c.claim_id == claim_id]
    return candidates


def validate_task_execution_candidates(
    candidates: List[TaskExecutionCandidate],
    runtime_config: LaasAgentTaskExecutionJobRuntimeConfig,
) -> Tuple[List[Claim], int]:
    """Validate task execution candidates via LAAS API and message analysis."""
    logger.info(f"Validating {len(candidates)} task execution candidates")

    validated_claims = []
    behavior_filtered_count = 0
    candidates_by_partner = group_candidates_by_partner(candidates)

    # partner_id, partner_candidates = next(iter(candidates_by_partner.items()))
    for partner_id, partner_candidates in candidates_by_partner.items():
        try:
            partner_validated, partner_behavior_filtered_count = validate_partner_task_execution_candidates(
                partner_id, partner_candidates, runtime_config
            )
            validated_claims.extend(partner_validated)
            behavior_filtered_count += partner_behavior_filtered_count
            logger.info(f"Partner {partner_id}: {len(partner_validated)}/{len(partner_candidates)} eligible claims")

        except Exception as e:
            logger.error(f"Error validating candidates for partner {partner_id}: {str(e)}")

    logger.info(f"Validation completed: {len(validated_claims)}/{len(candidates)} claims eligible, {behavior_filtered_count} behavior filtered")
    return validated_claims, behavior_filtered_count


def group_candidates_by_partner(candidates: List[TaskExecutionCandidate]) -> Dict[str, List[TaskExecutionCandidate]]:
    """Group candidates by partner ID."""
    grouped = defaultdict(list)
    for candidate in candidates:
        grouped[candidate.partner_id].append(candidate)
    return grouped


def validate_partner_task_execution_candidates(
    partner_id: str,
    partner_candidates: List[TaskExecutionCandidate],
    runtime_config: LaasAgentTaskExecutionJobRuntimeConfig,
) -> Tuple[List[Claim], int]:
    """Validate task execution candidates for a specific partner."""
    logger.info(f"Validating {len(partner_candidates)} task execution candidates for partner {partner_id}")

    eligible_claims = []
    behavior_filtered_count = 0

    # candidate = partner_candidates[0]
    for candidate in partner_candidates:
        try:
            stage_config = runtime_config.stage_configs.get(candidate.stage, runtime_config.default_config)

            claim = laas_client.get_claim(candidate.claim_id)
            if not is_claim_eligible_for_task_execution(claim, candidate):
                logger.debug(f"Claim {claim.id} not eligible for task execution")
                continue

            # Perform message analysis using LaasMessagesMemoryPiece
            message_analysis_result = analyze_claim_messages(claim, stage_config)

            if not message_analysis_result["eligible"]:
                logger.debug(f"Claim {claim.id}: Message analysis failed - {message_analysis_result['reason']}")
                behavior_filtered_count += 1
                continue

            eligible_claims.append(claim)
            logger.debug(f"Claim {claim.id} eligible for task execution")

        except Exception as e:
            logger.error(f"Error processing claim {candidate.claim_id}: {e}")
            continue

    logger.info(f"Partner {partner_id}: {len(eligible_claims)} eligible claims from {len(partner_candidates)} candidates")
    return eligible_claims, behavior_filtered_count


def analyze_claim_messages(
    claim: Claim,
    stage_config: LaasAgentTaskExecutionStageConfig,
) -> Dict:
    """Analyze claim messages to determine eligibility and prevent inconvenient messaging."""
    try:
        # Initialize LaasMessagesMemoryPiece for message analysis
        messages_memory = LaasMessagesMemoryPiece(
            partner_id=claim.partner_id,
            claim_id=claim.id,
        )

        # Load messages
        messages_memory.load()

        # Check if there are any messages
        if not messages_memory.laas_messages:
            return {"eligible": False, "reason": "No messages found", "analysis_data": {}}

        # 1. Check message threshold (time since last message)
        time_since_last = messages_memory.time_since_last_message

        if not time_since_last or time_since_last < timedelta(hours=stage_config.message_threshold_hours):
            hours_since = time_since_last.total_seconds() / 3600 if time_since_last else 0
            return {
                "eligible": False,
                "reason": f"Message threshold not met ({hours_since:.1f}h < {stage_config.message_threshold_hours}h)",
                "analysis_data": {},
            }

        # 2. Consecutive message behavior analysis (if enabled)
        if stage_config.message_analysis_enabled:
            consecutive_analysis = messages_memory.get_consecutive_message_groups_analysis(
                group_threshold_minutes=stage_config.group_threshold_minutes
            )

            # Only analyze if we're about to send a reinforcement message (office sent last messages)
            if messages_memory.is_reinforcement_message:
                severity_score = consecutive_analysis.severity_score

                analysis_data = {
                    "severity_score": severity_score,
                    "high_severity": severity_score > stage_config.max_severity_score,
                    "consecutive_count": consecutive_analysis.total_messages,
                    "total_groups": consecutive_analysis.total_groups,
                    "message_density": consecutive_analysis.message_density,  # Keep for logging/debugging
                    "is_reinforcement": True,
                }

                # Check severity threshold (primary filter)
                if severity_score > stage_config.max_severity_score:
                    return {
                        "eligible": False,
                        "reason": f"High severity score: {severity_score:.1f} > {stage_config.max_severity_score}",
                        "analysis_data": {**analysis_data, "cooldown_applied": True},
                    }

                return {"eligible": True, "reason": "Severity analysis passed", "analysis_data": analysis_data}
            else:
                # User sent last message, safe to proceed
                return {
                    "eligible": True,
                    "reason": "User sent last message",
                    "analysis_data": {
                        "severity_score": consecutive_analysis.severity_score,
                        "is_reinforcement": False,
                    },
                }

        # All checks passed
        return {"eligible": True, "reason": "All message criteria met", "analysis_data": {}}

    except Exception as e:
        logger.error(f"Error analyzing messages for claim {claim.id}: {str(e)}")
        return {"eligible": False, "reason": f"Message analysis error: {str(e)}", "analysis_data": {}}


def is_claim_eligible_for_task_execution(
    claim: Claim,
    candidate: TaskExecutionCandidate,
) -> bool:
    """Check if claim meets basic eligibility criteria for task execution (non-message related)."""
    # Verify claim is still active
    if claim.status.value != "ACTIVE" or claim.stage.value == "ABANDONED":
        logger.debug(f"Claim {claim.id}: Not active or abandoned")
        return False

    # Verify AI is enabled
    if not claim.ai_enabled:
        logger.debug(f"Claim {claim.id}: AI not enabled")
        return False

    # Additional validation: verify overdue tasks count is still positive
    if candidate.overdue_tasks_count <= 0:
        logger.debug(f"Claim {claim.id}: No overdue tasks")
        return False

    # Real-time validation: verify claim still has overdue tasks using TasksMemoryPiece
    try:
        tasks_memory = TasksMemoryPiece(partner_id=claim.partner_id, claim_id=claim.id)
        tasks_memory.load()

        current_overdue_tasks = tasks_memory.get_overdue_tasks()
        if not current_overdue_tasks:
            logger.debug(f"Claim {claim.id}: No overdue tasks found in real-time check")
            return False

        logger.debug(f"Claim {claim.id}: Real-time check confirmed {len(current_overdue_tasks)} overdue tasks")

    except Exception as e:
        logger.warning(f"Claim {claim.id}: Error during real-time task validation: {e}. Proceeding with data lake count.")
        # Fall back to data lake count if real-time check fails

    logger.debug(f"Claim {claim.id}: Meets basic eligibility criteria (overdue tasks: {candidate.overdue_tasks_count})")
    return True


def process_agent_executions(
    validated_claims: List[Claim],
    runtime_config: LaasAgentTaskExecutionJobRuntimeConfig,
) -> TaskExecutionJobStats:
    """Process agent executions for validated claims."""
    logger.info(f"Processing agent executions for {len(validated_claims)} claims")

    successful_executions = 0
    failed_executions = 0

    for claim in validated_claims:
        try:
            success = start_whatsapp_execution(claim)
            if success:
                successful_executions += 1
                logger.info(f"Successfully started execution for claim {claim.id}")
            else:
                failed_executions += 1
                logger.error(f"Failed to start execution for claim {claim.id}")

        except Exception as e:
            failed_executions += 1
            logger.error(f"Error starting execution for claim {claim.id}: {str(e)}")

    logger.info(f"Agent execution processing completed: {successful_executions} successful, {failed_executions} failed")

    # Send Slack notification if enabled
    if successful_executions > 0 or failed_executions > 0:
        send_execution_slack_notification(successful_executions, failed_executions, validated_claims, runtime_config)

    return TaskExecutionJobStats(
        successful_executions=successful_executions,
        failed_executions=failed_executions,
    )


def start_whatsapp_execution(claim: Claim) -> bool:
    """Start WhatsApp execution for a claim using step function."""
    try:
        # Create process skill input
        agent_input = _prepare_agent_input_from_claim(claim)
        process_input = _create_process_skill_input(agent_input, claim.partner_id)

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


def _prepare_agent_input_from_claim(claim: Claim) -> LaasWhatsappInternalAgentInput:
    """Prepare agent input from claim data."""
    # Mensagem única instruindo sobre tarefa vencida identificada
    additional_messages = [
        Message(
            role="system", content="Foi identificada uma tarefa vencida neste caso. Considere essa informação ao elaborar a mensagem para o usuário."
        ),
    ]

    return LaasWhatsappInternalAgentInput(
        claim_id=claim.id,
        additional_messages=additional_messages,
    )


def _create_process_skill_input(agent_input: LaasWhatsappInternalAgentInput, partner_id: str) -> ProcessSkillInput:
    """Create process skill input for step function execution."""
    execution_id = prepare_execution_id()

    return ProcessSkillInput(
        skill_id="laas_whatsapp_chat",
        payload=agent_input.model_dump(exclude_none=True),
        execution_id=execution_id,
        header_args={
            "x-partner-id": partner_id,
            "x-claim-id": agent_input.claim_id,
            "x-lexter-origin": "agent-task-execution",
            "x-source": "laas-agent-task-execution-job",
            "x-request-id": execution_id,
        },
    )


def send_execution_slack_notification(
    successful_executions: int,
    failed_executions: int,
    validated_claims: List[Claim],
    runtime_config: LaasAgentTaskExecutionJobRuntimeConfig,
) -> None:
    """Send Slack notification about task execution results."""
    try:
        # Determine channel
        channel_name = runtime_config.slack_channel_override or cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME

        # Build message
        total_executions = successful_executions + failed_executions
        title = "🤖 Execução Automática de Agente - Tarefas Vencidas"

        # Group claims by partner for better readability
        claims_by_partner = defaultdict(list)
        for claim in validated_claims:
            claims_by_partner[claim.partner_id].append(claim)

        # Build consolidated statistics field
        stats_text = f"📊 {total_executions} execuções ({successful_executions} sucessos, {failed_executions} falhas) • {len(claims_by_partner)} parceiro{'s' if len(claims_by_partner) != 1 else ''} afetado{'s' if len(claims_by_partner) != 1 else ''}"

        fields = [
            SlackField(title="Estatísticas", value=stats_text, short=False),
        ]

        # Add partner breakdown with names
        partner_text = ""
        for partner_id, partner_claims in claims_by_partner.items():
            # Get partner name
            partner_name = laas_client.try_get_partner_name(partner_id)
            partner_display = f"`{partner_name}`" if partner_name != "Unknown" else f"`Parceiro {partner_id}`"

            partner_text += f"\n{partner_display}: {len(partner_claims)} claims"
            for claim in partner_claims[:3]:  # Show max 3 claims per partner
                requester_name = claim.requester.name if claim.requester.name else "Nome não disponível"
                partner_text += f"\n  • <{urls.claim(claim.id)}|{requester_name}>"
            if len(partner_claims) > 3:
                partner_text += f"\n  • ... e mais {len(partner_claims) - 3} claims"

        if partner_text:
            fields.append(SlackField(title="Claims Processados", value=partner_text.strip(), short=False))

        # Create attachment (without title to avoid duplication)
        color_name = "green" if failed_executions == 0 else "yellow"
        attachment = SlackAttachment(
            fallback=title,
            color_name=color_name,
            fields=fields,
        )

        # Send message
        message = SlackMessage(
            text=title,
            attachments=[attachment],
        )

        send_slack_message(message, channel_name)
        logger.info(f"Sent task execution notification to Slack channel: {channel_name}")

    except Exception as e:
        logger.error(f"Failed to send Slack notification: {str(e)}")


def get_minimum_message_threshold_hours(runtime_config: LaasAgentTaskExecutionJobRuntimeConfig) -> int:
    """Calculate the minimum message_threshold_hours across all stage configurations.

    To be most permissive in the SQL query, we use the smallest threshold value
    so that more claims can pass through the initial filter.
    """
    thresholds = [runtime_config.default_config.message_threshold_hours]

    if runtime_config.stage_configs:
        for stage_config in runtime_config.stage_configs.values():
            thresholds.append(stage_config.message_threshold_hours)

    min_threshold = min(thresholds)
    logger.debug(f"Calculated minimum message threshold: {min_threshold}h from thresholds: {thresholds}")
    return min_threshold


def prepare_execution_id() -> str:
    """Prepare execution ID for step function"""
    return uuid.uuid4().hex


if __name__ == "__main__":
    process_task_execution_candidates()
