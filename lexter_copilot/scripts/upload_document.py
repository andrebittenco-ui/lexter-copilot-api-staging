import argparse
import json
import os
from pathlib import Path
from typing import Tuple

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.laas_documents_pipeline import schemas as laas_dp_schemas
from lexter_copilot.external_services.laas_documents_pipeline.api_client import LaasDocumentsPipelineApi


def get_credentials_file_path() -> Path:
    """Get the path to the credentials JSON file."""
    # Try relative to current working directory first
    script_dir = Path(__file__).parent.parent.parent  # Go up to project root
    credentials_file = script_dir / "data" / "laas_documents_pipeline_credentials.json"

    if not credentials_file.exists():
        # Fallback to current working directory
        credentials_file = Path("data/laas_documents_pipeline_credentials.json")

    return credentials_file


def load_credentials_from_json(deployment_stage: str) -> Tuple[str, str]:
    """Load API URL and auth token from JSON file."""
    credentials_file = get_credentials_file_path()

    if not credentials_file.exists():
        raise FileNotFoundError(f"Credentials file not found: {credentials_file}")

    try:
        creds_data = json.load(open(credentials_file))

        for item in creds_data:
            if item["environment"] == deployment_stage:
                return item["url"], item["token"]

        raise ValueError(f"No credentials found for environment '{deployment_stage}' in {credentials_file}")
    except Exception as e:
        logger.error(f"Error reading credentials file {credentials_file}: {e}")
        raise e


def create_documents_pipeline_client(deployment_stage: str) -> LaasDocumentsPipelineApi:
    """Create a documents pipeline client using credentials from CSV file."""
    api_url, auth_token = load_credentials_from_json(deployment_stage)

    logger.info(f"Using {deployment_stage} environment: {api_url}")

    return LaasDocumentsPipelineApi(
        api_url=api_url,
        auth_token=auth_token,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Upload a document to the Documents Pipeline API and print the document_id.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("document_path", type=str, help="Path to the document file to upload.")
    parser.add_argument(
        "--skip_processing",
        action="store_true",
        help="If set, the document will be uploaded with skip_processing=True.",
    )
    parser.add_argument(
        "--partner_id",
        type=str,
        required=True,
        help="Partner ID to use for the document. Consult lexter_copilot/services/partner_configs/partner_configs.yml for the correct partner_id for each environment.",
    )
    parser.add_argument(
        "--user_id",
        type=str,
        default="cli-uploader",
        help="User ID to use for the document (default: cli-uploader)",
    )
    parser.add_argument(
        "--deployment_stage",
        type=str,
        choices=["staging", "production"],
        default=os.getenv("DEPLOYMENT_STAGE", "staging"),
        help="Deployment stage (staging or production). Can also be set via DEPLOYMENT_STAGE environment variable.",
    )
    args = parser.parse_args()

    upload_doc = laas_dp_schemas.UploadDocument(
        partner_id=args.partner_id,
        user_id=args.user_id,
        skip_processing=args.skip_processing,
    )

    fpath = Path(args.document_path)
    if not fpath.exists():
        logger.error(f"File not found: {fpath}")
        exit(1)

    logger.info(f"Uploading document: {fpath}")
    logger.info(f"Partner ID: {args.partner_id}")
    logger.info(f"Deployment stage: {args.deployment_stage}")
    logger.info(f"Skip processing: {args.skip_processing}")

    try:
        client = create_documents_pipeline_client(args.deployment_stage)
        logger.info("Uploading document...")
        resp = client.upload_document(fpath, upload_doc)
        logger.info(f"Response: {resp}")
        document_id = resp.get("document_id")

        if document_id:
            logger.info(f"Successfully uploaded document: {document_id}")
            print(f"Document ID: {document_id}")
        else:
            logger.error(f"No document_id returned. Response: {resp}")
            exit(2)
    except Exception as e:
        logger.error(f"Failed to upload document: {e}")
        exit(3)


if __name__ == "__main__":
    main()
