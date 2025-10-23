"""Data Lake Service Helpers - Generic utilities for data lake operations."""

import os
from pathlib import Path
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.services.data_lake.client import DataLakeClient


def get_data_lake_client(database: Optional[str] = None) -> DataLakeClient:
    """Get a configured DataLakeClient instance.

    Args:
        database: Optional database override

    Returns:
        Configured DataLakeClient instance
    """
    return DataLakeClient(database=database)


def get_environment_specific_query(
    base_path: Path,
    query_name: str,
    environment: Optional[str] = None,
) -> Optional[Path]:
    """Get the environment-specific query file path.

    Args:
        base_path: Base directory containing query files
        query_name: Name of the query (without environment suffix)
        environment: Optional environment override

    Returns:
        Path to the environment-specific query file, or None if not found
    """
    # First try to find a unified query file (new pattern)
    unified_query_path = base_path / f"{query_name}.sql"
    if unified_query_path.exists():
        return unified_query_path

    # Fallback to environment-specific files (legacy pattern)
    env = environment or os.getenv("STAGE", "production")
    query_path = base_path / f"{query_name}_{env}.sql"

    if query_path.exists():
        return query_path

    # Fallback to production if staging not found
    if env == "staging":
        prod_query_path = base_path / f"{query_name}_production.sql"
        if prod_query_path.exists():
            logger.warning(f"Using production query as fallback: {prod_query_path}")
            return prod_query_path

    logger.error(f"Query file not found: {query_path}")
    return None
