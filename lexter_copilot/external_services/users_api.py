from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.base import BaseApi


class UsersApi(BaseApi):
    def __init__(self, api_url: str, auth_token: str, **kwargs):
        super().__init__(api_url, auth_token, **kwargs)

    def get_user(self, user_id: str):
        return self.request("get", f"users/{user_id}")

    def get_company(self, company_id: str):
        return self.request("get", f"companies/{company_id}")

    def get_company_id_by_email(self, email: str) -> Optional[str]:
        """Get company ID for a user by their email address"""
        try:
            response = self.request("get", "admin/users", params={"email": email})
            return response["user"]["companyId"]
        except Exception as e:
            logger.error(f"Error getting company ID by email: {e}")
            return None

    def try_append_user_company_info(
        self,
        msg_dict: dict,
        user_id: Optional[str],
        company_id: Optional[str],
    ) -> dict:
        user_id_str = user_id or "Unknown"
        user_email = self.try_get_user_email(user_id)
        company_id_str = company_id or "Unknown"
        company_name = self.try_get_company_name(company_id)
        msg_dict["user_company"] = f"{user_id_str} ({user_email}) | {company_id_str} ({company_name})"
        return msg_dict

    def try_get_user_email(self, user_id: Optional[str]) -> str:
        if not user_id:
            return "Unknown"
        try:
            return self.get_user(user_id)["email"]
        except Exception as e:
            logger.error(f"Error trying to get user email: {e}")
            return "Unknown"

    def try_get_company_name(self, company_id: Optional[str]) -> str:
        if not company_id:
            return "Unknown"
        try:
            company_dict = self.get_company(company_id)
            return company_dict["name"]
        except Exception as e:
            logger.error(f"Error trying to get company name: {e}")
            return "Unknown"


users_api = UsersApi(
    api_url=cfg.external_services.USERS_API_URL,
    auth_token=cfg.secrets.USERS_API_AUTH_SECRET_KEY.get_secret_value(),
)

if __name__ == "__main__":
    user_email = "lucas@lexter.ai"
    company_id = users_api.get_company_id_by_email(user_email)
    print(f"Company ID for {user_email}: {company_id}")
