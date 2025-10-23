"""Core business logic for applicant info update service."""

import json
from typing import List

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import PROJ_DIR
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.services.applicant_info.logic import execute_applicant_info_update
from lexter_copilot.services.data_lake import DataLakeClient

QUERIES_DIR = PROJ_DIR / "lexter_copilot/services/applicant_info/queries"


class ApplicantInfoCandidate:
    """Represents a claim candidate for applicant info updates."""

    def __init__(self, claim_id: str, created_at: str, requester: dict):
        self.claim_id = claim_id
        self.created_at = created_at
        self.requester = requester


class ApplicantInfoStats:
    """Statistics for applicant info processing."""

    def __init__(self):
        self.total_candidates = 0
        self.validated_candidates = 0
        self.successful_updates = 0
        self.failed_updates = 0

    def __str__(self):
        return (
            f"ApplicantInfoStats(candidates={self.total_candidates}, "
            f"validated={self.validated_candidates}, "
            f"successful={self.successful_updates}, "
            f"failed={self.failed_updates})"
        )


def process_applicant_info_candidates(query_limit: int = 1000) -> ApplicantInfoStats:
    """
    Process claims that are candidates for applicant info updates.

    Args:
        query_limit: Maximum number of claims to process in one run

    Returns:
        ApplicantInfoStats with processing results
    """
    logger.info("Starting applicant info candidates processing")

    # 1. Get candidates from data lake
    candidates = get_applicant_info_candidates(query_limit)
    if not candidates:
        logger.info("No applicant info candidates found")
        return ApplicantInfoStats()

    # 2. Validate candidates via API
    validated_claims = validate_applicant_info_candidates(candidates)
    if not validated_claims:
        logger.info(f"No eligible claims found after validation (from {len(candidates)} candidates)")
        stats = ApplicantInfoStats()
        stats.total_candidates = len(candidates)
        return stats

    # 3. Process applicant info updates
    update_stats = process_applicant_info_updates(validated_claims)

    return ApplicantInfoStats(
        total_candidates=len(candidates),
        validated_candidates=len(validated_claims),
        successful_updates=update_stats.successful_updates,
        failed_updates=update_stats.failed_updates,
    )


def get_applicant_info_candidates(query_limit: int) -> List[ApplicantInfoCandidate]:
    """Get applicant info candidates from data lake."""
    client = DataLakeClient()
    query_path = QUERIES_DIR / "claims_without_cpf.sql"

    if not query_path.exists():
        logger.error(f"Query file not found: {query_path}")
        return []

    query_params = {
        "QUERY_LIMIT": query_limit,
    }

    logger.info(f"Executing applicant info candidates query: {query_path} with limit: {query_limit}")
    df = client.execute_query(query_path, params=query_params)

    if df.empty:
        logger.info("No applicant info candidates found in data lake")
        return []

    # Convert DataFrame to list of ApplicantInfoCandidate objects
    candidates = []
    for _, row in df.iterrows():
        try:
            # Parse requester JSON if it's a string
            requester = row["requester"]
            if isinstance(requester, str):
                requester = json.loads(requester)

            candidate = ApplicantInfoCandidate(claim_id=row["_id"], created_at=str(row["created_at"]), requester=requester)
            candidates.append(candidate)
        except Exception as e:
            logger.error(f"Error parsing candidate from row: {e}")
            continue

    logger.info(f"Found {len(candidates)} applicant info candidates")
    return candidates


def validate_applicant_info_candidates(candidates: List[ApplicantInfoCandidate]) -> List[Claim]:
    """Validate applicant info candidates via LAAS API."""
    logger.info(f"Validating {len(candidates)} applicant info candidates via API")

    validated_claims = []

    # candidate = candidates[0]
    for candidate in candidates:
        try:
            # Fetch claim from API
            claim = laas_client.get_claim(candidate.claim_id)

            # Validate claim is still eligible for applicant info update
            if is_claim_eligible_for_applicant_info_update(claim):
                validated_claims.append(claim)
                logger.debug(f"Claim {claim.id} eligible for applicant info update")
            else:
                logger.debug(f"Claim {claim.id} not eligible for applicant info update")

        except Exception as e:
            logger.error(f"Error fetching claim {candidate.claim_id}: {e}")
            continue

    logger.info(f"Validation completed: {len(validated_claims)} claims eligible from {len(candidates)} candidates")
    return validated_claims


def is_claim_eligible_for_applicant_info_update(claim: Claim) -> bool:
    """Check if claim meets all eligibility criteria for applicant info update."""
    # Check if CPF is really missing
    if claim.requester.cpf is not None:
        logger.debug(f"Claim {claim.id}: CPF already exists")
        return False

    logger.debug(f"Claim {claim.id}: Eligible for applicant info update")
    return True


def process_applicant_info_updates(validated_claims: List[Claim]) -> ApplicantInfoStats:
    """Process applicant info updates for validated claims."""
    logger.info(f"Processing applicant info updates for {len(validated_claims)} claims")

    stats = ApplicantInfoStats()

    # claim = validated_claims[0]
    for claim in validated_claims[1:]:
        try:
            logger.info(f"Processing applicant info update for claim: {claim.id}")

            # Execute applicant info update using existing logic
            print(claim.requester.model_dump_json(indent=2, exclude_none=True))
            result = execute_applicant_info_update(claim_id=claim.id, partner_id=claim.partner_id)
            updated_claim = laas_client.get_claim(claim_id=claim.id)
            print(updated_claim.requester.model_dump_json(indent=2, exclude_none=True))

            if result:
                stats.successful_updates += 1
                logger.info(f"Successfully processed applicant info update for claim {claim.id}: {result.type}")
            else:
                # This is not necessarily a failure - the agent might have determined no update was needed
                logger.info(f"No update performed for claim {claim.id} - agent determined no action needed")
                # We'll count this as successful since the agent ran without error
                stats.successful_updates += 1

        except Exception as e:
            logger.error(f"Error processing applicant info update for claim {claim.id}: {str(e)}")
            stats.failed_updates += 1

    logger.info(f"Applicant info updates processing completed: {stats}")
    return stats


if __name__ == "__main__":
    # Process with default limit
    query_limit = 100
    result = process_applicant_info_candidates(query_limit=query_limit)
    print(f"Processing completed: {result}")
