from datetime import datetime

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK


def social_security_classification(
    partner_id: str,
    claim_id: str,
    legal_matter_type: str,
    timestamp: datetime,
) -> dict:
    """
    Generates keys for an social security classification record.
    """
    return {
        PK: social_security_classification_pk(partner_id),
        SK: social_security_classification_sk(claim_id),
        GSI1_PK: social_security_classification_gsi1_pk(),
        GSI1_SK: social_security_classification_gsi1_sk(legal_matter_type, timestamp),
    }


def social_security_classification_key(partner_id: str, claim_id: str) -> dict:
    """
    Generates the primary key for retrieving an social security classification.
    """
    return {
        PK: social_security_classification_pk(partner_id),
        SK: social_security_classification_sk(claim_id),
    }


def social_security_classification_pk(partner_id: str) -> str:
    """
    Generates the partition key for an social security classification.
    """
    return f"SOCIAL_SECURITY#{partner_id}"


def social_security_classification_sk(claim_id: str) -> str:
    """
    Generates the sort key for an social security classification.
    """
    return f"SOCIAL_SECURITY#{claim_id}"


def social_security_classification_gsi1_pk() -> str:
    """
    Generates the GSI1 partition key for an social security classification.
    """
    return "SOCIAL_SECURITY_CLASS"


def social_security_classification_gsi1_sk(legal_matter_type: str, timestamp: datetime) -> str:
    """
    Generates the GSI1 sort key for an social security classification.
    """
    timestamp_str = timestamp.timestamp()
    return f"{legal_matter_type}#{timestamp_str}"
