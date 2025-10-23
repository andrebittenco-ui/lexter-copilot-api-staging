from datetime import datetime
from typing import Any, Dict, Optional

import pytz

from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class CurrentDateMemoryPiece(BaseMemoryPiece):
    """Memory piece that provides the current date and time information."""

    def __init__(
        self,
        execution_timestamp: Optional[str] = None,
        date: Optional[datetime] = None,
        timezone_name: str = "America/Sao_Paulo",
        *args,
        **kwargs,
    ):
        super().__init__(
            key=MemoryKey.CURRENT_DATE,
            execution_timestamp=execution_timestamp,
            *args,
            **kwargs,
        )
        self.timezone_name = timezone_name
        self._timezone = pytz.timezone(timezone_name)
        self.date = date if date else datetime.now(self._timezone)

    @property
    def timezone(self):
        """Get timezone object from timezone name."""
        return pytz.timezone(self.timezone_name)

    def get_info(self) -> str:
        """Returns formatted date and time information with period of day."""
        hour = self.date.hour

        if 5 <= hour < 12:
            period = "manhã"
        elif 12 <= hour < 18:
            period = "tarde"
        elif 18 <= hour < 22:
            period = "noite"
        else:
            period = "madrugada"

        formatted_date = self.date.strftime("%Y-%m-%d %H:%M:%S")
        return f"DATA ATUAL: {formatted_date} - Período: {period}"

    def get_info_dict(self) -> Dict[str, Any]:
        """Returns date information as a dictionary."""
        return {
            "date": self.date.strftime("%d/%m/%Y"),
            "time": self.date.strftime("%H:%M"),
            "datetime": self.date.isoformat(),
        }


if __name__ == "__main__":
    current_date = CurrentDateMemoryPiece()
    print(current_date.get_info())
    print(current_date.get_info_dict())

    print(current_date.model_dump_json())
