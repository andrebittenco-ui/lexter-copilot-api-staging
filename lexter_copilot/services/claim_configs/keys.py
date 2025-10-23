from datetime import datetime
from typing import Union
from uuid import UUID

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK


def claim_config(partner_id: str, claim_id: Union[str, UUID], timestamp: datetime) -> dict:
    """Generates keys for a claim config record."""
    return {
        PK: claim_config_pk(partner_id),
        SK: claim_config_sk(claim_id),
        GSI1_PK: claim_config_gsi1_pk(),
        GSI1_SK: claim_config_gsi1_sk(timestamp, claim_id),
    }


def claim_config_key(partner_id: str, claim_id: Union[str, UUID]) -> dict:
    """Generates the primary key for retrieving a claim config."""
    return {
        PK: claim_config_pk(partner_id),
        SK: claim_config_sk(claim_id),
    }


def claim_config_pk(partner_id: str) -> str:
    """Generates the partition key for a claim config."""
    return f"CLAIM#{partner_id}"


def claim_config_sk(claim_id: Union[str, UUID]) -> str:
    """Generates the sort key for a claim config."""
    return f"CONFIG#{claim_id}"


def claim_config_gsi1_pk() -> str:
    """Generates the GSI1 partition key for a claim config."""
    return "CLAIM_CONFIG"


def claim_config_gsi1_sk(timestamp: datetime, claim_id: Union[str, UUID]) -> str:
    """Generates the GSI1 sort key for a claim config."""
    timestamp_str = timestamp.timestamp()
    return f"{timestamp_str}#{claim_id}"


def claim_configs_by_partner_key(partner_id: str) -> dict:
    """Generates the key for querying all claim configs for a partner."""
    return {PK: claim_config_pk(partner_id)}


def all_claim_configs_key() -> dict:
    """Generates the key for querying all claim configs chronologically."""
    return {GSI1_PK: claim_config_gsi1_pk()}


# ============================================================================
# NOVAS FUNÇÕES - Usando apenas claim_id como PK/SK
# ============================================================================


def claim_config_new(claim_id: Union[str, UUID], timestamp: datetime) -> dict:
    """Generates keys for a claim config record using only claim_id."""
    return {
        PK: claim_config_new_pk(),
        SK: claim_config_sk(claim_id),
        GSI1_PK: claim_config_gsi1_pk(),
        GSI1_SK: claim_config_gsi1_sk(timestamp, claim_id),
    }


def claim_config_key_new(claim_id: Union[str, UUID]) -> dict:
    """Generates the primary key for retrieving a claim config using only claim_id."""
    return {
        PK: claim_config_new_pk(),
        SK: claim_config_sk(claim_id),
    }


def claim_config_new_pk() -> str:
    """Generates the new partition key for a claim config (claim_id only)."""
    return "CLAIM_CONFIG"


def all_claim_configs_key_new() -> dict:
    """Generates the key for querying all claim configs using new structure."""
    return {PK: claim_config_new_pk()}
