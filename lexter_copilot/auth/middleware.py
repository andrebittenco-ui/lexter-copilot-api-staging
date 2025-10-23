from typing import Optional

import httpx
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from lexter_copilot.auth.firebase_service import firebase_service
from lexter_copilot.auth.schemas import AuthorizedAdminContext, AuthorizedLaasUserContext, AuthorizedUserContext
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.users_api import users_api

security = HTTPBearer()


class BaseAuthMiddleware:
    """Base class for authentication middlewares with common functionality."""

    def __init__(self):
        self.logger = logger

    def _extract_token_from_credentials(self, credentials: HTTPAuthorizationCredentials) -> str:
        """Extract token from FastAPI HTTPAuthorizationCredentials.

        FastAPI's HTTPBearer already handles the 'Bearer ' prefix, so credentials.credentials
        contains only the token value.
        """
        if not credentials or not credentials.credentials:
            raise HTTPException(status_code=401, detail="Missing authorization token")

        return credentials.credentials.strip()


class AdminAuthMiddleware(BaseAuthMiddleware):
    """Middleware for authenticating admin users accessing the API."""

    async def __call__(self, request: Request, credentials: HTTPAuthorizationCredentials = Depends(security)):
        try:
            token = self._extract_token_from_credentials(credentials)

            # Note: Admin tokens may have legacy format with ":" separator
            # This handles cases where the token format is "prefix:actual_token"
            # FastAPI's HTTPBearer should handle the "Bearer " prefix, but admin tokens
            # might have additional formatting that needs to be stripped
            if ":" in token:
                token = token.split(":")[1]

            # Decode token for debugging
            try:
                decoded_token = jwt.decode(token, options={"verify_signature": False})
                self.logger.debug("Admin token decoded successfully", extra={"decoded_token": decoded_token})
            except Exception as e:
                self.logger.warning(f"Failed to decode admin token: {str(e)}")

            # First get user email from admin authorization
            async with httpx.AsyncClient() as client:
                admin_response = await client.get(
                    f"{cfg.external_services.ADMIN_URL}/authorizations/admin",
                    headers={"Authorization": f"Bearer {token}"},
                )

                if admin_response.status_code != 200:
                    raise HTTPException(status_code=403, detail="Unauthorized")

                admin_data = admin_response.json()

                # Now get company ID using the admin user endpoint
                user_response = await client.get(
                    f"{cfg.external_services.ADMIN_URL}/admin/users",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"userId": admin_data["userId"]},
                )

                if user_response.status_code != 200:
                    raise HTTPException(status_code=403, detail="Failed to get user details")

                user_data = user_response.json()
                self.logger.info(
                    "Admin user authenticated successfully", extra={"user_id": admin_data["userId"], "company_id": user_data.get("companyId")}
                )

                request.state.auth_context = AuthorizedAdminContext(token=token, user_id=admin_data["userId"])

        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(f"Admin authorization failed: {str(e)}")
            raise HTTPException(status_code=403, detail="Unauthorized")


class UserAuthMiddleware(BaseAuthMiddleware):
    """Middleware for authenticating regular users accessing the API.

    Validates user tokens, extracts user information, and sets up the auth context.
    Supports both Bearer token and legacy token formats.
    """

    REQUIRED_AUTH_FIELDS = ["userId", "companyId", "companyName", "userEmail", "userName", "userAcceptedTermsOfUse", "isCompanyAdmin"]

    async def _get_company_id_from_token(self, token: str, company_id: Optional[str]) -> Optional[str]:
        """Extract company_id from token if not provided."""
        try:
            decoded_token = jwt.decode(token, options={"verify_signature": False})
            if not company_id and "email" in decoded_token:
                company_id = users_api.get_company_id_by_email(decoded_token["email"])
                self.logger.debug("Retrieved company_id from email", extra={"company_id": company_id})
            return company_id
        except Exception as e:
            self.logger.warning(f"Failed to decode user token: {str(e)}")
            return company_id

    async def _validate_auth_response(self, data: dict) -> None:
        """Validate that all required fields are present in the auth response."""
        missing_fields = [field for field in self.REQUIRED_AUTH_FIELDS if field not in data]
        if missing_fields:
            self.logger.error("Authorization response missing required fields", extra={"missing_fields": missing_fields})
            raise HTTPException(status_code=403, detail=f"Missing required fields: {', '.join(missing_fields)}")

    async def __call__(
        self,
        request: Request,
        credentials: HTTPAuthorizationCredentials = Depends(security),
        company_id: Optional[str] = None,
    ):
        """Handle user authentication and context setup."""
        try:
            token = self._extract_token_from_credentials(credentials)
            if not token:
                raise HTTPException(status_code=403, detail="Invalid token")

            # Handle tokens with legacy format with ":" separator (e.g., "firebase:actual_token")
            # This handles cases where the token format is "prefix:actual_token"
            # FastAPI's HTTPBearer should handle the "Bearer " prefix, but user tokens
            # might have additional formatting that needs to be stripped
            if ":" in token:
                token = token.split(":")[1]

            company_id = await self._get_company_id_from_token(token, company_id)

            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": f"Bearer {token}",
                    "x-source": "websocket-server",
                    "x-company-product": "COPILOT",
                    "x-lexter-origin": "copilot-app",
                }

                if company_id:
                    headers["x-company-id"] = company_id

                auth_url = f"{cfg.external_services.ADMIN_URL}/authorizations/products"
                self.logger.debug("Making authorization request", extra={"auth_url": auth_url})

                response = await client.get(auth_url, headers=headers, timeout=10.0)

                if response.status_code != 200:
                    raise HTTPException(status_code=403, detail="Unauthorized")

                data = response.json()
                await self._validate_auth_response(data)

                request.state.auth_context = AuthorizedUserContext(
                    user_id=data["userId"],
                    company_id=data["companyId"],
                    company_name=data["companyName"],
                    user_email=data["userEmail"],
                    user_name=data["userName"],
                    user_accepted_terms_of_use=data["userAcceptedTermsOfUse"],
                    is_company_admin=data["isCompanyAdmin"],
                )

                self.logger.info(
                    "User authenticated successfully",
                    extra={"user_id": data["userId"], "company_id": data["companyId"], "is_company_admin": data["isCompanyAdmin"]},
                )

        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(f"User authorization failed: {str(e)}")
            raise HTTPException(status_code=403, detail="Unauthorized")


class LaasUserAuthMiddleware(BaseAuthMiddleware):
    """Middleware for authenticating LaaS users accessing the API using Firebase.

    Validates Firebase JWT tokens, extracts user information, and sets up the auth context.
    """

    async def __call__(
        self,
        request: Request,
        credentials: HTTPAuthorizationCredentials = Depends(security),
    ):
        """Handle LaaS user authentication and context setup."""
        try:
            # FastAPI's HTTPBearer already handles the 'Bearer ' prefix
            # so credentials.credentials contains only the token
            token = self._extract_token_from_credentials(credentials)

            if not token:
                self.logger.error("Empty token after extraction")
                raise HTTPException(status_code=401, detail="Invalid token")

            self.logger.debug("Attempting to decode Firebase token")
            decoded_token = firebase_service.authorize(token)
            self.logger.debug("Firebase token decoded successfully", extra={"decoded_claims": decoded_token})

            try:
                request.state.auth_context = AuthorizedLaasUserContext(**decoded_token)
            except Exception as e:
                self.logger.error(
                    "Firebase token missing required claims",
                    extra={"decoded_token": decoded_token, "validation_error": str(e), "required_fields": ["sub", "userId", "name", "email"]},
                )
                raise HTTPException(status_code=401, detail=f"Token missing required claims: {str(e)}")

            self.logger.info(
                "LaaS user authenticated successfully via Firebase", extra={"user_id": decoded_token["userId"], "uid": decoded_token["sub"]}
            )

        except HTTPException:
            raise
        except Exception as e:
            self.logger.error(
                "LaaS user authorization failed",
                extra={"error": str(e), "error_type": type(e).__name__, "stack_trace": getattr(e, "__traceback__", None)},
            )
            raise HTTPException(status_code=401, detail="Unauthorized")


if __name__ == "__main__":
    token = "eyJhbGciOiJSUzI1NiIsImtpZCI6ImE0YTEwZGVjZTk4MzY2ZDZmNjNlMTY3Mjg2YWU5YjYxMWQyYmFhMjciLCJ0eXAiOiJKV1QifQ.eyJuYW1lIjoiTHVjYXMgS2F3YXpvaSIsInVzZXJJZCI6IjY4MzRhOTRlMGVjZTUzZWU0NDY0MDllMCIsImVtYWlsIjoibHVjYXNAbGV4dGVyLmFpIiwiaXNzIjoiaHR0cHM6Ly9zZWN1cmV0b2tlbi5nb29nbGUuY29tL3N0YWdpbmctNDUzMzEyIiwiYXVkIjoic3RhZ2luZy00NTMzMTIiLCJhdXRoX3RpbWUiOjE3NTAyNTY3MzIsInVzZXJfaWQiOiJoZ1pSRmoySG5iWTREemd1RlZBc0hLd1JuMHcyIiwic3ViIjoiaGdaUkZqMkhuYlk0RHpndUZWQXNIS3dSbjB3MiIsImlhdCI6MTc1MDI2NTQzMywiZXhwIjoxNzUwMjY5MDMzLCJlbWFpbF92ZXJpZmllZCI6dHJ1ZSwiZmlyZWJhc2UiOnsiaWRlbnRpdGllcyI6eyJlbWFpbCI6WyJsdWNhc0BsZXh0ZXIuYWkiXX0sInNpZ25faW5fcHJvdmlkZXIiOiJwYXNzd29yZCJ9fQ.XD2sqBQdDeVg6gkbXE795neD_CpF1dyvzRccu3TS-vVpxqRQ2OP4Mf3k76u-3GkKvzckXZzy6Dd_Hd1YVKzv90eQBwglf_Cas5yF8BOlsKk555rLvSVfVBoAhnM6UfAFjmsTZIFlYId3-Njnbw30_C2zq-AktV6mmoiZ7kVI9eRf2Ag5Xo7yE2JWx4hK1Gfsm2f77KwH3tLT1cR4HOUg9Z8bFyng6TmqAr4VU5DWiirOXF6PpF6fLU6jA-tvPYHesKDlXzn8bzihbA_nUA2ob3ySxseZ7nH8XD_nMwWcbxjYTx_KJcsL4JuxCCtQvdoqUnJIsO14Q3kImaMhjA9Vmw"
