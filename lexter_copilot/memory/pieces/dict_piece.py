"""Dictionary-based memory piece implementation."""

import json
from textwrap import dedent
from typing import Any, Dict, Literal

from lexter_copilot.memory.base import BaseMemoryPiece
from lexter_copilot.memory.enums import MemoryKey
from lexter_copilot.simple_utils import flatten_multiline_text


class DictMemoryPiece(BaseMemoryPiece):
    """Memory piece that uses static data from a dictionary."""

    data: Dict[str, Any]
    format_preferred: Literal["json", "text"] = "text"
    _is_loaded: bool = True

    def load(self) -> None:
        """No-op since data is already loaded."""
        pass

    def get_info(self) -> str:
        """Format dictionary data into a readable string representation."""
        # Use info_header if provided, otherwise use key
        display_header = self.info_header if self.info_header else (self.key.value if isinstance(self.key, MemoryKey) else self.key)

        # Standard format for multi-item dictionaries
        if self.format_preferred == "json":
            formatted_data = json.dumps(self.data, indent=2)
        else:
            formatted_data = "\n".join([f"{k}: {flatten_multiline_text(v)}" for k, v in self.data.items()])

        return dedent(
            f"""
{display_header}:
```
{formatted_data}
```
"""
        ).strip()
