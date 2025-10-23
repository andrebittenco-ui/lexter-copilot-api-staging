from typing import Any, Dict, Tuple

from aws_lambda_powertools.utilities.typing import LambdaContext

from lexter_copilot.core.app_logger import Logger, logger
from lexter_copilot.schemas.step_functions import BaseLambdaPayload


def init_handler(event: Dict[str, Any], context: LambdaContext) -> Tuple[BaseLambdaPayload, Logger]:
    """Initialize Lambda handler with logging and event parsing.

    Args:
        event: Raw Lambda event dictionary
        context: Lambda context object

    Returns:
        Tuple containing parsed payload and configured logger
    """
    # When LOG_FORMAT is not "lambda", logger.registered_formatter is None
    # So we need to use info() instead of append_keys() methods
    logger.info("Starting handler initialization")

    # Set correlation ID only if we have a request ID (Lambda environment)
    if hasattr(context, "aws_request_id") and logger.registered_formatter is not None:
        logger.set_correlation_id(context.aws_request_id)

    try:
        base_payload = BaseLambdaPayload.model_validate(event)
        logger.info("Successfully parsed event payload")

        # Add execution context only if Context exists in payload (Lambda environment)
        if hasattr(base_payload, "Context") and logger.registered_formatter is not None:
            execution_context = base_payload.Context
            logger.append_keys(exec_name=execution_context.Execution.Name, stt_mch_name=execution_context.StateMachine.Name)

        return base_payload, logger

    except Exception as e:
        logger.error(f"Failed to parse event payload: {str(e)}")
        raise
