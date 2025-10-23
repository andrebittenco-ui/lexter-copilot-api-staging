from pathlib import Path

import yaml
from boto3 import resource

from lexter_copilot.core.config import cfg


def get_table(table_name: str = cfg.table.NAME):
    dynamodb = resource(service_name="dynamodb")
    table = dynamodb.Table(table_name)
    return table


def get_qa_table(table_name: str = cfg.qa_table.NAME):
    dynamodb = resource(service_name="dynamodb")
    qa_table = dynamodb.Table(table_name)
    return qa_table


def get_assistant_table(table_name: str = cfg.assistant_table.NAME):
    dynamodb = resource(service_name="dynamodb")
    assistant_table = dynamodb.Table(table_name)
    return assistant_table


def get_table_from_stage(stage: str):
    config_path = Path(__file__).parent.parent / f"config_files/{stage}.yml"
    with open(config_path) as f:
        stage_config = yaml.safe_load(f)

    table_name = stage_config["table"]["NAME"]
    return get_table(table_name)


def get_table_items_count(table) -> int:
    """
    Get total count of items in the table using scan operation.

    Args:
        table: DynamoDB table object

    Returns:
        int: Total number of items in the table
    """
    response = table.scan(Select="COUNT")
    count = response["Count"]

    while "LastEvaluatedKey" in response:
        response = table.scan(Select="COUNT", ExclusiveStartKey=response["LastEvaluatedKey"])
        count += response["Count"]
        print(f"Count: {count}")

    return count
