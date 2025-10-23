from typing import Optional

from pydantic import SecretStr

from lexter_copilot.core.config import SecretBase


class PartnerConfig(SecretBase):
    """Schema for partner information."""

    company_id: str
    partner_id: str
    name: Optional[str] = None
    description: Optional[str] = None
    partner_info: str
    crew_override: Optional[str] = None
    initial_message: Optional[str] = None
    enabled_for_fup_administrative_case: Optional[bool] = False
    alternative_number_msg: Optional[str] = None

    AUTENTIQUE_API_SECRET_ARN: Optional[str] = None
    AUTENTIQUE_API_SECRET_KEY: Optional[SecretStr] = None
