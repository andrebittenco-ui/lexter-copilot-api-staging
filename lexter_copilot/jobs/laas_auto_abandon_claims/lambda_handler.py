import json
import time
from typing import Dict

from lexter_copilot.core.app_logger import logger
from lexter_copilot.jobs.laas_auto_abandon_claims.logic import process_abandonment_candidates


def handler(event: Dict, context: Dict) -> Dict:
    """Lambda handler for auto abandon claims job with hybrid approach."""
    logger.info("Starting auto abandon claims job with hybrid approach")

    # Track overall performance
    job_start_time = time.time()
    performance_metrics = {}

    try:
        # 1. Process abandonment candidates
        logger.info("Step 1: Processing abandonment candidates")
        abandonment_start = time.time()

        stats = process_abandonment_candidates()

        abandonment_time = time.time() - abandonment_start
        performance_metrics["abandonment_processing_time"] = f"{abandonment_time:.2f}s"

        # Calculate final metrics
        total_time = time.time() - job_start_time
        performance_metrics["total_execution_time"] = f"{total_time:.2f}s"

        logger.info(f"Auto abandon claims job completed successfully with stats: {stats.model_dump()}")

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Auto abandon claims job completed successfully",
                    "performance": performance_metrics,
                    "stats": stats.model_dump(),
                }
            ),
        }

    except Exception as e:
        total_time = time.time() - job_start_time
        performance_metrics["total_execution_time"] = f"{total_time:.2f}s"

        logger.error(f"Error in auto abandon claims job: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps(
                {
                    "message": "Job failed",
                    "error": str(e),
                    "performance": performance_metrics,
                    "stats": stats.model_dump(),
                }
            ),
        }


if __name__ == "__main__":
    event = {}
    context = {}
    handler(event, context)
