from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class ActivityArea(str, Enum):
    SOCIAL_SECURITY = "SOCIAL_SECURITY"


class Partner(BaseModel):
    partner_id: str = Field(alias="partnerId")
    name: str
    cnpj: str
    activity_areas: List[ActivityArea] = Field(alias="activityAreas")
    is_active: bool = Field(alias="isActive")
