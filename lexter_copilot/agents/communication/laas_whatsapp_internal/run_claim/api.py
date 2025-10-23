"""API utilities for WhatsApp Claim Simulator."""

import time

from rich.console import Console

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.conversations import MessageType


def post_user_message_to_laas(
    claim_id: str,
    message_text: str,
    console: Console,
    max_retries: int = 3,
) -> bool:
    """
    Post a user message to LAAS Core API using the simulate requester message endpoint.

    Args:
        claim_id: Claim ID in LAAS Core API
        message_text: Text content of the message
        console: Rich console for logging
        max_retries: Maximum number of retry attempts

    Returns:
        bool: True if successful, False otherwise
    """
    for attempt in range(max_retries):
        try:
            # Show posting indicator
            if console and attempt == 0:
                console.print("[dim]📤 Posting user message to LAAS Core API...[/dim]", style="cyan")

            logger.info(laas_client.auth_token)
            # Use the simulate_requester_message method from LAAS Core API
            laas_client.simulate_requester_message(
                claim_id=claim_id,  # phone_number is actually claim_id in this context
                body=message_text,
                skip_ai_trigger=True,
                type=MessageType.TEXT,
            )

            if console:
                console.print("[dim]✅ User message posted successfully to LAAS Core API[/dim]", style="cyan")

            logger.info("User message posted successfully to LAAS Core API")
            return True

        except Exception as e:
            attempt_info = f" (attempt {attempt + 1}/{max_retries})" if max_retries > 1 else ""

            if console:
                console.print(f"[dim]❌ Failed to post user message to LAAS Core API{attempt_info}: {e}[/dim]", style="red")

            logger.error(f"Failed to post user message to LAAS Core API{attempt_info}: {e}")

            # If this was the last attempt, return False
            if attempt == max_retries - 1:
                if console:
                    console.print(f"[dim]⚠️  Giving up after {max_retries} attempts. User message not posted to API.[/dim]", style="yellow")
                return False

            # Brief pause before retry
            time.sleep(1)

    return False
