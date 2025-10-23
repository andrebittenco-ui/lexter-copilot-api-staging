# TODO: Improve error handling, some operations, if fail, may return True
from datetime import datetime
from typing import List, Optional

from boto3.dynamodb.conditions import Key

from lexter_copilot.constants import GSI1, GSI1_PK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.services.claim_execution import keys
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import ClaimExecutionDB, ClaimExecutionOut, GetClaimExecutionsResponse

# ClaimExecution Operations - GETs


def scan_all_claim_executions(table) -> List[ClaimExecutionOut]:
    """Scan all claim executions in the table."""
    all_executions = []
    last_evaluated_key = None

    while True:
        scan_kwargs = {"FilterExpression": Key(SK).begins_with("EXECUTION#"), "Limit": 100}

        if last_evaluated_key:
            scan_kwargs["ExclusiveStartKey"] = last_evaluated_key

        response = table.scan(**scan_kwargs)
        all_executions.extend([ClaimExecutionOut(**item) for item in response.get("Items", [])])

        last_evaluated_key = response.get("LastEvaluatedKey")
        if not last_evaluated_key:
            break

    return all_executions


def get_claim_execution(table, claim_id: str, execution_id: str) -> Optional[ClaimExecutionDB]:
    """Get a specific claim execution by claim_id and execution_id."""
    try:
        key = keys.claim_execution_key(claim_id, execution_id)
        response = table.get_item(Key=key)

        if "Item" not in response:
            return None

        return ClaimExecutionDB(**response["Item"])
    except Exception as e:
        logger.error(f"Error getting claim execution {execution_id} for claim {claim_id}: {str(e)}")
        return None


def get_claim_executions_by_claim(
    table,
    claim_id: str,
    limit: int = 100,
    last_evaluated_key: Optional[dict] = None,
) -> GetClaimExecutionsResponse:
    """Get all executions for a specific claim."""
    query_params = {
        "KeyConditionExpression": Key(PK).eq(keys.claim_execution_pk(claim_id)) & Key(SK).begins_with("EXECUTION#"),
        "ScanIndexForward": False,  # Most recent first
        "Limit": limit,
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    response = table.query(**query_params)

    return GetClaimExecutionsResponse(
        Items=[ClaimExecutionOut(**item) for item in response.get("Items", [])],
        Count=response.get("Count", 0),
        ScannedCount=response.get("ScannedCount", 0),
        LastEvaluatedKey=response.get("LastEvaluatedKey"),
    )


def get_all_claim_executions_by_claim(table, claim_id: str) -> List[ClaimExecutionOut]:
    """Get all executions for a specific claim."""
    all_executions = []
    last_evaluated_key = None

    while True:
        response = get_claim_executions_by_claim(table=table, claim_id=claim_id, limit=100, last_evaluated_key=last_evaluated_key)
        all_executions.extend(response.Items)

        last_evaluated_key = response.LastEvaluatedKey
        if not last_evaluated_key:
            break

    return all_executions


def get_claim_executions_by_status(
    table,
    status: ClaimExecutionStatus,
    limit: int = 100,
    last_evaluated_key: Optional[dict] = None,
) -> GetClaimExecutionsResponse:
    """Get all executions by status using GSI1."""
    query_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(keys.claim_execution_gsi1_pk(status)),
        "ScanIndexForward": False,  # Most recent first
        "Limit": limit,
    }

    if last_evaluated_key:
        query_params["ExclusiveStartKey"] = last_evaluated_key

    response = table.query(**query_params)

    return GetClaimExecutionsResponse(
        Items=[ClaimExecutionOut(**item) for item in response.get("Items", [])],
        Count=response.get("Count", 0),
        ScannedCount=response.get("ScannedCount", 0),
        LastEvaluatedKey=response.get("LastEvaluatedKey"),
    )


def get_all_claim_executions_by_status(table, status: ClaimExecutionStatus) -> List[ClaimExecutionOut]:
    """Get all executions by status."""
    all_executions = []
    last_evaluated_key = None

    while True:
        response = get_claim_executions_by_status(table=table, status=status, limit=100, last_evaluated_key=last_evaluated_key)
        all_executions.extend(response.Items)

        last_evaluated_key = response.LastEvaluatedKey
        if not last_evaluated_key:
            break

    return all_executions


def get_all_claim_executions(table) -> List[ClaimExecutionOut]:
    """
    Get all claim executions in the table.

    Returns:
        List[ClaimExecutionOut]: All claim executions found in the table.
    """
    all_items = []
    last_evaluated_key = None

    # Scan the table for all items whose SK begins with "EXECUTION#"
    while True:
        scan_kwargs = {
            "FilterExpression": Key(SK).begins_with("EXECUTION#"),
            "Limit": 100,
        }
        if last_evaluated_key:
            scan_kwargs["ExclusiveStartKey"] = last_evaluated_key

        response = table.scan(**scan_kwargs)
        items = response.get("Items", [])
        all_items.extend(items)

        last_evaluated_key = response.get("LastEvaluatedKey")
        if not last_evaluated_key:
            break

    return [ClaimExecutionOut(**item) for item in all_items]


# ClaimExecution Operations - CREATE/UPDATE/DELETE


def insert_claim_execution(table, claim_execution: ClaimExecutionDB) -> dict:
    """Insert a new claim execution."""
    try:
        item = claim_execution.model_dump(exclude_none=True)
        table.put_item(Item=item)
        return item
    except Exception as e:
        logger.error(f"Error inserting claim execution: {str(e)}")
        raise


def update_claim_execution_status(
    table,
    claim_id: str,
    execution_id: str,
    status: ClaimExecutionStatus,
    error: Optional[str] = None,
) -> bool:
    """Update the status of a claim execution, ensuring the item exists and GSI1_PK is updated."""
    try:
        key = keys.claim_execution_key(claim_id, execution_id)

        update_expression = "SET #status = :status, #timestamp = :timestamp, #gsi1_pk = :gsi1_pk"
        expression_attribute_names = {
            "#status": "status",
            "#timestamp": "timestamp",
            "#gsi1_pk": "gsi1_pk",
        }
        expression_attribute_values = {
            ":status": status.value,
            ":timestamp": datetime.now().isoformat(),
            ":gsi1_pk": keys.claim_execution_gsi1_pk(status),
        }

        if error is not None:
            update_expression += ", #error = :error"
            expression_attribute_names["#error"] = "error"
            expression_attribute_values[":error"] = error

        response = table.update_item(
            Key=key,
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_attribute_names,
            ExpressionAttributeValues=expression_attribute_values,
            ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
            ReturnValues="ALL_NEW",
        )

        return "Attributes" in response
    except Exception as e:
        logger.error(f"Error updating claim execution status: {str(e)}")
        return False


def delete_claim_execution(table, claim_id: str, execution_id: str) -> bool:
    """Delete a claim execution."""
    try:
        key = keys.claim_execution_key(claim_id, execution_id)
        table.delete_item(Key=key)
        return True
    except Exception as e:
        logger.error(f"Error deleting claim execution: {str(e)}")
        return False


def delete_claim_executions_by_claim(table, claim_id: str) -> bool:
    """Delete all executions for a specific claim."""
    try:
        # Get all executions for the claim
        executions_response = get_claim_executions_by_claim(table, claim_id, limit=1000)

        # Delete each execution
        for execution in executions_response.Items:
            execution_id = execution.execution_id
            if execution_id:
                delete_claim_execution(table, claim_id, execution_id)

        return True
    except Exception as e:
        logger.error(f"Error deleting claim executions for claim {claim_id}: {str(e)}")
        return False


if __name__ == "__main__":
    from uuid import uuid4

    from lexter_copilot.core.database import get_assistant_table
    from lexter_copilot.services.claim_execution.schemas import ClaimExecutionDB, ProcessSkillInput

    # Test data
    claim_id = str(uuid4())
    execution_id = str(uuid4())
    table = get_assistant_table()

    print("=== Claim Execution CRUD Operations Test ===\n")

    # 1. Test INSERT - Create new execution
    print("1. Creating new claim execution...")
    input_ = ProcessSkillInput(
        skill_id="test_skill",
        payload={"test": "test"},
        execution_id=execution_id,
    )
    execution = ClaimExecutionDB(
        claim_id=claim_id,
        execution_id=execution_id,
        status=ClaimExecutionStatus.ACCEPTED,
        input=input_,
    )
    insert_result = insert_claim_execution(table, execution)
    print(f"Insert result: {insert_result}")

    # 2. Test GET - Retrieve the execution
    print("\n2. Retrieving claim execution...")
    retrieved_execution = get_claim_execution(table, claim_id, execution_id)
    print(f"Retrieved execution: {retrieved_execution}")

    # 3. Test UPDATE - Update status
    print("\n3. Updating execution status...")
    update_result = update_claim_execution_status(
        table,
        claim_id,
        execution_id,
        status=ClaimExecutionStatus.PROCESSING,
        error="Test error message",
    )
    print(f"Update result: {update_result}")

    # 4. Test GET MANY - Get all executions for claim
    print("\n4. Getting all executions for claim...")
    claim_executions = get_claim_executions_by_claim(table, claim_id)
    print(f"Found {len(claim_executions.Items)} executions for claim")

    # 5. Test DELETE - Delete single execution
    print("\n5. Deleting single execution...")
    delete_result = delete_claim_execution(table, claim_id, execution_id)
    print(f"Delete result: {delete_result}")

    # 6. Test DELETE ALL - Delete all executions for claim
    print("\n6. Deleting all executions for claim...")
    delete_all_result = delete_claim_executions_by_claim(table, claim_id)
    print(f"Delete all result: {delete_all_result}")

    check_result = get_claim_execution(table, claim_id, execution_id)
    assert check_result is None, "Execution should not exist"
    print(f"Check result: {check_result}")
    print("\n=== Test Complete ===")
