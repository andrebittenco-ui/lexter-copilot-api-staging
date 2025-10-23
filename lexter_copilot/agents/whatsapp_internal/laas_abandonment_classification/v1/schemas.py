from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1 import keys
from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas.base import BaseModel_, DynamoItem


class LlmAbandonmentClassification(BaseModel_):
    """LLM model for abandoned claim classification"""

    reason: str
    reason_details: str


class AbandonClassification(BaseModel_):
    """Base model for abandoned claim classification"""

    partner_id: str
    claim_id: str
    reason: str
    reason_details: Optional[str] = None
    previous_lead_stage: Optional[str] = None
    abandonment_timestamp: Optional[datetime] = None
    last_applicant_event_timestamp: Optional[datetime] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    is_abandoned: bool = True


class AbandonClassificationDB(AbandonClassification, DynamoItem):
    """Abandonment classification model for database storage"""

    @model_validator(mode="after")
    def _set_keys(self) -> "AbandonClassificationDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly."""
        abandon_keys = keys.abandon_classification(
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            reason=self.reason,
            timestamp=self.timestamp,
        )
        self.pk = abandon_keys[PK]
        self.sk = abandon_keys[SK]
        self.gsi1_pk = abandon_keys[GSI1_PK]
        self.gsi1_sk = abandon_keys[GSI1_SK]
        return self


class AgentInput(BaseModel):
    partner_id: str
    claim_id: str
    previous_lead_stage: Optional[str] = None
    abandonment_timestamp: Optional[datetime] = None
    last_applicant_event_timestamp: Optional[datetime] = None


if __name__ == "__main__":
    dummy_abandon = AbandonClassificationDB(
        partner_id="684ad9c979804ce9e1e7ad71",
        claim_id="684b13e679804ce9e1e7ada3",
        reason="abandoned",
        reason_details="abandoned",
        previous_lead_stage="lead",
        last_applicant_event_timestamp=datetime.now(),
    )
    dummy_abandon.timestamp
    dummy_abandon.model_dump(exclude_none=True)
