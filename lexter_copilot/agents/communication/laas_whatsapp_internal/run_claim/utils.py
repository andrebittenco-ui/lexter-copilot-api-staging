"""Utility functions for WhatsApp Chat Simulator."""

import json
import logging
import os

from lexter_copilot.core.app_logger import logger


def setup_colorful_logging():
    """Set up colorful logging using Rich."""
    from rich.console import Console
    from rich.logging import RichHandler

    # Override environment variable for logger configuration
    os.environ["LOG_FORMAT"] = "rich"

    # Create console with custom styling
    console = Console(force_terminal=True, width=120)

    # Configure Rich handler with custom formatting
    handler = RichHandler(
        markup=True, rich_tracebacks=True, console=console, show_time=True, show_level=True, show_path=False, enable_link_path=False
    )

    # Remove all existing handlers and add our custom handler
    logger.handlers.clear()
    logger.addHandler(handler)

    # Set level to INFO by default for chat sessions
    logger.setLevel(logging.INFO)


def format_chat_message(from_role: str, message: str) -> str:
    """Format a chat message for the history."""
    return json.dumps(
        {
            "from": from_role,
            "body": message,
            "type": "text",
            "isForwarded": False,
        }
    )
