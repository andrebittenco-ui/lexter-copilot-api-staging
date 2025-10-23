import json
from datetime import datetime
from typing import Any, Optional

from pydantic import Field, field_validator

from lexter_copilot.schemas.base import HeaderArgs


class Event(HeaderArgs):
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    external_id: Optional[str] = None  # Id do step function
    action: Optional[str] = None
    sub_action: Optional[str] = None
    payload: Optional[dict] = None
    retry_count: Optional[int] = None

    @field_validator("payload", mode="before")
    def load_payload(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

    def model_dump_json(self, **kwargs: Any) -> str:
        d = json.loads(super().model_dump_json(**kwargs))
        if "payload" in d and isinstance(d["payload"], dict):
            d["payload"] = json.dumps(d["payload"])
        return json.dumps(d)

    def model_dump(self, **kwargs: Any) -> dict:
        return json.loads(self.model_dump_json(**kwargs))
