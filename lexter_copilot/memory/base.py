"""Core memory management classes and utilities."""

import re
from typing import Any, Dict, List, Optional, Union
from urllib.parse import parse_qs

from pydantic import BaseModel

from lexter_copilot.memory.enums import MemoryKey
from lexter_copilot.memory.logger import MemoryLogger
from lexter_copilot.schemas.base import HeaderArgs


class BaseMemoryPiece(BaseModel):
    """Base class for all memory pieces."""

    key: Union[MemoryKey, str]
    info_header: Optional[str] = None
    execution_timestamp: Optional[float] = None
    header_args: HeaderArgs = HeaderArgs()
    _is_loaded: bool = False

    model_config = {"arbitrary_types_allowed": True, "extra": "allow"}

    def __init__(self, **data):
        super().__init__(**data)
        self._log: MemoryLogger = MemoryLogger(self)

    def load(self) -> None:
        """Load the memory piece from the database if needed."""
        raise NotImplementedError("Subclasses must implement this method.")

    def get_info(self) -> str:
        """Get a string representation of the memory piece to be used in the prompt."""
        raise NotImplementedError("Subclasses must implement this method.")

    def get_subfield_info(self, subfield: str, **kwargs) -> str:
        """Get a string representation of a specific subfield of the memory piece.

        Args:
            subfield: The name of the subfield to retrieve
            **kwargs: Additional parameters that may be supported by specific memory pieces

        Returns:
            Formatted string for the subfield, or empty string if not found
        """
        # Default implementation returns empty string
        # Subclasses should override this to provide subfield access
        return ""

    def get_available_subfields(self) -> List[str]:
        """Get list of available subfields for this memory piece.

        Returns:
            List of subfield names that can be accessed via get_subfield_info
        """
        # Default implementation returns empty list
        # Subclasses should override this to list their available subfields
        return []

    def replace_memory_placeholders(self, content: str) -> str:
        """
        Replace memory placeholders in text with content from this memory piece.

        This creates a temporary AgentMemory with only this piece for testing purposes.

        Args:
            content: The text containing placeholders.

        Returns:
            The text with placeholders replaced by memory content.
        """
        # Create temporary memory with only this piece for testing
        temp_memory = AgentMemory(pieces={self.key: self})
        return temp_memory.replace_memory_placeholders(content)


class AgentMemory(BaseModel):
    """Manager for memory pieces with placeholder replacement capabilities."""

    pieces: Dict[Union[MemoryKey, str], BaseMemoryPiece] = {}

    def get_piece(self, key: Union[MemoryKey, str]) -> Optional[BaseMemoryPiece]:
        """Retrieve a memory piece by key.

        Returns:
            The memory piece if found, None otherwise.
        """
        return self.pieces.get(key)

    def _parse_query_parameters(self, query_params: str) -> Dict[str, Any]:
        """Parse URL-style query parameters and convert types."""
        if not query_params:
            return {}

        parsed_query = parse_qs(query_params)
        parsed_params = {}

        for key, value_list in parsed_query.items():
            if len(value_list) == 1:
                value = value_list[0]
                # Try to convert to appropriate type
                if value.isdigit():
                    parsed_params[key] = int(value)
                elif value.lower() in ("true", "false"):
                    parsed_params[key] = value.lower() == "true"
                else:
                    parsed_params[key] = value
            else:
                parsed_params[key] = value_list

        return parsed_params

    def _get_memory_key(self, mem_key_str: str) -> Union[MemoryKey, str]:
        """Convert string to MemoryKey enum if possible, otherwise return as string."""
        try:
            return MemoryKey(mem_key_str)
        except ValueError:
            return mem_key_str

    def _get_content_from_memory_piece(
        self, mem_piece: BaseMemoryPiece, subfield: Optional[str] = None, parsed_params: Optional[Dict[str, Any]] = None
    ) -> str:
        """Get content from memory piece, handling subfields and parameters."""
        if parsed_params is None:
            parsed_params = {}

        if subfield:
            try:
                return mem_piece.get_subfield_info(subfield, **parsed_params)
            except TypeError:
                # If method doesn't support the parameters, fall back to default
                return mem_piece.get_subfield_info(subfield)
        else:
            try:
                return mem_piece.get_info(**parsed_params)
            except TypeError:
                # If method doesn't support the parameters, fall back to default
                return mem_piece.get_info()

    def _build_placeholder_string(self, mem_key_str: str, subfield: Optional[str] = None, query_params: Optional[str] = None) -> str:
        """Build the full placeholder string for replacement."""
        base = f"{{{{/memory/{mem_key_str}"

        if subfield:
            base += f"/{subfield}"

        if query_params:
            base += f"?{query_params}"

        base += "}}"
        return base

    def replace_memory_placeholders(self, content: str) -> str:
        """
        Replace memory placeholders in text with actual content.

        Supports simple placeholders: {{/memory/CLAIM_CFG}}
        hierarchical placeholders: {{/memory/CLAIM_CFG/benefit_classifications}}
        and placeholders with query parameters: {{/memory/LAAS_MESSAGES?last_n_messages=10}}

        Args:
            content: The text containing placeholders.

        Returns:
            The text with placeholders replaced by actual memory content.
        """
        # Pattern to capture memory key, optional subfield, and optional query parameters
        memory_pattern = r"\{\{/memory/([^/}?]+)(?:/([^}?]+))?(?:\?([^}]+))?\}\}"
        matches = re.findall(memory_pattern, content)

        for mem_key_str, subfield, query_params in matches:
            # Get memory key and piece
            mem_key = self._get_memory_key(mem_key_str)
            mem_piece = self.get_piece(mem_key)

            # Build placeholder string for replacement
            placeholder = self._build_placeholder_string(mem_key_str, subfield, query_params)

            if mem_piece:
                # Parse query parameters and get content
                parsed_params = self._parse_query_parameters(query_params)
                replacement_content = self._get_content_from_memory_piece(mem_piece, subfield, parsed_params)
                content = content.replace(placeholder, replacement_content)
            else:
                # If memory piece not found, remove the placeholder
                content = content.replace(placeholder, "")

        return content

    def get_pretty_summary(self) -> str:
        """Returns a formatted summary of all memory pieces with loading status."""
        summary_parts = []
        unloaded_pieces = []

        # Header with basic info
        summary_parts.append("🧠 Memory Summary 🧠")
        summary_parts.append("=" * 50)

        # Group memory pieces by type/category
        for key, piece in sorted(self.pieces.items(), key=lambda x: str(x[0])):
            # Get the key name for display
            key_name = key.value if isinstance(key, MemoryKey) else str(key)

            # Check if piece is loaded
            is_loaded = getattr(piece, "_is_loaded", None)
            load_status = "✅ Loaded" if is_loaded else "❌ Not loaded" if is_loaded is False else "⚠️ Unknown"

            if is_loaded is False:
                unloaded_pieces.append(key)

            # Create a formatted section for each memory piece
            piece_type = type(piece).__name__
            if hasattr(piece, "data") and isinstance(piece.data, dict):
                # For dictionary pieces, show key items
                summary_parts.append(f"📋 {key_name} [{load_status}]")

                # Get a preview of the data (first few items)
                data_preview = "\n   ".join([f"• {k}: {str(v)[:50] + '...' if len(str(v)) > 50 else v}" for k, v in list(piece.data.items())[:5]])

                # Add ellipsis if there are more items
                if len(piece.data) > 5:
                    data_preview += f"\n   • ... ({len(piece.data) - 5} more items)"

                summary_parts.append(f"   {data_preview}")
            else:
                # Generic handling for other memory piece types
                summary_parts.append(f"📄 {key_name}: {piece_type} [{load_status}]")

            summary_parts.append("-" * 40)

        # Add loading suggestions if needed
        if unloaded_pieces:
            summary_parts.append("\n📝 Loading Suggestions:")
            summary_parts.append("• Load all pieces: memory.load_all_pieces()")
            for key in unloaded_pieces:
                key_str = f"MemoryKey.{key.name}" if isinstance(key, MemoryKey) else f'"{key}"'
                summary_parts.append(f"• Load single piece: memory.get_piece({key_str}).load()")
            summary_parts.append("-" * 40)

        pretty_summary = "\n".join(summary_parts)
        return pretty_summary

    def load_all_pieces(self) -> None:
        """Load all pieces from the database."""
        for piece in self.pieces.values():
            piece.load()
