import boto3
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
from starlette import status

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg

BASIC_KEY = APIKeyHeader(name="Authorization")

auth_key = {"key": ""}


def get_auth_key(secrets_manager_client):
    if auth_key["key"]:
        return auth_key["key"]
    try:
        logger.debug("Fetching auth key from secrets manager")
        resp = secrets_manager_client.get_secret_value(SecretId=cfg.AUTH_KEY_SECRET_NAME)
        auth_key["key"] = resp["SecretString"]
        return auth_key["key"]
    except Exception as error:
        logger.error(f"Failed to fetch auth key. Error: {error}")
        return None


def check_auth(x_auth_key: str = Depends(BASIC_KEY)) -> dict:
    sm_client = boto3.client("secretsmanager")
    if cfg.STAGE in ["local"]:
        return {"user_email": "local@lexter.ai"}
    else:
        if len(x_auth_key.split()) == 2:
            _, token = x_auth_key.split()
            auth_key = get_auth_key(sm_client)
            if token == auth_key:
                return {"user_email": "internal@lexter.ai"}

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid Token",
    )
