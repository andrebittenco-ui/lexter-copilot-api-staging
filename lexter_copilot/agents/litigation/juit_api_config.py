import json

import boto3

from lexter_copilot.core.config import cfg

API_URL = "https://api.juit.io:8080/v1"

sm_client = boto3.client("secretsmanager")

JUIT_ENDPOINT = {
    "jurisprudence": {
        "api_base": API_URL + "/" + "data-products/search/jurisprudence",
        "api_key_secret_arn": "arn:aws:secretsmanager:us-east-1:216495393214:secret:juit-beta-test-key-2UhYZK",
        "header": {"Accept": "application/json", "Accept-Language": "pt-br", "Content-Type": "application/json"},
        "auth": json.loads(cfg.secrets.JUIT_API_SECRET_KEY.get_secret_value()),
    }
}
