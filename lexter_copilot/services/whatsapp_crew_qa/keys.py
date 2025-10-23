from datetime import datetime
from typing import Union
from uuid import UUID

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK


def qa_analysis(partner_id: str, claim_id: Union[str, UUID], timestamp: datetime) -> dict:
    """Generates keys for a QA analysis record."""
    return {
        PK: qa_analysis_pk(partner_id),
        SK: qa_analysis_sk(claim_id, timestamp),
        GSI1_PK: qa_analysis_gsi1_pk(),
        GSI1_SK: qa_analysis_gsi1_sk(timestamp, claim_id),
    }


def qa_analysis_key(partner_id: str, claim_id: Union[str, UUID], timestamp: datetime) -> dict:
    """Generates the primary key for retrieving a QA analysis."""
    return {
        PK: qa_analysis_pk(partner_id),
        SK: qa_analysis_sk(claim_id, timestamp),
    }


def qa_analysis_pk(partner_id: str) -> str:
    """Generates the partition key for a QA analysis."""
    return f"QA_ANALYSIS#{partner_id}"


def qa_analysis_sk(claim_id: Union[str, UUID], timestamp: datetime) -> str:
    """Generates the sort key for a QA analysis."""
    timestamp_str = str(int(timestamp.timestamp()))
    return f"CLAIM#{claim_id}#{timestamp_str}"


def qa_analysis_gsi1_pk() -> str:
    """Generates the GSI1 partition key for a QA analysis."""
    return "WHATSAPP_CREW_QA"


def qa_analysis_gsi1_sk(timestamp: datetime, claim_id: Union[str, UUID]) -> str:
    """Generates the GSI1 sort key for a QA analysis."""
    timestamp_str = timestamp.timestamp()
    return f"{timestamp_str}#{claim_id}"


def qa_analyses_by_partner_key(partner_id: str) -> dict:
    """Generates the key for querying all QA analyses for a partner."""
    return {PK: qa_analysis_pk(partner_id)}


def all_qa_analyses_key() -> dict:
    """Generates the key for querying all QA analyses chronologically."""
    return {GSI1_PK: qa_analysis_gsi1_pk()}


def qa_analyses_by_claim_key(partner_id: str, claim_id: Union[str, UUID]) -> dict:
    """Generates the key for querying all QA analyses for a specific claim."""
    return {
        PK: qa_analysis_pk(partner_id),
        SK: f"CLAIM#{claim_id}#",  # Prefix for begins_with query
    }
