from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import keys
from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
# from lexter_copilot.external_services.laas_core.schemas.claims import BenefitType, ClaimType
from lexter_copilot.schemas.base import BaseModel_, DynamoItem


class SocialSecurityClassificationFields(BaseModel_):
    legal_matter_type: Optional[str] = None
    legal_matter_category: Optional[str] = None
    justification: Optional[str] = None


# class SocialSecurityClassificationFields(BaseModel_):
#     legal_matter_type: Optional[BenefitType] = None
#     legal_matter_category: Optional[ClaimType] = None
#     justification: Optional[str] = None


class SocialSecurityClassificationDB(DynamoItem, SocialSecurityClassificationFields):
    """Social Security classification model for database storage"""

    partner_id: str
    claim_id: str
    timestamp: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def _set_keys(self) -> "SocialSecurityClassificationDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly."""
        social_security_keys = keys.social_security_classification(
            partner_id=self.partner_id,
            claim_id=self.claim_id,
            legal_matter_type=self.legal_matter_type,
            timestamp=self.timestamp,
        )
        self.pk = social_security_keys[PK]
        self.sk = social_security_keys[SK]
        self.gsi1_pk = social_security_keys[GSI1_PK]
        self.gsi1_sk = social_security_keys[GSI1_SK]
        return self


class AgentInput(BaseModel):
    partner_id: str
    claim_id: str
