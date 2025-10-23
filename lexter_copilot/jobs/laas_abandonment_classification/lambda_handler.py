from typing import Any, Dict

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.process_abandoned_claims import (
    revert_unabandoned_claims,
    start_process_abandoned_claims,
)
from lexter_copilot.core.app_logger import logger


def handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Lambda handler for abandonment classification job."""
    logger.info("Starting abandonment classification job")

    try:
        # Process abandoned claims
        start_process_abandoned_claims(overwrite=True)
        revert_unabandoned_claims()

        logger.info("Job completed successfully")
        return {"statusCode": 200, "body": {"message": "Job completed successfully"}}

    except Exception as e:
        logger.error(f"Error in abandonment classification job: {str(e)}")
        return {"statusCode": 500, "body": {"message": "Job failed", "error": str(e)}}


if __name__ == "__main__":
    handler({}, {})
