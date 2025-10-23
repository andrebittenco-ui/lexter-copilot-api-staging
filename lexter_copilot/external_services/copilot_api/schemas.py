from typing import Optional

from pydantic import BaseModel, Field


class Applicant(BaseModel):
    """Schema for applicant data from Copilot API."""

    id: str
    company_id: str = Field(alias="companyId")
    name: str
    phone_number: Optional[str] = Field(default=None, alias="phoneNumber")
    marital_status: Optional[str] = Field(default=None, alias="maritalStatus")
    occupation: Optional[str] = None
    rg: Optional[str] = None
    cpf: Optional[str] = None
    email: Optional[str] = None
    street_name: Optional[str] = Field(default=None, alias="streetName")
    house_number: Optional[str] = Field(default=None, alias="houseNumber")
    zip_code: Optional[str] = Field(default=None, alias="zipCode")
    city: Optional[str] = None
    state: Optional[str] = None
    profile_picture_url: Optional[str] = Field(default=None, alias="profilePictureUrl")
    last_modified_at: Optional[str] = Field(default=None, alias="lastModifiedAt")
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    whatsapp_name: Optional[str] = Field(default=None, alias="whatsappName")
    response_name: Optional[str] = Field(default=None, alias="responseName")
    active: Optional[bool] = None

    class Config:
        populate_by_name = True
