from datetime import datetime
from typing import Dict, Union
from uuid import uuid4

from pydantic import Field, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas import DynamoItem, keys


class TicketDB(DynamoItem):
    """Case model for database storage"""

    id: str = Field(default_factory=lambda: f"{int(datetime.now().timestamp())}_{uuid4().hex[:22]}")
    ticket_id: str
    created_at: datetime = Field(default_factory=datetime.now)

    company_id: str
    applicant_phone_number: str
    metadata: Dict[str, Union[dict, str]] = {}

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "TicketDB":
        if isinstance(self.created_at, str):
            self.created_at = datetime.fromisoformat(self.created_at)

        """Sets the pk and sk fields if they are not set."""
        ticket_keys = keys.ticket(self.ticket_id, self.created_at, self.company_id, self.applicant_phone_number)
        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, ticket_keys[k])
        return self
