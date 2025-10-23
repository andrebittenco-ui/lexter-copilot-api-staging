"""Core business logic for auto abandon claims job."""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import PROJ_DIR
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import SenderType
from lexter_copilot.external_services.laas_core.schemas.users import User
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.jobs.laas_auto_abandon_claims.schemas import (
    AbandonmentCandidate,
    AbandonmentJobConfig,
    AbandonmentJobStats,
    StageAbandonmentConfig,
)
from lexter_copilot.services.data_lake import DataLakeClient
from lexter_copilot.services.data_lake.helpers import get_environment_specific_query

QUERIES_DIR = PROJ_DIR / "lexter_copilot/jobs/laas_auto_abandon_claims/queries"
ABANDONMENT_REASON = "Abandono automático - sem resposta por 5 dias"

# Type aliases
ClaimAssigneePair = Tuple[Claim, Optional[User]]


def get_job_config() -> Optional[AbandonmentJobConfig]:
    """Get and validate job configuration."""
    raw_config = cfg.jobs.laas_auto_abandon_claims if cfg.jobs else None
    if not raw_config:
        logger.error("Auto abandon job configuration not found")
        return None

    # Build stage configs
    stage_configs_raw = getattr(raw_config, "stage_configs", None)
    stage_configs = None
    if stage_configs_raw:
        stage_configs = {}
        for stage_name, stage_config_dict in stage_configs_raw.items():
            stage_configs[stage_name] = StageAbandonmentConfig(**stage_config_dict)

    return AbandonmentJobConfig(
        days_threshold=getattr(raw_config, "days_threshold", 5),
        query_limit=getattr(raw_config, "query_limit", 1000),
        enabled=getattr(raw_config, "enabled", True),
        stage_configs=stage_configs,
        slack_channel_override=getattr(raw_config, "slack_channel_override", None),
        alert_frequency_limit=getattr(raw_config, "alert_frequency_limit", None),
    )


def process_abandonment_candidates() -> AbandonmentJobStats:
    """Process claims that are candidates for abandonment."""
    logger.info("Processing abandonment candidates")

    # Get job config
    job_config = get_job_config()
    if not job_config:
        return AbandonmentJobStats()

    # 1. Get candidates from data lake
    candidates = get_abandonment_candidates(job_config)
    if not candidates:
        logger.info("No abandonment candidates found")
        return AbandonmentJobStats()

    # 2. Validate candidates via API
    validated_claims = validate_abandonment_candidates(candidates, job_config)
    if not validated_claims:
        logger.info(f"No eligible claims found after validation (from {len(candidates)} candidates)")
        return AbandonmentJobStats(total_candidates=len(candidates))

    # 3. Process abandonment
    abandon_stats = process_claim_abandonments(validated_claims, job_config)

    return AbandonmentJobStats(
        total_candidates=len(candidates),
        validated_candidates=len(validated_claims),
        successful_abandonments=abandon_stats.successful_abandonments,
        failed_abandonments=abandon_stats.failed_abandonments,
        threshold_reached_count=abandon_stats.threshold_reached_count,
    )


def get_abandonment_candidates(job_config: AbandonmentJobConfig) -> List[AbandonmentCandidate]:
    """Get abandonment candidates from data lake."""
    client = DataLakeClient()
    query_path = get_environment_specific_query(QUERIES_DIR, "abandonment_candidates")

    if not query_path:
        logger.error("Abandonment candidates query file not found")
        return []

    # Build query parameters with default threshold and only custom thresholds for configured stages
    query_params = {
        "DEFAULT_THRESHOLD": job_config.days_threshold,
        "QUERY_LIMIT": job_config.query_limit,
    }

    # Add custom threshold for SCREENING if configured, otherwise use default
    screening_threshold = job_config.days_threshold
    if job_config.stage_configs and "SCREENING" in job_config.stage_configs:
        screening_threshold = job_config.stage_configs["SCREENING"].threshold

    query_params["SCREENING_THRESHOLD"] = screening_threshold

    logger.info(f"Executing abandonment candidates query: {query_path} with params: {query_params}")
    df = client.execute_query(query_path, params=query_params)

    if df.empty:
        logger.info("No abandonment candidates found in data lake")
        return []

    # Convert DataFrame to list of AbandonmentCandidate objects
    df["last_message_timestamp"] = df["last_message_timestamp"].astype(str)
    candidates = [AbandonmentCandidate(**row.to_dict()) for _, row in df.iterrows()]

    logger.info(f"Found {len(candidates)} abandonment candidates")
    return candidates


def validate_abandonment_candidates(candidates: List[AbandonmentCandidate], job_config: AbandonmentJobConfig) -> List[Claim]:
    """Validate abandonment candidates via LAAS API."""
    logger.info(f"Validating {len(candidates)} abandonment candidates via API")

    validated_claims = []

    # Group candidates by partner for efficient processing
    candidates_by_partner = group_candidates_by_partner(candidates)

    for partner_id, partner_candidates in candidates_by_partner.items():
        logger.info(f"Validating {len(partner_candidates)} candidates for partner {partner_id}")

        try:
            partner_validated = validate_partner_abandonment_candidates(partner_id, partner_candidates, job_config)
            validated_claims.extend(partner_validated)

            logger.info(f"Partner {partner_id}: {len(partner_validated)} eligible claims from {len(partner_candidates)} candidates")

        except Exception as e:
            logger.error(f"Error validating abandonment candidates for partner {partner_id}: {str(e)}")
            continue

    logger.info(f"Abandonment validation completed: {len(validated_claims)} claims eligible from {len(candidates)} candidates")
    return validated_claims


def group_candidates_by_partner(candidates: List[AbandonmentCandidate]) -> Dict[str, List[AbandonmentCandidate]]:
    """Group candidates by partner ID."""
    grouped = defaultdict(list)
    for candidate in candidates:
        grouped[candidate.partner_id].append(candidate)
    return dict(grouped)


def validate_partner_abandonment_candidates(partner_id: str, candidates: List[AbandonmentCandidate], job_config: AbandonmentJobConfig) -> List[Claim]:
    """Validate abandonment candidates for a specific partner."""
    logger.info(f"Validating {len(candidates)} abandonment candidates for partner {partner_id}")

    eligible_claims = []

    for candidate in candidates:
        try:
            # Fetch individual claim
            claim = laas_client.get_claim(candidate.claim_id)

            # Validate claim is still eligible for abandonment
            if is_claim_eligible_for_abandonment(claim, job_config):
                eligible_claims.append(claim)
                logger.debug(f"Claim {claim.id} eligible for abandonment")
            else:
                logger.debug(f"Claim {claim.id} not eligible for abandonment")

        except Exception as e:
            logger.error(f"Error fetching claim {candidate.claim_id}: {e}")
            continue

    logger.info(f"Partner {partner_id}: {len(eligible_claims)} eligible claims from {len(candidates)} candidates")
    return eligible_claims


def has_open_tasks(claim: Claim) -> bool:
    """Check if claim has open tasks."""
    try:
        # Get tasks for the claim
        tasks_response = laas_client.get_tasks(
            claim_id=claim.id, partner_id=claim.partner_id, limit="100"  # Reasonable limit for checking open tasks
        )

        # Check if there are any tasks that are not completed or cancelled
        # TaskStage values: "A fazer", "Em andamento", "Feito", "Cancelada"
        open_tasks = [task for task in tasks_response.data if task.stage not in ["Feito", "Cancelada"]]

        if open_tasks:
            logger.debug(f"Claim {claim.id}: Has {len(open_tasks)} open tasks")
            return True
        else:
            logger.debug(f"Claim {claim.id}: No open tasks found")
            return False

    except Exception as e:
        logger.error(f"Error checking tasks for claim {claim.id}: {e}")
        # If we can't check tasks, assume there are none to be safe
        return False


def is_claim_eligible_for_abandonment(claim: Claim, job_config: AbandonmentJobConfig) -> bool:
    """Check if claim meets all eligibility criteria for abandonment."""
    # Verify claim is still active and not already abandoned
    if claim.status.value != "ACTIVE" or claim.stage.value == "ABANDONED":
        logger.debug(f"Claim {claim.id}: Not active or already abandoned")
        return False

    # Check if last message exists and is from agent (not applicant)
    if not (claim.last_message and claim.last_message.sender in [SenderType.USER, SenderType.AI]):
        logger.debug(f"Claim {claim.id}: Last message not from agent")
        return False

    # Check for open tasks - if there are open tasks, don't abandon
    if has_open_tasks(claim):
        logger.debug(f"Claim {claim.id}: Has open tasks, not eligible for abandonment")
        return False

    # Get threshold for this specific claim's stage (now 5 days for all stages)
    days_threshold = job_config.get_threshold_for_stage(claim.stage.value)

    threshold_time = datetime.now() - timedelta(days=days_threshold)
    if claim.last_message.timestamp >= int(threshold_time.timestamp() * 1000):
        logger.debug(f"Claim {claim.id}: Last message too recent for stage {claim.stage.value} (threshold: {days_threshold} days)")
        return False

    logger.debug(
        f"Claim {claim.id}: Eligible for processing (stage: {claim.stage.value}, threshold: {days_threshold} days, ai_enabled: {claim.ai_enabled})"
    )
    return True


def process_claim_abandonments(validated_claims: List[Claim], job_config: AbandonmentJobConfig) -> AbandonmentJobStats:
    """Process claim abandonments or send alerts based on ai_enabled configuration."""
    logger.info(f"Processing {len(validated_claims)} claims for abandonment")

    stats = AbandonmentJobStats()

    # Group claims by processing logic
    claims_to_abandon = []
    claims_for_alert = []

    for claim in validated_claims:
        if claim.ai_enabled:
            # AI enabled → always abandon
            claims_to_abandon.append(claim)
        else:
            # AI disabled → check stage configuration
            stage_config = job_config.get_stage_config(claim.stage.value)
            if stage_config.abandon_even_with_ai_disabled:
                claims_to_abandon.append(claim)
                logger.info(f"Claim {claim.id} with AI disabled will be abandoned due to stage {claim.stage.value} configuration")
            else:
                claims_for_alert.append(claim)

    # Process claims for alerts (AI disabled and stage doesn't force abandon)
    if claims_for_alert:
        logger.info(f"Sending alerts for {len(claims_for_alert)} claims with AI disabled")
        stats.threshold_reached_count = len(claims_for_alert)
        send_claims_for_alert_notification(claims_for_alert)

    # Process claims for abandonment (AI enabled or stage forces abandon)
    if claims_to_abandon:
        logger.info(f"Processing abandonment for {len(claims_to_abandon)} claims")
        send_abandonment_notification(claims_to_abandon, job_config)

        for claim in claims_to_abandon:
            try:
                logger.info(f"Abandoning claim: {claim.id} (ai_enabled: {claim.ai_enabled}, stage: {claim.stage.value})")

                # Abandon the claim
                abandoned_claim = laas_client.abandon_claim(claim.id, ABANDONMENT_REASON)

                if abandoned_claim and abandoned_claim.stage.value == "ABANDONED":
                    stats.successful_abandonments += 1
                    logger.info(f"Successfully abandoned claim {claim.id}")
                else:
                    stats.failed_abandonments += 1
                    logger.error(f"Failed to abandon claim {claim.id} - stage not updated")

            except Exception as e:
                logger.error(f"Error abandoning claim {claim.id}: {str(e)}")
                stats.failed_abandonments += 1

    logger.info(f"Abandonment processing completed: {stats}")
    return stats


def send_abandonment_notification(claims: List[Claim], job_config: AbandonmentJobConfig) -> None:
    """Send Slack notification about claims being abandoned."""
    if not claims:
        return

    try:
        # Group claims by partner for better organization
        claims_by_partner = defaultdict(list)
        for claim in claims:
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
            text="⚠️ Abandono Automático de Claims - Processamento Iniciado",
            attachments=[
                SlackAttachment(
                    color_name="yellow",
                    fallback="⚠️ Abandono Automático de Claims - Processamento Iniciado",
                    fields=[
                        SlackField(title="Total de Claims", value=str(len(claims)), short=True),
                        SlackField(title="Ação Tomada", value="```Claims marcados como ABANDONED automaticamente```", short=True),
                        SlackField(title="Motivo", value=ABANDONMENT_REASON, short=True),
                        SlackField(title="Claims por Parceiro", value="\n".join(claim_details), short=False),
                    ],
                    footer="Job de Abandono Automático de Claims • Sistema de Gestão de Claims",
                )
            ],
        )

        # Determine channel to use
        channel = (
            job_config.slack_channel_override if job_config.slack_channel_override else cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME
        )

        # Send to alerts channel
        success = send_slack_message(message, channel=channel)
        if success:
            logger.info(f"Notificação Slack de abandono enviada com sucesso para {len(claims)} claims")
        else:
            logger.error("Falha ao enviar notificação Slack de abandono")

    except Exception as e:
        logger.error(f"Erro ao enviar notificação Slack de abandono: {str(e)}")


def send_claims_for_alert_notification(claims_for_alert: List[Claim]) -> None:
    """Send Slack notification about claims with AI disabled that reached abandonment threshold.

    Groups claims by assignee and sends separate notifications for each assignee.
    Claims without assignees are grouped together as 'Sem responsável'.

    Note: Claims with open tasks are already filtered out in the eligibility check,
    so creating a task will automatically stop future alerts for that claim.
    """
    if not claims_for_alert:
        return

    try:
        # Group claims by assignee
        claims_by_assignee = defaultdict(list)

        for claim in claims_for_alert:
            if claim.assignees:
                # If claim has assignees, add it to each assignee's group
                for assignee in claim.assignees:
                    claims_by_assignee[assignee.id].append((claim, assignee))
            else:
                # Claims without assignees go to a special group
                claims_by_assignee["no_assignee"].append((claim, None))

        if not claims_by_assignee:
            logger.info("No claims to send notifications for")
            return

        logger.info(f"Sending {len(claims_by_assignee)} separate notifications grouped by assignee")

        # Send notification for each assignee group
        # assignee_id, claim_assignee_pairs = next(iter(claims_by_assignee.items()))
        for assignee_id, claim_assignee_pairs in claims_by_assignee.items():
            _send_assignee_notification(assignee_id, claim_assignee_pairs)

    except Exception as e:
        logger.error(f"Erro ao enviar notificação Slack de claims com IA desabilitada: {str(e)}")


def _get_assignee_display_name(assignee_id: str, fallback_assignee: Optional[User]) -> str:
    """Get formatted assignee display name."""
    if assignee_id == "no_assignee":
        return "Sem responsável"

    try:
        assignees_users = laas_client.get_users([assignee_id])
        if assignees_users:
            user = assignees_users[0]
            return f"{user.name} ({user.email})"
    except Exception as e:
        logger.warning(f"Could not fetch user details for {assignee_id}: {e}")

    # Fallback to local assignee data or generic display
    if fallback_assignee:
        return f"`{fallback_assignee.name}`"
    return f"`Assignee {assignee_id}`"


def _build_claims_details(claims_by_partner: Dict[str, List[Claim]]) -> List[str]:
    """Build formatted claim details for Slack message."""
    claim_details = []

    for partner_id, partner_claims in claims_by_partner.items():
        # Get partner name
        partner_name = laas_client.try_get_partner_name(partner_id)
        partner_display = f"`{partner_name}`" if partner_name != "Unknown" else f"`Parceiro {partner_id}`"

        claim_details.append(f"{partner_display}: {len(partner_claims)} claims")

        # Create claim links with requester names (limit to 10 per assignee for readability)
        claim_links = []
        for claim in partner_claims[:10]:
            requester_name = claim.requester.name if claim.requester.name else "Nome não disponível"
            claim_url = urls.claim(claim.id)
            claim_links.append(f"  • <{claim_url}|{requester_name}> - Stage: `{claim.stage.value}`")

        claim_details.extend(claim_links)

        if len(partner_claims) > 10:
            claim_details.append(f"  • ...e mais {len(partner_claims) - 10} claims")

    return claim_details


def _create_assignee_slack_message(assignee_display: str, claims: List[Claim], claims_by_partner: Dict[str, List[Claim]]) -> SlackMessage:
    """Create Slack message for assignee notification."""
    claim_details = _build_claims_details(claims_by_partner)

    notification_text = f"🔔 Claims com IA Desabilitada - Ação Necessária: {assignee_display}"

    return SlackMessage(
        text=notification_text,
        attachments=[
            SlackAttachment(
                color_name="red",
                fallback=f"🔔 Claims com IA Desabilitada - Ação Necessária: {assignee_display}",
                fields=[
                    SlackField(
                        title="Instrução", value="```Para parar o alerta, crie uma tarefa aberta na claim ou faça o abandono manual.```", short=False
                    ),
                    SlackField(title="Claims por Parceiro", value="\n".join(claim_details), short=False),
                ],
                footer="Job de Abandono Automático",
            )
        ],
    )


def _send_assignee_notification(assignee_id: str, claim_assignee_pairs: List[ClaimAssigneePair]) -> None:
    """Send notification for a specific assignee's claims."""
    try:
        claims = [pair[0] for pair in claim_assignee_pairs]
        fallback_assignee = claim_assignee_pairs[0][1] if claim_assignee_pairs[0][1] else None

        # Get assignee display name
        assignee_display = _get_assignee_display_name(assignee_id, fallback_assignee)

        # Group claims by partner for organization within assignee
        claims_by_partner = defaultdict(list)
        for claim in claims:
            claims_by_partner[claim.partner_id].append(claim)

        # Create and send Slack message
        message = _create_assignee_slack_message(assignee_display, claims, dict(claims_by_partner))

        # Determine channel
        channel = cfg.external_services.LIA_NEED_ACTION_SLACK_CHANNEL_NAME

        # Send notification
        success = send_slack_message(message, channel=channel)
        if success:
            logger.info(f"Notificação enviada com sucesso para {assignee_display}: {len(claims)} claims no canal {channel}")
        else:
            logger.error(f"Falha ao enviar notificação para {assignee_display}")

    except Exception as e:
        logger.error(f"Erro ao enviar notificação para assignee {assignee_id}: {str(e)}")


if __name__ == "__main__":
    process_abandonment_candidates()
