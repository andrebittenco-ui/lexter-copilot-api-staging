import boto3
from botocore.exceptions import ClientError

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg

s3_client = boto3.client("s3")


def insert_metadata(company_id: str, user_number: str, agent_name: str, tool_answer: str) -> None:
    """Store WhatsApp session metadata in S3.

    Raises:
        ClientError: On S3 upload error
    """
    try:
        location = prepare_location(company_id, user_number, agent_name)
        logger.debug(f"Inserting metadata for session {company_id}/{user_number} at {location}")
        s3_client.put_object(Bucket=cfg.BUCKET_ML_WORKER, Key=location, Body=tool_answer)
        logger.info(f"Successfully inserted metadata for session {company_id}/{user_number}")
    except ClientError as e:
        logger.error(f"Failed to insert metadata for session {company_id}/{user_number}: {str(e)}")
        raise


def get_metadata(company_id: str, user_number: str, agent_name: str) -> str:
    """Get WhatsApp session metadata from S3.

    Raises:
        ClientError: On S3 retrieval error
    """
    try:
        location = prepare_location(company_id, user_number, agent_name)
        logger.debug(f"Retrieving metadata for session {company_id}/{user_number} from {location}")
        response = s3_client.get_object(Bucket=cfg.BUCKET_ML_WORKER, Key=location)
        metadata = response["Body"].read().decode("utf-8")
        logger.info(f"Successfully retrieved metadata for session {company_id}/{user_number}")
        return metadata
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            logger.warning(f"No metadata found for session {company_id}/{user_number}")
            raise
        logger.error(f"Failed to retrieve metadata for session {company_id}/{user_number}: {str(e)}")
        raise


def delete_metadata(company_id: str, user_number: str, agent_name: str) -> None:
    """Delete WhatsApp session metadata from S3.

    Raises:
        ClientError: On S3 deletion error
    """
    try:
        location = prepare_location(company_id, user_number, agent_name)
        logger.debug(f"Deleting metadata for session {company_id}/{user_number} at {location}")
        s3_client.delete_object(Bucket=cfg.BUCKET_ML_WORKER, Key=location)
        logger.info(f"Successfully deleted metadata for session {company_id}/{user_number}")
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            logger.warning(f"No metadata found for session {company_id}/{user_number}")
            return
        logger.error(f"Failed to delete metadata for session {company_id}/{user_number}: {str(e)}")
        raise


def prepare_location(company_id: str, user_number: str, agent_name: str) -> str:
    """Generate S3 key for WhatsApp metadata."""
    return f"lexter-copilot-api/whatsapp/{company_id}/{user_number}/{agent_name}_metadata.txt"
