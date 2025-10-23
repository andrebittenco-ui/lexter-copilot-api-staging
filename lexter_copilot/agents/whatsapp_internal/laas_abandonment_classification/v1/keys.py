from datetime import datetime

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK


def abandon_classification(
    partner_id: str,
    claim_id: str,
    reason: str,
    timestamp: datetime,
) -> dict:
    """
    Generates keys for an abandonment classification record.
    """
    return {
        PK: abandon_classification_pk(partner_id),
        SK: abandon_classification_sk(claim_id),
        GSI1_PK: abandon_classification_gsi1_pk(),
        GSI1_SK: abandon_classification_gsi1_sk(reason, timestamp),
    }


def abandon_classification_key(partner_id: str, claim_id: str) -> dict:
    """
    Generates the primary key for retrieving an abandonment classification.
    """
    return {
        PK: abandon_classification_pk(partner_id),
        SK: abandon_classification_sk(claim_id),
    }


def abandon_classification_pk(partner_id: str) -> str:
    """
    Generates the partition key for an abandonment classification.
    """
    return f"ABANDON#{partner_id}"


def abandon_classification_sk(claim_id: str) -> str:
    """
    Generates the sort key for an abandonment classification.
    """
    return f"ABANDON#{claim_id}"


def abandon_classification_gsi1_pk() -> str:
    """
    Generates the GSI1 partition key for an abandonment classification.
    """
    return "ABANDON_CLASS"


def abandon_classification_gsi1_sk(reason: str, timestamp: datetime) -> str:
    """
    Generates the GSI1 sort key for an abandonment classification.
    """
    timestamp_str = timestamp.timestamp()
    return f"{reason}#{timestamp_str}"
