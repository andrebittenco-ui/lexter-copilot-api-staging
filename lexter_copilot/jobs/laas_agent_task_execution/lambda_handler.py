import json
from typing import Dict

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.jobs.laas_agent_task_execution.logic import process_task_execution_candidates


def handler(event: Dict, context: Dict) -> Dict:
    """Lambda handler for agent task execution job."""
    logger.info("Starting agent task execution job")

    try:
        # Check feature flag
        if not get_feature_flag_bool(feature_flags.FUP_AGENT_TASK_EXECUTION):
            logger.info("Feature flag FUP_AGENT_TASK_EXECUTION is disabled, skipping job")
            return {
                "statusCode": 200,
                "body": json.dumps(
                    {
                        "message": "Job skipped - feature flag disabled",
                        "feature_flag": feature_flags.FUP_AGENT_TASK_EXECUTION,
                    }
                ),
            }

        # Process task execution candidates
        stats = process_task_execution_candidates()

        logger.info(f"Agent task execution job completed successfully: {stats.model_dump()}")

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Agent task execution job completed successfully",
                    "stats": stats.model_dump(),
                }
            ),
        }

    except Exception as e:
        logger.error(f"Error in agent task execution job: {str(e)}")
        return {
            "statusCode": 500,
            "body": json.dumps(
                {
                    "message": "Job failed",
                    "error": str(e),
                }
            ),
        }


if __name__ == "__main__":
    event = {}
    context = {}
    handler(event, context)
