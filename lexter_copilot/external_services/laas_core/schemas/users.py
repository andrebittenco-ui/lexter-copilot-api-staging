"""User schemas for LAAS Core API.

This module uses BaseModel_ from lexter_copilot.schemas.base for request schemas,
which provides enhanced functionality over standard Pydantic BaseModel:

- Automatic timezone suffix handling ('Z' for UTC datetimes)
- Built-in to_api_json() method for API-ready JSON serialization
- model_dump_for_api() convenience method with common API settings
- populate_by_name = True by default for maximum compatibility

Example usage:
    request = CreateUserRequest(
        name="João Silva",
        email="joao@example.com",
        role=UserRole.PARTNER_USER
    )

    # Automatically handles alias conversion and JSON serialization
    json_data = request.to_api_json()  # Ready for API POST request
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field

from lexter_copilot.schemas.base import BaseModel_


class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class UserRole(str, Enum):
    LEXTER_USER = "lexter_user"
    PARTNER_USER = "partner_user"


class PartnershipType(str, Enum):
    LEXTER_OPERATED = "lexter_operated"
    PARTNER_OPERATED = "partner_operated"


class User(BaseModel):
    user_id: str = Field(alias="userId")
    name: str
    email: EmailStr
    status: UserStatus
    is_active: bool = Field(alias="isActive")
    created_at: datetime = Field(alias="createdAt")
    updated_at: datetime = Field(alias="updatedAt")
    role: UserRole
    partner_id: Optional[str] = Field(alias="partnerId", default=None)
    slack_id: Optional[str] = Field(alias="slackId", default=None)
    reset_link: Optional[str] = Field(alias="resetLink", default=None)
    partnership_type: Optional[PartnershipType] = Field(alias="partnershipType", default=None)


class CreateUserRequest(BaseModel_):
    name: str = Field(min_length=1)
    email: EmailStr
    role: UserRole
    partner_id: Optional[str] = Field(alias="partnerId", default=None)
    slack_id: Optional[str] = Field(alias="slackId", default=None)


class UpdateUserRequest(BaseModel_):
    name: Optional[str] = Field(min_length=1, default=None)
    email: Optional[EmailStr] = None
    status: Optional[UserStatus] = None
    role: Optional[UserRole] = None
    partner_id: Optional[str] = Field(alias="partnerId", default=None)
    slack_id: Optional[str] = Field(alias="slackId", default=None)


class Pagination(BaseModel):
    page: int
    limit: int
    total_items: int = Field(alias="totalItems")
    total_pages: int = Field(alias="totalPages")


class GetUsersParams(BaseModel):
    page: Optional[str] = None
    limit: Optional[str] = None
    sort: Optional[str] = None
    status: Optional[str] = None
    search: Optional[str] = None
    role: Optional[str] = None
    partner_id: Optional[str] = Field(alias="partnerId", default=None)


class UsersListResponse(BaseModel):
    data: List[User]
    pagination: Pagination
