import json

import requests

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.base import BaseApi


class CopilotApi(BaseApi):
    def __init__(
        self,
        api_url: str,
        auth_token: str,
        **kwargs,
    ):
        super().__init__(api_url, auth_token, **kwargs)

    def get_cases_by_phone_number(
        self,
        phone_number: str,
        company_id: str,
    ) -> dict:
        """
        Get Case data based on the user's phone number and company ID.

        Args:
            phone_number (str): The user's phone number.
            company_id (str): The company ID.

        Returns:
            dict: The dictionary of Cases.
        """
        params = {
            "phoneNumber": phone_number,
            "companyId": company_id,
        }
        return self.request("get", "internal/cases/by-phone-number", params=params)

    def get_case_detail(
        self,
        case_id: str,
        company_id: str,
    ) -> dict:
        """
        Get the details of a specific case.

        Args:
            case_id (str): The case ID.
            company_id (str): The company ID.

        Returns:
            dict: The details of the case.
        """
        params = {"companyId": company_id}
        return self.request("get", f"internal/cases/{case_id}/full", params=params)

    def update_case_summary(
        self,
        case_id: str,
        company_id: str,
        party_identification: str,
        legal_area: str,
        facts: str,
        documentation_and_evidence: str,
        legal_questions: str,
        recommendations: str,
        conclusion: str,
    ) -> dict:
        """Update the summary of a case."""
        data = {
            "companyId": company_id,
            "partyIdentification": party_identification,
            "legalArea": legal_area,
            "facts": facts,
            "documentationAndEvidence": documentation_and_evidence,
            "legalQuestions": legal_questions,
            "recommendations": recommendations,
            "conclusion": conclusion,
        }

        return self.request("put", f"internal/cases/internal/{case_id}", data=data)

    def get_applicant_by_phone_number(self, phone_number: str, company_id: str = cfg.DEFAULT_COMPANY_ID) -> dict:
        """Get applicant data by phone number and company ID."""
        params = {
            "phoneNumber": phone_number,
            "companyId": company_id,
        }

        return self.request("get", "internal/applicants/by-phone-number", params=params)

    def get_applicants(self, company_id: str = cfg.DEFAULT_COMPANY_ID) -> dict:
        """Get applicant data for a specific company."""

        params = {"companyId": company_id}

        return self.request("get", "internal/applicants/", params=params)

    def patch_applicant_info(
        self,
        phone_number: str,
        company_id: str,
        name: str = None,
        marital_status: str = None,
        occupation: str = None,
        cpf: str = None,
        rg: str = None,
        email: str = None,
        street_name: str = None,
        house_number: str = None,
        neighborhood: str = None,
        zip_code: str = None,
        city: str = None,
        state: str = None,
        overwrite: str = None,
    ) -> dict:
        """
        Patch Applicant data based on the phone number and company ID.
        """
        # Initialize with required fields
        data = {
            "companyId": company_id,
            "phoneNumber": phone_number,
        }

        # Add optional fields if they're not None
        optional_fields = {
            "name": name,
            "maritalStatus": marital_status,
            "occupation": occupation,
            "cpf": cpf,
            "rg": rg,
            "email": email,
            "streetName": street_name,
            "houseNumber": house_number,
            "neighborhood": neighborhood,
            "zipCode": zip_code,
            "city": city,
            "state": state,
            "overwrite": overwrite,
        }

        # Update data with non-None values
        data.update({key: value for key, value in optional_fields.items() if value is not None})

        try:
            # Convert dict to JSON string before sending
            json_data = json.dumps(data)

            response = self.request("patch", "internal/applicants/by-phone-number", data=json_data)

            if response:
                return {"status_code": 200, "text": "Dados atualizados com sucesso."}

        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed when patching applicant info: {str(e)}")
            # Return dict with error info for register_applicant_info
            return {"status_code": 500, "text": f"Failed to connect to server: {str(e)}"}
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse response JSON: {str(e)}")
            return {"status_code": 500, "text": "Invalid JSON response from server"}
