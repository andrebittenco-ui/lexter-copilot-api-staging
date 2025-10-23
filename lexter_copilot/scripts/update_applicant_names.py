"""Script to update applicant names in the Copilot API.

Example data format:
company_id,applicant_phone_number,new_name
6716d7fd0af2dae4d1e60511,5511950206297,Lucasss Key Kawazoi
67bc9f8b38430bcc74d5b31d,5511950206297,Lucasss Key Kawazoi
"""

import csv
import sys
from pathlib import Path
from typing import Any, Dict, List

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.copilot_api.api_client import CopilotApi


def load_applicants_data(file_path: Path) -> List[Dict[str, Any]]:
    """Load applicant data from a CSV file."""
    try:
        applicants = []
        with open(file_path, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                applicants.append(
                    {
                        "company_id": row["company_id"],
                        "applicant_phone_number": row["applicant_phone_number"],
                        "name": row["new_name"].strip(),
                    }
                )

        if not applicants:
            raise ValueError("No applicant data found in the CSV file")

        return applicants
    except FileNotFoundError:
        logger.error(f"CSV file not found: {file_path}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error loading CSV file: {e}")
        sys.exit(1)


def update_applicant_names(applicants_data: List[Dict[str, Any]]) -> None:
    """Update applicant names in the Copilot API."""
    copilot_api = CopilotApi(
        api_url=cfg.external_services.COPILOT_API_URL,
        auth_token=cfg.secrets.COPILOT_API_SECRET_KEY.get_secret_value(),
    )

    success_count = 0
    error_count = 0

    # applicant = applicants_data[0]
    for applicant in applicants_data:
        company_id = applicant["company_id"]
        phone_number = applicant["applicant_phone_number"]
        name = applicant["name"]

        try:
            # current_applicant = copilot_api.get_applicant_by_phone_number(phone_number=phone_number, company_id=company_id)

            logger.info(f"Updating applicant name for {phone_number} to '{name}'")
            result = copilot_api.patch_applicant_info(
                phone_number=phone_number,
                company_id=company_id,
                name=name,
                overwrite=True,
            )

            if result.get("status_code") == 200:
                success_count += 1
            else:
                logger.error(f"Failed to update {phone_number}: {result.get('text')}")
                error_count += 1
        except Exception as e:
            logger.error(f"Error updating applicant {phone_number}: {e}")
            error_count += 1

    logger.info(f"Update completed. Success: {success_count}, Errors: {error_count}")


def main(input_file: Path) -> None:
    """Main function to run the script."""
    applicants_data = load_applicants_data(input_file)
    update_applicant_names(applicants_data)


if __name__ == "__main__":
    input_file = Path("/workspaces/lexter-copilot-api/lexter_copilot/scripts/data/update_applicant_names.csv")
    assert input_file.exists(), f"File not found: {input_file}"
    main(input_file)
