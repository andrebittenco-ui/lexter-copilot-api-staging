import uuid
from typing import Any, Dict, Optional, Union

import requests

from lexter_copilot.core.app_logger import logger


class BaseApi:
    """Base API client for external services."""

    def __init__(
        self,
        api_url: str,
        auth_token: str,
        raise_for_status: bool = True,
        return_json: bool = True,
        verbose: bool = False,
        header_args: Optional[Dict[str, Any]] = None,
        overwrite_authorization: Optional[str] = None,
    ):
        self.api_url = api_url.rstrip("/") + "/"
        self.auth_token = auth_token
        self.raise_for_status = raise_for_status
        self.return_json = return_json
        self.verbose = verbose

        # Set default header_args with UUID values if not provided
        default_headers = {
            "x-session-id": str(uuid.uuid4()),
            "x-request-id": str(uuid.uuid4()),
        }

        if header_args:
            default_headers.update(header_args)

        self.header_args = default_headers
        self.overwrite_authorization = overwrite_authorization

    def request(  # noqa: C901
        self,
        method: str,
        url: str,
        headers: Optional[dict] = None,
        header_args: Optional[Dict[str, Any]] = None,
        data: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        raise_for_status: Optional[bool] = None,
        return_json: Optional[bool] = None,
    ) -> Union[Dict[str, Any], requests.Response]:
        if headers is None:
            headers = {
                "accept": "application/json",
                "Authorization": self.overwrite_authorization or f"basic {self.auth_token}",
                "Content-Type": "application/json",
                **self.header_args,
            }
            if header_args:
                headers.update(header_args)
        if self.verbose:
            logger.info("-API_URL: %s", self.api_url)
            logger.info("-method: %s", method)
            logger.info("-url: %s", url)
            logger.info("-headers: %s", headers)
            logger.info("-data: %s", data)
            logger.info("-params: %s", params)

        http_methods = {
            "post": requests.post,
            "get": requests.get,
            "patch": requests.patch,
            "put": requests.put,
            "delete": requests.delete,
        }

        if method.lower() not in http_methods:
            raise ValueError(f"Unsupported HTTP method: {method}")

        response = http_methods[method.lower()](self.api_url + url, headers=headers, data=data, params=params)

        if self.verbose:
            logger.info("response status code: %s", response.status_code)
            try:
                logger.info("response text: \n%s", response.text)
            except Exception as e:
                logger.info("response.text not found. {}".format(e))
            try:
                logger.info("response json: \n%s", response.json())
            except Exception as e:
                logger.info("response.json() not found. {}".format(e))

        raise_for_status = self.raise_for_status if raise_for_status is None else raise_for_status
        if raise_for_status and not (200 <= response.status_code < 300):
            logger.error("Request failed with status %d: %s", response.status_code, response.text)
            response.raise_for_status()

        return_json = self.return_json if return_json is None else return_json
        if return_json:
            try:
                if not response.text:
                    return response
                return response.json()
            except requests.exceptions.JSONDecodeError:
                logger.error("Failed to decode JSON response: %s", response.text)
                return response

        return response

    def healthcheck(self):
        return self.request("get", "healthcheck")
