from datetime import datetime

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus


def claim_execution(claim_id: str, execution_id: str, timestamp: datetime, status: ClaimExecutionStatus) -> dict:
    """Generates keys for a claim execution record."""
    return {
        PK: claim_execution_pk(claim_id),
        SK: claim_execution_sk(execution_id),
        GSI1_PK: claim_execution_gsi1_pk(status),
        GSI1_SK: claim_execution_gsi1_sk(timestamp),
    }


def claim_execution_key(claim_id: str, execution_id: str) -> dict:
    """Generates the primary key for retrieving a claim execution."""
    return {
        PK: claim_execution_pk(claim_id),
        SK: claim_execution_sk(execution_id),
    }


def claim_execution_pk(claim_id: str) -> str:
    """Generates the partition key for a claim execution."""
    return f"CLAIM#{claim_id}"


def claim_execution_sk(execution_id: str) -> str:
    """Generates the sort key for a claim execution."""
    return f"EXECUTION#{execution_id}"


def claim_execution_gsi1_pk(status: ClaimExecutionStatus) -> str:
    """Generates the GSI1 partition key for a claim execution."""
    return f"STATUS#{status.value}"


def claim_execution_gsi1_sk(timestamp: datetime) -> str:
    """Generates the GSI1 sort key for a claim execution."""
    return f"{timestamp.timestamp()}"
