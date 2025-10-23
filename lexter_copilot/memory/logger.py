"""Memory-specific logging utilities."""

from typing import Any

from lexter_copilot.core.app_logger import logger
from lexter_copilot.memory.enums import MemoryKey


class MemoryLogger:
    """Logger for memory pieces with consistent formatting."""

    def __init__(self, memory_piece: Any):
        self.memory_piece = memory_piece

    def _format_message(self, message: str) -> str:
        """Format log message with memory piece context."""
        memory_type = self.memory_piece.key.value if isinstance(self.memory_piece.key, MemoryKey) else self.memory_piece.key
        return f"[{memory_type}] {message}"

    def info(self, message: str) -> None:
        """Log an info message."""
        logger.info(self._format_message(message))

    def error(self, message: str) -> None:
        """Log an error message."""
        logger.error(self._format_message(message))

    def warning(self, message: str) -> None:
        """Log a warning message."""
        logger.warning(self._format_message(message))

    def debug(self, message: str) -> None:
        """Log a debug message."""
        logger.debug(self._format_message(message))
