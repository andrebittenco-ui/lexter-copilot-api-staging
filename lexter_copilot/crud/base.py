import sys
from typing import List, Literal, Tuple

from pydantic import BaseModel

from lexter_copilot import constants as ct
from lexter_copilot.constants import PK, SK
from lexter_copilot.core.app_logger import logger


def _get_top_field_sizes(item_dict: dict, num_fields: int = 5) -> str:
    """Get details about the largest fields in an item dictionary."""
    size_pairs = [(k, sys.getsizeof(str(v))) for k, v in item_dict.items()]
    size_pairs.sort(key=lambda x: x[1], reverse=True)
    top_sizes = size_pairs[:num_fields]
    return "\n".join([f"{k}: {v} bytes" for k, v in top_sizes])


def insert_item(table, item: BaseModel) -> dict:
    item_dict = item.model_dump(exclude_none=True)
    try:
        resp = table.put_item(Item=item_dict)
        if resp["ResponseMetadata"]["HTTPStatusCode"] != 200:
            raise Exception(f"Failed to insert {item.__class__.__name__}")
        return resp
    except Exception as e:
        size_details = _get_top_field_sizes(item_dict)
        logger.error(f"Failed to insert item. Top 5 largest fields:\n{size_details}")
        raise Exception(f"Failed to insert {item.__class__.__name__}. Error: {str(e)}. Top 5 largest fields:\n{size_details}")


def batch_insert_items(batch, items: List[BaseModel], **kwargs) -> None:
    """Insert multiple Pydantic models into a DynamoDB batch writer using model_dump()."""
    try:
        for i, item in enumerate(items):
            item_dict = item.model_dump(**kwargs)
            try:
                batch.put_item(Item=item_dict)
            except Exception as e:
                size_details = _get_top_field_sizes(item_dict)
                logger.error(f"Failed to insert item {i} ({item.__class__.__name__}). Top 5 largest fields:\n{size_details}")
                raise Exception(f"Failed to insert item {i} ({item.__class__.__name__}). Error: {str(e)}") from e
    except Exception as e:
        logger.error(f"Failed to batch insert items: {str(e)}")
        raise


def scan_table(table):
    response = table.scan()
    items = response["Items"]

    while "LastEvaluatedKey" in response:
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
        items.extend(response["Items"])

    return items


def query_all(table, params: dict, start_key: dict = None) -> List[dict]:
    if start_key:
        params["ExclusiveStartKey"] = start_key

    response = table.query(**params)
    items = response["Items"]

    while "LastEvaluatedKey" in response:
        params["ExclusiveStartKey"] = response["LastEvaluatedKey"]
        response = table.query(**params)
        items.extend(response["Items"])

    return items


def prepare_update_expression_values_names(item_dict: dict) -> Tuple[str, dict, dict]:
    upd_expr = ""
    expr_values = {}
    expr_names = {}
    for attr, attr_val in item_dict.items():
        if attr in ct.RESERVED_KEYWORDS:
            expr_names[f"#{attr}"] = attr
            upd_expr += f", #{attr}=:v_{attr}" if upd_expr else f"set #{attr}=:v_{attr}"
        else:
            upd_expr += f", {attr}=:v_{attr}" if upd_expr else f"set {attr}=:v_{attr}"
        expr_values.update({f":v_{attr}": attr_val})
    return upd_expr, expr_values, expr_names


def update_item(
    table,
    item_dict: dict,
    pk: str,
    sk: str,
    return_values: Literal["UPDATED_NEW", "ALL_NEW"] = "UPDATED_NEW",
) -> dict:
    """
    Update an item in the table with the given PK and SK, using the provided item_dict as the update fields.
    Ensures the item exists by requiring PK and SK to exist (using a condition expression).
    """
    upd_expr, expr_values, expr_names = prepare_update_expression_values_names(item_dict)

    update_kwargs = {
        "Key": {PK: pk, SK: sk},
        "UpdateExpression": upd_expr,
        "ExpressionAttributeValues": expr_values,
        "ReturnValues": return_values,
        "ConditionExpression": f"attribute_exists({PK}) AND attribute_exists({SK})",
    }
    if expr_names:
        update_kwargs["ExpressionAttributeNames"] = expr_names

    try:
        result = table.update_item(**update_kwargs)
        return result
    except Exception as e:
        logger.error(f"Error updating item (PK={pk}, SK={sk}): {str(e)}")
        raise


def prepare_projection_expression_names(attr_names: List[str]) -> Tuple[str, dict]:
    proj_expr = ""
    expr_names = {}
    for attr in attr_names:
        expr_names[f"#{attr}"] = attr
        proj_expr += f", #{attr}" if proj_expr else f"#{attr}"
    return proj_expr, expr_names


if __name__ == "__main__":
    from lexter_copilot.core.database import get_table

    table = get_table()
    items = scan_table(table)
    len(items)
