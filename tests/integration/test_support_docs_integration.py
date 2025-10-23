"""Integration test for support_docs.yml files and document retrieval."""

import os
from pathlib import Path
from typing import Dict, List

from lexter_copilot.core.config import cfg, get_config_by_stage
from lexter_copilot.core.settings import PROJ_DIR
from lexter_copilot.external_services.laas_documents_pipeline.api_client import LaasDocumentsPipelineApi
from lexter_copilot.services.support_docs import SupportDoc, load_support_docs


def get_support_docs_files() -> List[Path]:
    """Find all support_docs.yml files in the project directory."""
    support_docs_files = []
    for root, dirs, files in os.walk(PROJ_DIR):
        for file in files:
            if "support_docs.yml" in file:
                support_docs_files.append(Path(root) / file)
    return support_docs_files


def get_stages_to_check() -> List[str]:
    """Determine which stages to check based on current stage."""
    current_stage = cfg.STAGE

    if current_stage in ["staging", "production"]:
        # If running staging or production, check both
        return ["staging", "production"]
    elif current_stage == "sandbox":
        # If running sandbox, only check sandbox
        return ["sandbox"]
    else:
        # For any other stage (like local), just check the current stage
        return [current_stage]


def create_documents_pipeline_client_for_stage(stage: str) -> LaasDocumentsPipelineApi:
    """Create a documents pipeline client for a specific stage."""
    stage_config = get_config_by_stage(stage)

    return LaasDocumentsPipelineApi(
        api_url=stage_config.external_services.DOCUMENTS_PIPELINE_API_URL,
        auth_token=stage_config.secrets.DOCUMENTS_PIPELINE_AUTH_SECRET_KEY.get_secret_value(),
    )


def load_support_docs_for_stage(stage: str) -> Dict[str, Dict[str, SupportDoc]]:
    """Load all support_docs.yml files for a specific stage and return loaded docs."""
    support_docs_files = get_support_docs_files()
    loaded_docs = {}

    for file_path in support_docs_files:
        docs = load_support_docs(file_path, stage=stage)
        if docs:  # Only include if there are docs for this stage
            loaded_docs[str(file_path)] = docs

    return loaded_docs


def get_document_ids_for_stage(stage: str) -> List[str]:
    """Extract all document IDs for a specific stage from support docs."""
    loaded_support_docs = load_support_docs_for_stage(stage)
    all_ids = set()

    for _, support_docs in loaded_support_docs.items():
        for _, support_doc in support_docs.items():
            # Get document IDs specific to this stage
            stage_document_ids = support_doc.stage_document_ids_map.get(stage, [])
            all_ids.update(stage_document_ids)

    return sorted(list(all_ids))


def test_document_retrieval_api_integration():
    """Test that documents can be retrieved using the API client for all relevant stages."""
    stages_to_check = get_stages_to_check()

    print(f"Testing document retrieval for stages: {stages_to_check}")

    for stage in stages_to_check:
        print(f"\nTesting stage: {stage}")

        # Get document IDs for this stage
        document_ids = get_document_ids_for_stage(stage)

        if not document_ids:
            print(f"No documents found for stage {stage}, skipping...")
            continue

        print(f"Found {len(document_ids)} document IDs for stage {stage}")

        # Create client for this stage
        try:
            client = create_documents_pipeline_client_for_stage(stage)
        except Exception as e:
            print(f"Failed to create client for stage {stage}: {e}")
            # Don't fail the test if we can't create client for a stage
            continue

        # Test document retrieval
        try:
            response = client.get_documents_by_ids(ids=document_ids)
            resp_doc_ids = [item["document_id"] for item in response["Items"]]

            not_found_doc_ids = set(document_ids) - set(resp_doc_ids)

            if not_found_doc_ids:
                print(f"Warning: Document IDs not found in {stage}: {not_found_doc_ids}")
            else:
                print(f"All {len(document_ids)} documents found in {stage}")

            # Only fail the test if we're missing documents in the current stage
            if stage == cfg.STAGE:
                assert not not_found_doc_ids, f"Document IDs not found in {stage}: {not_found_doc_ids}"

        except Exception as e:
            print(f"Error testing stage {stage}: {e}")
            # Only fail the test if there's an error in the current stage
            if stage == cfg.STAGE:
                raise
