import re
from copy import deepcopy
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import ASSETS_DIR
from lexter_copilot.external_services.clients import laas_documents_pipeline_client as dp_client
from lexter_copilot.external_services.laas_core.schemas.claims import BenefitType, ClaimStage
from lexter_copilot.external_services.laas_documents_pipeline.schemas import DocumentOut
from lexter_copilot.services.claim_configs.schemas import ClaimConfigDB, GuidelineByStage

# Get directory containing this file
GUIDELINES_DIR = Path(ASSETS_DIR) / "laas_guidelines"


def load_guidelines(dir: Path = GUIDELINES_DIR) -> List[GuidelineByStage]:
    """Loads and parses guidelines from YAML files in the guidelines directory"""
    if not dir.exists():
        raise FileNotFoundError(f"Guidelines directory not found at {dir}")

    guidelines = []
    for file_path in dir.glob("*.yml"):
        with open(file_path, "r", encoding="utf-8") as f:
            guideline_raw = yaml.safe_load(f)
            guideline = GuidelineByStage.model_validate(guideline_raw)
            guidelines.append(guideline)

    return guidelines


# Load guidelines at module level for better performance
guidelines = load_guidelines()

# Create a map for quick lookup using (benefit, stage) as key
guidelines_map: Dict[Tuple[str, str], GuidelineByStage] = {(g.benefit, g.stage): g for g in guidelines}


def get_guideline(benefit_type: Optional[BenefitType], claim_stage: ClaimStage) -> Optional[GuidelineByStage]:
    """Returns the specific guideline for the given benefit type and claim stage."""
    # Map benefit type to benefit value for guideline lookup
    benefit_value = benefit_type.value if benefit_type else BenefitType.BPC_LOAS.value
    return guidelines_map.get((benefit_value, claim_stage.value))


def add_document_download_urls(claim_cfg: ClaimConfigDB) -> ClaimConfigDB:
    """Adds document download URLs to claim_cfg.dynamic_status_by_stage."""
    # Make a deep copy of the original config
    processed_cfg = deepcopy(claim_cfg)

    # If dynamic_status_by_stage is empty, return the original config
    if not processed_cfg.dynamic_status_by_stage:
        return processed_cfg

    # Collect all document IDs from all stages
    all_doc_ids = set()
    for stage, status in processed_cfg.dynamic_status_by_stage.items():
        if status.content:
            doc_ids = _extract_document_ids(status.content)
            all_doc_ids.update(doc_ids)
    all_doc_ids = list(all_doc_ids)  # Convert back to list for further processing

    # If no document IDs found, return the original config
    if not all_doc_ids:
        return processed_cfg

    # Get document URLs from Documents Pipeline API in batch
    docs_map = _get_documents_map(all_doc_ids)

    # Replace document IDs with links in all stages
    for stage, status in processed_cfg.dynamic_status_by_stage.items():
        if status.content:
            content = status.content
            for doc_id in all_doc_ids:
                if doc_id in content and doc_id in docs_map:
                    doc = docs_map[doc_id]
                    content = content.replace(doc_id, f"[📄 {doc.name}]({doc.location_get_url})")

            # Update the content directly on the model instance
            processed_cfg.dynamic_status_by_stage[stage].content = content

    return processed_cfg


def _extract_document_ids(text: str) -> List[str]:
    """Extract document IDs from text using regex."""
    # Pattern to match DOC-uuid pattern
    pattern = r"DOC-[a-zA-Z0-9]+"
    matches = re.findall(pattern, text)
    return matches


def _get_documents_map(doc_ids: List[str]) -> Dict[str, DocumentOut]:
    """Get document information from Documents Pipeline API."""
    docs_map: Dict[str, DocumentOut] = {}

    try:
        # Extract UUIDs (without "DOC-" prefix) for the API call
        document_uuids = [doc_id.replace("DOC-", "") for doc_id in doc_ids]

        # Fetch documents in a single API call
        docs_resp = dp_client.get_documents_by_ids(
            ids=document_uuids,
            response_content_disposition="attachment",
        )

        # Process the response
        if isinstance(docs_resp, dict):
            documents = [DocumentOut.model_validate(doc) for doc in docs_resp.get("Items", [])]
        else:
            # Handle response object if not JSON
            documents = [DocumentOut.model_validate(doc) for doc in docs_resp.json().get("Items", [])]

        # Create mapping
        for doc in documents:
            if doc.document_id and doc.location_get_url:
                doc_id = f"DOC-{doc.document_id}"
                docs_map[doc_id] = doc

    except Exception as e:
        logger.error(f"Error getting document URLs: {e}")

    return docs_map
