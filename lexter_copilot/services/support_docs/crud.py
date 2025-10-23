"""CRUD operations for Support Docs."""

from pathlib import Path
from typing import Dict, List, Optional

import yaml

from lexter_copilot.core.config import cfg
from lexter_copilot.services.support_docs.schemas import SupportDoc


def load_support_docs(fpath: Path, stage: str = cfg.STAGE) -> Dict[str, SupportDoc]:
    """Load support docs from YAML file and set document_ids based on stage.

    Args:
        fpath: Path to the YAML file containing support docs
        stage: Stage to filter docs by (defaults to current stage)

    Returns:
        Dictionary mapping doc codes to SupportDoc objects
    """
    with open(fpath, "r") as file:
        data = yaml.safe_load(file)

    if not data:
        return {}

    support_docs_ = {k: SupportDoc(code=k, **v) for k, v in data.items()}
    # Only include docs that have IDs for the current stage
    support_docs = {k: v for k, v in support_docs_.items() if stage in v.stage_document_ids_map}
    return support_docs


def load_all_support_docs() -> Dict[str, SupportDoc]:
    """Load all support docs from the assets directory.

    Returns:
        Dictionary mapping doc codes to SupportDoc objects
    """
    support_docs = {}
    assets_dir = Path(__file__).parent / "assets"

    # Process all YAML files in the assets directory
    for yaml_file in assets_dir.glob("*.yml"):
        try:
            file_docs = load_support_docs(yaml_file)
            support_docs.update(file_docs)
        except Exception as e:
            print(f"Error loading support docs from {yaml_file}: {e}")

    return support_docs


# Global support docs registry - loaded once at module import
_support_docs_registry: Optional[Dict[str, SupportDoc]] = None


def _get_registry() -> Dict[str, SupportDoc]:
    """Get the global support docs registry, loading it if necessary."""
    global _support_docs_registry
    if _support_docs_registry is None:
        _support_docs_registry = load_all_support_docs()
    return _support_docs_registry


def get_one(code: str) -> Optional[SupportDoc]:
    """Get a specific support doc by code.

    Args:
        code: The support doc code to retrieve

    Returns:
        SupportDoc if found, None otherwise
    """
    registry = _get_registry()
    return registry.get(code)


def get_many(codes: List[str]) -> List[SupportDoc]:
    """Get multiple support docs by codes.

    Args:
        codes: List of support doc codes to retrieve

    Returns:
        List of found SupportDoc objects
    """
    registry = _get_registry()
    result = []

    for code in codes:
        doc = registry.get(code)
        if doc:
            result.append(doc)

    return result


def get_all() -> Dict[str, SupportDoc]:
    """Get all available support docs.

    Returns:
        Dictionary mapping doc codes to SupportDoc objects
    """
    return _get_registry().copy()


def reload_registry() -> None:
    """Reload the support docs registry from disk.

    Useful for development or when YAML files are updated at runtime.
    """
    global _support_docs_registry
    _support_docs_registry = None
    _get_registry()  # This will reload the registry
