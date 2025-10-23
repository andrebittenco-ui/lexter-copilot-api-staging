import json
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str


class BaseModel_(BaseModel):
    """Enhanced Pydantic BaseModel with automatic data transformations for API compatibility.

    Improvements over standard BaseModel:
    - Automatic timezone suffix handling for datetime fields ('Z' for UTC)
    - Centralized data export transformations
    - Convenience method model_dump_for_api() with common API settings
    - Direct JSON serialization with to_api_json() including ensure_ascii=True
    - Built-in populate_by_name = True for maximum compatibility

    Use this for request schemas that need automatic data transformations,
    especially those containing datetime fields that need timezone suffixes.
    The to_api_json() method provides a one-stop solution for preparing data
    for API requests without manual json.dumps() calls.
    """

    model_config = {"populate_by_name": True}

    def model_dump(self, *args, apply_transformations: bool = False, **kwargs) -> dict:
        """Enhanced model_dump with optional automatic data transformations for API compatibility.

        Args:
            apply_transformations: Whether to apply automatic transformations (default: False)
            *args, **kwargs: Arguments passed to pydantic's model_dump
        """
        # Get the base dump using pydantic's model_dump_json for proper serialization
        json_data = self.model_dump_json(*args, **kwargs)
        data = json.loads(json_data, parse_float=Decimal)

        # Apply automatic transformations only if requested
        if apply_transformations:
            return self._apply_export_transformations(data)
        return data

    def _apply_export_transformations(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply automatic transformations to exported data for API compatibility.

        Current transformations:
        - Ensure datetime strings have proper timezone suffix ('Z' for UTC)
        - Can be extended for other API-specific transformations
        """
        if not isinstance(data, dict):
            return data

        transformed_data = {}

        for key, value in data.items():
            if isinstance(value, str) and self._is_datetime_string(value):
                # Ensure datetime strings have timezone suffix
                transformed_data[key] = self._ensure_timezone_suffix(value)
            elif isinstance(value, dict):
                # Recursively apply transformations to nested objects
                transformed_data[key] = self._apply_export_transformations(value)
            elif isinstance(value, list):
                # Apply transformations to list items
                transformed_data[key] = [
                    self._apply_export_transformations(item)
                    if isinstance(item, dict)
                    else (self._ensure_timezone_suffix(item) if isinstance(item, str) and self._is_datetime_string(item) else item)
                    for item in value
                ]
            else:
                transformed_data[key] = value

        return transformed_data

    def _is_datetime_string(self, value: str) -> bool:
        """Check if a string appears to be an ISO datetime string."""
        # Check for ISO datetime patterns like "2023-01-01T12:00:00" or "2023-01-01T12:00:00.123"
        try:
            # Basic length and format checks
            if len(value) < 19:  # Minimum for "YYYY-MM-DDTHH:MM:SS"
                return False

            # Check for T separator and basic structure
            if "T" not in value:
                return False

            # Try to parse as datetime to validate
            # First try parsing as-is (handles most cases including timezone info)
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
                return True
            except ValueError:
                # If that fails, try removing timezone info and parsing base datetime
                test_value = value.rstrip("Z")
                if "+" in test_value:
                    test_value = test_value.split("+")[0]
                elif test_value.rfind("-") > 10:  # Timezone offset after date part
                    test_value = test_value[: test_value.rfind("-")]

                datetime.fromisoformat(test_value)
                return True
        except (ValueError, IndexError):
            return False

    def _ensure_timezone_suffix(self, datetime_str: str) -> str:
        """Ensure all datetime strings end with 'Z' for UTC standard."""
        if not datetime_str:
            return datetime_str

        # If already ends with 'Z', return as is
        if datetime_str.endswith("Z"):
            return datetime_str

        # Try to parse and convert to UTC with 'Z' suffix
        try:
            # Parse the datetime string with any timezone info
            dt = datetime.fromisoformat(datetime_str)

            # Convert to UTC if timezone-aware, otherwise assume already UTC
            if dt.tzinfo is not None:
                # Convert to UTC timezone
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)

            # Format as ISO string with 'Z' suffix (remove microseconds for consistency)
            base = dt.replace(microsecond=0).isoformat()
            return base + "Z"

        except Exception:
            # Fallback: if string looks like basic datetime format, add 'Z'
            if len(datetime_str) >= 19 and datetime_str.count("T") == 1:
                # Remove any existing timezone info and add 'Z'
                base = datetime_str[:19]  # Take only YYYY-MM-DDTHH:MM:SS part
                return base + "Z"
            return datetime_str

    def model_dump_for_api(self, **kwargs) -> Dict[str, Any]:
        """Convenience method for API exports with common settings."""
        return self.model_dump(by_alias=True, exclude_none=True, apply_transformations=True, **kwargs)

    def to_api_json(self, **kwargs) -> str:
        """Prepare data as JSON string ready for API requests.

        This method:
        - Applies all automatic transformations (datetime suffixes, etc.)
        - Uses API-friendly settings (by_alias=True, exclude_none=True)
        - Serializes to JSON with ensure_ascii=True for safe transport

        Args:
            **kwargs: Additional arguments passed to model_dump()

        Returns:
            JSON string ready for API consumption
        """
        import json

        data = self.model_dump_for_api(**kwargs)
        return json.dumps(data, ensure_ascii=True)


class DynamoItem(BaseModel_):
    pk: Optional[str] = None
    sk: Optional[str] = None
    gsi1_pk: Optional[str] = None
    gsi1_sk: Optional[str] = None

    model_config = {"from_attributes": True, "extra": "allow"}


class HTTPHeaders_(BaseModel_):
    server: Optional[str] = None
    date: Optional[str] = None
    content_type: Optional[str] = None
    content_length: Optional[str] = None
    connection: Optional[str] = None
    x_amzn_requestid: Optional[str] = None
    x_amz_crc32: Optional[str] = None


class ResponseMetadata_(BaseModel_):
    RequestId: Optional[str] = None
    HTTPStatusCode: Optional[int] = None
    HTTPHeaders: Optional[HTTPHeaders_] = None
    RetryAttempts: Optional[int] = None


class DynamoDBResponse(BaseModel_):
    Items: List[dict]
    Count: Optional[int] = None
    ScannedCount: Optional[int] = None
    LastEvaluatedKey: Optional[dict] = None
    ResponseMetadata: Optional[ResponseMetadata_] = None

    model_config = {"extra": "allow"}


HEADER_ARGS_KEYS_TO_IGNORE = {
    "accept-encoding",
    "accept",
    "authorization",
    "content-type",
    "host",
    "user-agent",
    "x-amzn-trace-id",
    "x-forwarded-for",
    "x-forwarded-port",
    "x-forwarded-proto",
}


class HeaderArgs(BaseModel):
    """HTTP header arguments for request tracing and metadata."""

    user_id: Optional[str] = Field(default=None, alias="x-user-id")
    company_id: Optional[str] = Field(default=None, alias="x-company-id")
    partner_id: Optional[str] = Field(default=None, alias="x-partner-id")
    claim_id: Optional[str] = Field(default=None, alias="x-claim-id")
    ticket_id: Optional[str] = Field(default=None, alias="x-ticket-id")
    company_name: Optional[str] = Field(default=None, alias="x-company-name")
    lexter_origin: Optional[str] = Field(default=None, alias="x-lexter-origin")

    session_id: Optional[str] = Field(default_factory=get_uuid_str, alias="x-session-id")
    request_id: Optional[str] = Field(default_factory=get_uuid_str, alias="x-request-id")
    platform: Optional[str] = Field(default=None, alias="x-platform")
    product: Optional[str] = Field(default=None, alias="x-company-product")
    device: Optional[str] = Field(default=None, alias="x-device")
    source: Optional[str] = Field(default=None, alias="x-source")

    model_config = {"populate_by_name": True, "extra": "allow"}

    def model_dump(self, *args, **kwargs):
        """This method is used to ignore some keys when converting the object to a dictionary"""
        kwargs["exclude"] = kwargs.get("exclude") or set() | HEADER_ARGS_KEYS_TO_IGNORE
        return super().model_dump(*args, **kwargs)

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from the model by key with a default fallback."""
        return self.model_dump().get(key, default)
