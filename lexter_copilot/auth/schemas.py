from typing import List

from pydantic import BaseModel, Field


class TermsOfUse(BaseModel):
    version: str
    date: str


class AuthorizedAdminContext(BaseModel):
    token: str
    user_id: str


class AuthorizedUserContext(BaseModel):
    user_id: str
    company_id: str
    company_name: str
    user_email: str
    user_name: str
    user_accepted_terms_of_use: List[TermsOfUse]
    is_company_admin: bool


class AuthorizedLaasUserContext(BaseModel):
    uid: str = Field(alias="sub")
    user_id: str = Field(alias="userId")
    name: str
    email: str
