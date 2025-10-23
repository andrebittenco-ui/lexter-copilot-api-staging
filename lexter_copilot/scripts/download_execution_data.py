import json
import shutil
import zipfile
from pathlib import Path

import boto3

from lexter_copilot.agents_v2.base import find_file_user_inputs_in_payload
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import DATA_DIR
from lexter_copilot.experiments.utils import try_get_execution_data
from lexter_copilot.external_services.documents import get_document
from lexter_copilot.utils import download_file


def prepare_case_dir(request_id: str) -> Path:
    """Create and return case directory."""
    output_dir = DATA_DIR / "cases" / request_id
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def download_execution_data(request_id: str) -> None:
    """Download execution data for a given request ID."""
    try:
        logger.info(f"{request_id}: Starting download of execution data")
        download_execution_input(request_id)
        zip_path = try_download_execution_zip(request_id)
        extract_execution_zip(zip_path)
        case_dir = prepare_case_dir(request_id)
        logger.info(f"{request_id}: Successfully downloaded execution data to '{case_dir}'")
    except Exception as e:
        logger.error(f"{request_id}: Error downloading execution data. Error: {e}")


def download_execution_input(request_id: str) -> None:
    """Download and save execution input data and documents."""
    # Get the execution data
    input_data, _ = try_get_execution_data(request_id)

    if input_data is None:
        logger.warning(f"{request_id}: No input data found")
        return

    # Create output directory
    output_dir = prepare_case_dir(request_id) / "input"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save input data to file
    action = input_data.messages[-1].actions[0]
    action_dict = action.model_dump(exclude_none=True, exclude_unset=True)
    action_file = output_dir / "action.txt"
    with open(action_file, "w", encoding="utf-8") as f:
        json.dump(action_dict, f, indent=2, ensure_ascii=False)
    logger.info(f"{request_id}: Input data saved to '{action_file.name}'")

    # Find and download any file inputs in the payload
    file_inputs = find_file_user_inputs_in_payload(action_dict)
    if file_inputs:
        for file_input in file_inputs:
            dp_document = get_document(file_input.file.documentId, file_input.file.cortexId)
            doc_path = download_file(dp_document.location_get_url)
            doc_file = output_dir / dp_document.name
            shutil.move(doc_path, doc_file)
            logger.info(f"{request_id}: File input document saved to '{doc_file.name}'")


def try_download_execution_zip(request_id: str) -> Path:
    """Try to download execution zip file from S3."""
    output_dir = prepare_case_dir(request_id)

    bucket = cfg.BUCKET_ML_WORKER
    key = f"lexter_copilot/agents_v2/pieces/agnostic_complaint/v10/{request_id}.zip"
    output_path = output_dir / f"{request_id}.zip"

    s3_client = boto3.client("s3")
    try:
        s3_client.download_file(bucket, key, str(output_path))
        logger.info(f"{request_id}: Downloaded zip file")
    except Exception as e:
        logger.error(f"{request_id}: Failed to download zip file: {e}")
        raise

    return output_path


def extract_execution_zip(zip_path: Path) -> None:
    """Extract the execution zip file."""
    request_id = zip_path.stem
    output_dir = zip_path.parent / "execution"
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(zip_path, "r") as zip_ref:
            zip_ref.extractall(output_dir)
        logger.info(f"{request_id}: Extracted zip to '{output_dir.name}' directory")
    except Exception as e:
        logger.error(f"{request_id}: Failed to extract zip: {e}")
        raise


if __name__ == "__main__":
    request_id = "34e86abf-abb5-4597-a58a-e6264524d6fe"
    download_execution_data(request_id)
