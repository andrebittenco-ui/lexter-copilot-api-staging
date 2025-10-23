import os
from typing import List

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_dynamodb

from lexter_copilot import schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.security import check_auth
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.external_services.documents_pipeline.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.handlers.chat_api import app
from tests import sample as smp


def check_auth_override():
    return {"user_email": "test@lexter.ai"}


app.dependency_overrides[check_auth] = check_auth_override


@pytest.fixture
def client() -> TestClient:
    client = TestClient(app)
    return client


@pytest.fixture(scope="function")
def aws_credentials():
    """Mocked AWS Credentials for moto."""
    os.environ["AWS_ACCESS_KEY_ID"] = "foo"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "bar"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"


@pytest.fixture
def test_table(aws_credentials):
    with mock_dynamodb():
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        logger.info("Creating table: %s", cfg.table.NAME)
        dynamodb.create_table(
            TableName=cfg.table.NAME,
            KeySchema=[
                {"AttributeName": PK, "KeyType": "HASH"},
                {"AttributeName": SK, "KeyType": "RANGE"},
            ],  # Partition key  # Sort key
            AttributeDefinitions=[
                {"AttributeName": PK, "AttributeType": "S"},
                {"AttributeName": SK, "AttributeType": "S"},
                {"AttributeName": GSI1_PK, "AttributeType": "S"},
                {"AttributeName": GSI1_SK, "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": GSI1,
                    "KeySchema": [
                        {"AttributeName": GSI1_PK, "KeyType": "HASH"},
                        {"AttributeName": GSI1_SK, "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        yield dynamodb.Table(cfg.table.NAME)


@pytest.fixture
def session_id() -> str:
    return get_uuid_str()


@pytest.fixture
def user_id() -> str:
    return get_uuid_str()


@pytest.fixture
def company_id() -> str:
    return get_uuid_str()


@pytest.fixture
def request_id() -> str:
    return get_uuid_str()


@pytest.fixture
def msg_1_dict() -> dict:
    return {
        "id": "68c7e42f-4ebf-42cc-9d7a-f55672417b3a",
        "author": "Lexter.ai",
        "date": "2024-03-20T17:19:54.363000-03:00",
        "text": "Selecione uma das opções abaixo:",
        "context": None,
        "files": [],
        "actions": [],
    }


@pytest.fixture
def msg_2_dict() -> dict:
    return {
        "id": "8051c7b6-ae50-47a9-ba7f-0c8d821f0b2b",
        "author": "Current User",
        "date": "2024-03-20T17:20:35.772000-03:00",
        "text": "Escrever nova peça",
        "context": None,
        "files": [],
        "actions": [],
    }


@pytest.fixture
def msg_3_dict() -> dict:
    return {
        "id": "6c6c0ea4-f1e4-4860-b96c-7ca0439b80a9",
        "author": "Lexter.ai",
        "date": "2024-03-20T17:20:35.782000-03:00",
        "text": "Para qual área jurídica?",
        "context": None,
        "files": [],
        "actions": [],
    }


@pytest.fixture
def msg_4_dict() -> dict:
    return {
        "id": "118cef67-8a4f-4b4a-9fba-020134eccec3",
        "author": "Current User",
        "date": "2024-03-20T17:20:38.156000-03:00",
        "text": "Cível",
        "context": None,
        "files": [],
        "actions": [],
    }


@pytest.fixture
def msg_5_dict() -> dict:
    return {
        "id": "bf3c2580-a4d3-4662-8eb5-8b8f2bfc5c41",
        "author": "Lexter.ai",
        "date": "2024-03-20T17:20:38.165000-03:00",
        "text": "Ok! Qual peça você deseja criar?",
        "context": None,
        "files": [],
        "actions": [],
    }


@pytest.fixture
def msg_6_dict() -> dict:
    return {
        "id": "250fe936-cb5f-4efa-aa84-fc84575f44af",
        "author": "Current User",
        "date": "2024-03-20T17:21:04.147000-03:00",
        "text": "Criar petição inicial",
        "context": None,
        "files": [],
        "actions": [
            {
                "id": "CREATE_INITIAL_PETITION",
                "case": {
                    "source": "TEXT",
                    "text": "João Paulo, residente na cidade do Rio de Janeiro, ao tentar comprar um\\neletrodoméstico, foi informado pelo estabelecimento vendedor que não seria\\npossivel aceitar o pagamento financiado, em virtude de uma negativação de seu\\nnome junto aos cadastros restritivos de crédito pelo Banco XYZ, sediado no Rio de\\nJaneiro. João Paulo ficou surpreso, tendo em vista que nunca contratou com tal\\nbanco.\\nDiante do ocorrido, João Paulo buscou informações e verificou que a divida, origem\\nda negativação, era referente a um contrato de empréstimo de R$ 10.000.00 que ele\\nnunca celebrou, sendo, portanto, fruto de alguma fraude com seu nome. João Paulo\\ndirigiu-se ao banco, pedindo a imediata exclusão de seu nome do cadastro restritivo\\nde crédito, o que foi negado pelo Banco XYZ\\nDiante desse cenário, João Paulo pretende a retirada imediata de seu nome dos\\ncadastros restritivos de crédito, já que nunca contraiu a divida apontada, além de\\nindenização por danos morais no equivalente a R$ 30.000,00",
                    "file": None,
                },
            }
        ],
    }


@pytest.fixture
def messages_dicts(
    msg_1_dict: dict,
    msg_2_dict: dict,
    msg_3_dict: dict,
    msg_4_dict: dict,
    msg_5_dict: dict,
    msg_6_dict: dict,
) -> List[dict]:
    return [msg_1_dict, msg_2_dict, msg_3_dict, msg_4_dict, msg_5_dict, msg_6_dict]


@pytest.fixture
def post_chat_msg_body_dict(
    session_id: str,
    user_id: str,
    company_id: str,
    request_id: str,
    messages_dicts: List[dict],
) -> dict:
    return {
        "id_": "0f14b7ce3daf4c43b330bf74853f437e",
        "messages": messages_dicts,
        "content": "",
        "callbackUrl": "https://your-callback-url.com",
        "output_check_files": None,
        "header_args": {
            "user_id": user_id,
            "company_id": company_id,
            "session_id": session_id,
            "request_id": request_id,
            "platform": "add-in",
            "product": "COPILOT",
            "device": "Word - OfficeOnline - 0.0.0.0 | Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36 Edg/117.0.2045.31",
            "source": "websocket-server",
        },
    }


@pytest.fixture
def post_chat_msg_body(post_chat_msg_body_dict: dict) -> schemas.PostChatMessageBody:
    return schemas.PostChatMessageBody.model_validate(post_chat_msg_body_dict)


@pytest.fixture
def msg_1_in(
    msg_1_dict: dict,
    session_id: str,
) -> schemas.Message:
    msg_1_dict["session_id"] = session_id
    return schemas.Message.model_validate(msg_1_dict)


@pytest.fixture
def session_in(
    session_id: str,
    msg_1_in: schemas.Message,
) -> schemas.Session:
    return schemas.Session(
        id=session_id,
        company_id=smp.COMPANY_ID,
        user_id=smp.USER_ID,
        message_ids=[msg_1_in.id],
    )


@pytest.fixture
def session(
    test_table,
    session_in: schemas.Session,
) -> schemas.Session:
    return m_crud.insert_session(test_table, session_in)
