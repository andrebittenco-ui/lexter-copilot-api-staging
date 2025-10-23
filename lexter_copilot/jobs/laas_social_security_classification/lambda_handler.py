from typing import Any, Dict

from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1.process_claims import start_process_claims
from lexter_copilot.core.app_logger import logger


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Lambda handler for social security classification job."""
    logger.info("Starting social security classification job")

    try:
        # Process claims
        start_process_claims(overwrite=False)

        logger.info("Job completed successfully")
        return {"statusCode": 200, "body": {"message": "Job completed successfully"}}

    except Exception as e:
        logger.error(f"Error in social security classification job: {str(e)}")
        return {"statusCode": 500, "body": {"message": "Job failed", "error": str(e)}}


if __name__ == "__main__":
    handler({}, {})
