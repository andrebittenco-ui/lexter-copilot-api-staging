"""
Migrate all items from a DynamoDB table to another table
WARNING: This script is intended for one-time use only. It is not optimized for performance.
"""

from boto3 import client, resource
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError


def deserialize_dynamodb_item(item):
    deserializer = TypeDeserializer()
    return {k: deserializer.deserialize(v) for k, v in item.items()}


def migrate(source: str, target: str):
    """Migrate all items from a DynamoDB table to another table"""

    dynamo_client = client("dynamodb")
    dynamodb_target = resource(service_name="dynamodb")
    target_table = dynamodb_target.Table(target)

    try:
        source_table_description = dynamo_client.describe_table(TableName=source)
        target_table_description = dynamo_client.describe_table(TableName=target)
        source_key_schema = source_table_description["Table"]["KeySchema"]
        target_key_schema = target_table_description["Table"]["KeySchema"]

        # Ensure the key schema matches
        if source_key_schema != target_key_schema:
            raise ValueError("The key schema of the source and target tables do not match")

        print("Key schemas match. Proceeding with migration...")

        dynamo_paginator = dynamo_client.get_paginator("scan")
        dynamo_response = dynamo_paginator.paginate(
            TableName=source,
            Select="ALL_ATTRIBUTES",
            ReturnConsumedCapacity="NONE",
            ConsistentRead=True,
        )

        i = 0

        for page in dynamo_response:
            with target_table.batch_writer() as batch:
                for item in page["Items"]:
                    deserialized_item = deserialize_dynamodb_item(item)
                    batch.put_item(Item=deserialized_item)
                    if i % 100 == 0:
                        print(f"{i} items migrated")
                    i += 1
        print(f"{i} items migrated")

    except ClientError as e:
        print(f"An error occurred: {e.response['Error']['Message']}")
    except ValueError as ve:
        print(f"Validation error: {str(ve)}")


if __name__ == "__main__":
    source = "lexter-copilot-api-staging"
    target = "lexter-copilot-staging"
    migrate(source, target)
