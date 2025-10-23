import io
import zipfile
from datetime import datetime
from typing import List, Optional

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from PIL import Image

from lexter_copilot.agents_v2.utils import convert_pdf_to_images
from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import base
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.schemas import keys
from lexter_copilot.utils import download_file, get_bucket_and_key

s3 = boto3.client("s3")


def get_all_cases(table, columns_to_retrieve: Optional[List[str]] = None) -> List[dict]:
    """Get all cases with specified columns."""
    # Check if columns_to_retrieve is empty but not None
    if columns_to_retrieve is not None and not columns_to_retrieve:
        raise ValueError("columns_to_retrieve cannot be empty")

    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq("CASE"),
    }

    if columns_to_retrieve is not None:
        proj_expr, expr_names = base.prepare_projection_expression_names(columns_to_retrieve)
        params["ProjectionExpression"] = proj_expr
        params["ExpressionAttributeNames"] = expr_names

    cases = base.query_all(table, params)
    logger.debug(f"Retrieved {len(cases)} cases")
    return cases


def get_user_cases(
    table,
    user_id: str,
    columns_to_retrieve: Optional[List[str]] = None,
    load_location: bool = False,
) -> List[dict]:
    """Get all cases for a specific user with specified columns.

    Args:
        table: DynamoDB table
        user_id: ID of the user to get cases for
        columns_to_retrieve: Optional list of column names to retrieve
        load_location: If True, loads case data from S3 location if it exists

    Returns:
        List of cases belonging to the user

    Raises:
        ValueError: If columns_to_retrieve is empty but not None
    """
    if columns_to_retrieve is not None and not columns_to_retrieve:
        raise ValueError("columns_to_retrieve cannot be empty")

    params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq("CASE") & Key(GSI1_SK).begins_with(f"{user_id}#"),
    }

    if columns_to_retrieve is not None:
        proj_expr, expr_names = base.prepare_projection_expression_names(columns_to_retrieve)
        params["ProjectionExpression"] = proj_expr
        params["ExpressionAttributeNames"] = expr_names

    cases = base.query_all(table, params)
    logger.debug(f"Retrieved {len(cases)} cases for user {user_id}")

    # Load case data from S3 for each case if location exists and load_location is True
    if load_location:
        for case in cases:
            if case.get("location"):
                bucket, key = get_bucket_and_key(case["location"])
                try:
                    response = s3.get_object(Bucket=bucket, Key=key)
                    case_location_data = response["Body"].read().decode()
                    case_data = case_schemas.Case.model_validate_json(case_location_data).model_dump()
                    case.update(case_data)
                    logger.debug(f"{case['id']}: Loaded case data from S3")
                except (ClientError, ValueError) as e:
                    logger.error(f"Failed to load case data from S3 for case {case.get('id')}: {str(e)}")

    return cases


def get_case(
    table,
    case_id: str,
    load_documents: bool = False,
    load_task_executions: bool = False,
    include_runtime_fields: bool = False,
) -> Optional[case_schemas.Case]:
    """Get a specific case by ID.

    Args:
        table: DynamoDB table
        case_id: ID of the case
        load_documents: If True, loads associated documents
        include_runtime_fields: If True, includes runtime fields like document images from S3 and document text content
        load_task_executions: If True, loads task executions and updates case task results

    Returns:
        Case object if found, None otherwise

    Raises:
        ClientError: If there are issues accessing DynamoDB or S3
        ValueError: If case data is invalid
    """
    try:
        # Get base case data from DynamoDB
        resp = table.get_item(Key=keys.case_key(case_id))
        if "Item" not in resp:
            logger.debug(f"Case {case_id} not found")
            return None

        case_data = resp["Item"]
        logger.debug(f"{case_data['id']}: Loaded case from DynamoDB")

        # Load case data from S3 if location exists
        if case_data.get("location"):
            bucket, key = get_bucket_and_key(case_data["location"])
            try:
                response = s3.get_object(Bucket=bucket, Key=key)
                case_location_data = response["Body"].read().decode()
                logger.debug(f"{case_data['id']}: Loaded case data from S3")

                # Parse case data from S3
                try:
                    case = case_schemas.Case.model_validate_json(case_location_data)
                except Exception as e:
                    logger.error(f"Failed to parse case data from S3: {str(e)}")
                    raise ValueError(f"Invalid case data format in S3: {str(e)}")
            except ClientError as e:
                logger.error(f"Failed to load case data from S3: {str(e)}")
                raise
        else:
            # If no S3 location, parse from DynamoDB data
            try:
                case = case_schemas.Case.model_validate(case_data)
            except Exception as e:
                logger.error(f"Failed to parse case data from DynamoDB: {str(e)}")
                raise ValueError(f"Invalid case data format in DynamoDB: {str(e)}")

        # Load additional data if requested
        if load_documents:
            case.documents = get_case_documents(table, case_id, include_runtime_fields=include_runtime_fields)
            logger.debug(f"{case.id}: Loaded {len(case.documents)} documents. " f"IDs: {[d.document_id for d in case.documents]}")

        if load_task_executions:
            executions = get_case_task_executions(table, case_id)
            case.task_executions = {execution.exec_name: execution for execution in executions}
            _update_case_task_results(case, executions)
            logger.debug(f"{case.id}: Loaded task executions")

        return case

    except Exception as e:
        logger.error(f"Error getting case {case_id}: {str(e)}")
        raise


def _update_case_task_results(case: case_schemas.Case, executions: List[case_schemas.TaskExecution]):
    """Update case task results from executions.

    Args:
        case: Case object to update
        executions: List of task executions
    """
    for execution in executions:
        if execution.status == "completed" and execution.task_result:
            # Initialize task results dict if needed
            if not hasattr(case, execution.task_name):
                setattr(case, execution.task_name, {})
            task_results = getattr(case, execution.task_name)

            # Set result using iteration as key
            iter_key = str(execution.iteration or "0")
            if iter_key not in task_results:
                task_results[iter_key] = {}
            task_results[iter_key]["output"] = execution.task_result
            task_results[iter_key]["metadata"] = execution.metadata
            logger.debug(f"{case.id}/{execution.exec_name}: Loaded task result")


def insert_case(table, case: case_schemas.Case) -> None:
    """Insert a new case into S3 and DynamoDB.

    Args:
        table: DynamoDB table to insert into
        case: Case object to insert

    Raises:
        Exception: If there is an error saving to S3 or DynamoDB
    """
    try:
        # Fields to exclude when saving to S3 to reduce storage size
        s3_excluded_fields = {
            "documents",
            "task_executions",
            "original_case_segments",
            "style_guide",
            "merits_order",
            "merits_strategy_example",
            "conectivos",
            "tipos_de_paragrafo",
            "vade_mecum",
            "conectivos_por_tipo_paragrafo",
            "tasks_cfg",
        }

        # Generate S3 key and save case JSON
        s3_key = f"dynamodb/{cfg.main.SERVICE_NAME}/cases/{case.id}/case.json"
        try:
            s3.put_object(Bucket=cfg.BUCKET_ML_WORKER, Key=s3_key, Body=case.model_dump_json(exclude_none=True, exclude=s3_excluded_fields).encode())
        except Exception as e:
            logger.error(f"Failed to save case {case.id} to S3: {str(e)}")
            raise

        # Prepare and save case to DynamoDB
        try:
            case_dict = case.model_dump(include=case_schemas.CaseDB.model_fields.keys())
            case_dict["location"] = f"s3://{cfg.BUCKET_ML_WORKER}/{s3_key}"
            db_case = case_schemas.CaseDB(**case_dict)
            base.insert_item(table, db_case)
        except Exception as e:
            logger.error(f"Failed to save case {case.id} to DynamoDB: {str(e)}")
            # Clean up S3 object if DynamoDB insert fails
            s3.delete_object(Bucket=cfg.BUCKET_ML_WORKER, Key=s3_key)
            raise

        logger.debug(f"{case.id}: Successfully inserted case and saved to S3")

    except Exception as e:
        logger.error(f"Error inserting case {case.id}: {str(e)}")
        raise


def update_case(
    table,
    case_id: str,
    update_dict: dict,
) -> dict:
    """Update case attributes."""
    result = base.update_item(table, update_dict, keys.case_pk(case_id), keys.case_sk())
    logger.debug(f"{case_id}: Updated case")
    return result


def count_case_items_to_delete(table, case_id: str, delete_documents: bool = False, delete_task_executions: bool = False) -> dict:
    """Count number of items that would be deleted for a case.

    Args:
        table: DynamoDB table
        case_id: ID of the case to count items for
        delete_documents: If True, include associated documents in count
        delete_task_executions: If True, include associated task executions in count

    Returns:
        Dictionary with counts for each item type that would be deleted
    """
    counts = {
        "cases": 1,  # Count the case itself
        "documents": 0,
        "task_executions": 0,
    }

    if delete_documents:
        documents = get_case_documents(table, case_id)
        counts["documents"] = len(documents)

    if delete_task_executions:
        executions = get_case_task_executions(table, case_id)
        counts["task_executions"] = len(executions)

    return counts


def delete_case(
    table,
    case_id: str,
    delete_documents: bool = False,
    delete_task_executions: bool = False,
) -> None:
    """Delete a case and optionally its associated documents and task executions.

    Args:
        table: DynamoDB table
        case_id: ID of the case to delete
        delete_documents: If True, also delete all documents associated with the case
        delete_task_executions: If True, also delete all task executions associated with the case
    """
    if delete_documents:
        documents = get_case_documents(table, case_id)
        for doc in documents:
            delete_case_document(table, case_id, doc.document_id)
        logger.debug(f"{case_id}: Deleted {len(documents)} associated documents")

    if delete_task_executions:
        executions = get_case_task_executions(table, case_id)
        for execution in executions:
            delete_task_execution(table, case_id, execution.exec_name)
        logger.debug(f"{case_id}: Deleted {len(executions)} associated task executions")

    # Get case to check if location exists
    case = get_case(table, case_id)
    if case and case.location:
        # Delete from S3
        bucket, key = get_bucket_and_key(case.location)
        s3.delete_object(Bucket=bucket, Key=key)
        logger.debug(f"{case_id}: Deleted case file from S3")

    # Delete the case itself
    table.delete_item(Key=keys.case_key(case_id))
    logger.debug(f"{case_id}: Deleted case")


def get_case_task_executions(
    table,
    case_id: str,
) -> List[case_schemas.TaskExecution]:
    """Get all task executions for a case."""
    resp = table.query(KeyConditionExpression=Key(PK).eq(keys.task_execution_pk(case_id)) & Key(SK).begins_with("TASK#"))
    executions = [case_schemas.TaskExecution.model_validate(item) for item in resp["Items"]]
    logger.debug(f"{case_id}: Retrieved {len(executions)} task executions")
    return executions


def get_case_task_execution(
    table,
    case_id: str,
    exec_name: str,
) -> Optional[case_schemas.TaskExecution]:
    """Get specific task execution for a case."""
    resp = table.get_item(Key=keys.task_execution_key(case_id, exec_name))
    if "Item" not in resp:
        return None
    execution = case_schemas.TaskExecution.model_validate(resp["Item"])
    logger.debug(f"{case_id}/{exec_name}: Retrieved task execution")
    return execution


def insert_case_task_execution(
    table,
    task_execution: case_schemas.TaskExecution,
) -> case_schemas.TaskExecution:
    """Insert a new task execution."""
    result = base.insert_item(table, task_execution)
    logger.debug(f"{task_execution.case_id}/{task_execution.exec_name}: Inserted task execution")
    return result


def update_case_task_execution(
    table,
    case_id: str,
    exec_name: str,
    update_dict: dict,
) -> dict:
    """Update task execution attributes."""
    result = base.update_item(table, update_dict, keys.task_execution_pk(case_id), keys.task_execution_sk(exec_name))
    logger.debug(f"{case_id}/{exec_name}: Updated task execution")
    return result


def complete_task_execution(
    table,
    case_id: str,
    exec_name: str,
    task_result: Optional[str] = None,
    error: Optional[str] = None,
) -> dict:
    """Update task execution as completed.

    Args:
        table: DynamoDB table
        case_id: ID of the case
        exec_name: Name of the task
        error: Optional error message if task failed. Must provide either error or result, not both.
        result: Optional result from task execution. Must provide either error or result, not both.

    Raises:
        ValueError: If neither error nor result is provided, or if both are provided
    """
    if (error is None and task_result is None) or (error is not None and task_result is not None):
        raise ValueError("Must provide either error or result, not both or neither")

    update_dict = {
        "completed_at": datetime.now().isoformat(),
        "status": "failed" if error else "completed",
    }
    if error:
        update_dict["error"] = error
    else:
        update_dict["task_result"] = task_result

    result = base.update_item(table, update_dict, keys.task_execution_pk(case_id), keys.task_execution_sk(exec_name))
    logger.debug(f"{case_id}/{exec_name}: Completed task execution")
    return result


def delete_task_execution(
    table,
    case_id: str,
    exec_name: str,
) -> None:
    """Delete a task execution.

    Args:
        table: DynamoDB table
        case_id: ID of the case
        exec_name: Name of the task execution to delete
    """
    table.delete_item(Key=keys.task_execution_key(case_id, exec_name))
    logger.debug(f"{case_id}/{exec_name}: Deleted task execution")


def get_case_documents(
    table,
    case_id: str,
    include_runtime_fields: bool = False,
) -> List[case_schemas.CaseDocument]:
    """Get all documents for a case.

    Args:
        table: DynamoDB table
        case_id: ID of the case
        include_runtime_fields: If True, includes runtime fields like images from S3
    """
    resp = table.query(KeyConditionExpression=Key(PK).eq(keys.case_document_pk(case_id)) & Key(SK).begins_with("DOC#"))
    documents = [case_schemas.CaseDocument.model_validate(item) for item in resp["Items"]]

    if include_runtime_fields:
        # document = documents[0]
        documents = [append_runtime_fields_to_document(document) for document in documents]

    logger.debug(f"{case_id}: Retrieved {len(documents)} documents")
    return documents


def get_case_document(
    table,
    case_id: str,
    document_id: str,
    include_runtime_fields: bool = False,
) -> Optional[case_schemas.CaseDocument]:
    """Get specific document for a case.

    Args:
        table: DynamoDB table
        case_id: ID of the case
        document_id: ID of the document
        include_runtime_fields: If True, includes runtime fields like images from S3
    """
    resp = table.get_item(Key=keys.case_document_key(case_id, document_id))
    if "Item" not in resp:
        return None
    document = case_schemas.CaseDocument.model_validate(resp["Item"])

    if include_runtime_fields:
        document = append_runtime_fields_to_document(document)

    logger.debug(f"{case_id}/{document_id}: Retrieved document")
    return document


def append_runtime_fields_to_document(
    document: case_schemas.CaseDocumentDB,
) -> case_schemas.CaseDocument:
    """Add runtime fields like file paths and images to a case document."""
    # Convert from CaseDocumentDB to CaseDocument
    document = case_schemas.CaseDocument(**document.model_dump())

    _ensure_ocr_fields(document)
    _ensure_file_path(document)
    _ensure_images(document)

    logger.debug(f"{document.document_id}: Appended runtime fields to document")
    return document


def _ensure_ocr_fields(document: case_schemas.CaseDocument) -> None:
    """Ensure OCR path and text are populated."""
    if not document.ocr_path:
        if not document.text_location_get_url:
            document.text_location_get_url = documents_pipeline_client.get_images_presigned_urls([document.text_location])[0]
        text_path = download_file(document.text_location_get_url)
        document.ocr_path = text_path

    if not document.ocr_text:
        document.ocr_text = document.ocr_path.read_text()
    logger.debug(f"{document.document_id}: Ensured OCR fields")


def _ensure_file_path(document: case_schemas.CaseDocument) -> None:
    """Ensure file path is populated."""
    if not document.fpath:
        if not document.location_get_url:
            document.location_get_url = documents_pipeline_client.get_images_presigned_urls([document.location])[0]
        document.fpath = download_file(document.location_get_url)
    logger.debug(f"{document.document_id}: Ensured file path")


def _ensure_images(document: case_schemas.CaseDocument) -> None:
    """Ensure images are populated either from ZIP or by converting PDF."""
    if document.images:
        return

    if document.images_location:
        document.images = _load_images_from_zip(document)
    else:
        document.images = _create_and_store_images(document)
    logger.debug(f"{document.document_id}: Ensured images")


def _load_images_from_zip(document: case_schemas.CaseDocument) -> List[Image.Image]:
    """Load images from existing ZIP file in S3."""
    try:
        bucket, key = get_bucket_and_key(document.images_location)
        response = s3.get_object(Bucket=bucket, Key=key)
        zip_buffer = io.BytesIO(response["Body"].read())

        images = []
        with zipfile.ZipFile(zip_buffer) as zip_file:
            filenames = sorted(zip_file.namelist(), key=lambda x: int(x.split(".")[0]))
            for filename in filenames:
                img_data = zip_file.read(filename)
                image = Image.open(io.BytesIO(img_data))
                images.append(image)
        logger.debug(f"{document.document_id}: Loaded {len(images)} images from ZIP")
        return images
    except ClientError as e:
        logger.error(f"{document.document_id}: Error loading images from {document.images_location}: {str(e)}")
        return []


def _create_and_store_images(document: case_schemas.CaseDocument) -> List[Image.Image]:
    """Convert PDF to images, store in ZIP, and return images."""
    images = convert_pdf_to_images(document.fpath)

    # Create ZIP file containing all images
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for i, image in enumerate(images):
            img_buffer = io.BytesIO()
            image.save(img_buffer, format="PNG")
            img_buffer.seek(0)
            zip_file.writestr(f"{i}.png", img_buffer.getvalue())

    # Upload ZIP to S3
    key = f"cases/{document.case_id}/documents/{document.document_id}/images.zip"
    s3.put_object(Bucket=cfg.BUCKET_ML_WORKER, Key=key, Body=zip_buffer.getvalue())

    document.images_location = f"s3://{cfg.BUCKET_ML_WORKER}/{key}"
    logger.debug(f"{document.document_id}: Created and stored {len(images)} images")
    return images


def insert_case_document(table, document: case_schemas.CaseDocument) -> None:
    """Insert a single case document."""
    # Convert document to CaseDocumentDB
    to_exclude_fields = set(case_schemas.CaseDocument.model_fields.keys()) - set(case_schemas.CaseDocumentDB.model_fields.keys())
    db_document = case_schemas.CaseDocumentDB(**document.model_dump(exclude_none=True, exclude=to_exclude_fields))
    base.insert_item(table, db_document)
    logger.debug(f"{document.case_id}/{document.document_id}: Inserted document")


def insert_case_documents(table, documents: List[case_schemas.CaseDocument]) -> None:
    """Insert multiple case documents."""
    for document in documents:
        insert_case_document(table, document)
    logger.debug(f"Inserted {len(documents)} documents")


def update_case_document(
    table,
    case_id: str,
    document_id: str,
    update_dict: dict,
) -> dict:
    """Update case document attributes."""
    result = base.update_item(table, update_dict, keys.case_document_pk(case_id), keys.case_document_sk(document_id))
    logger.debug(f"{case_id}/{document_id}: Updated document")
    return result


def delete_case_document(table, case_id: str, document_id: str) -> None:
    """Delete a case document."""
    table.delete_item(Key=keys.case_document_key(case_id, document_id))
    logger.debug(f"{case_id}/{document_id}: Deleted document")


async def test_insert_get_delete_case_documents():
    from lexter_copilot.agents_v2 import helper
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent
    from lexter_copilot.agents_v2.utils import convert_action_to_case, convert_user_inputs_to_case_documents_async

    table = get_table()
    case_id = "24090e4f-ceba-4f7c-ab57-d6650ce2630e"

    task_executions = get_case_task_executions(table, case_id)
    for task_execution in task_executions:
        delete_task_execution(table, case_id, task_execution.task_name)

    agent = Agent()
    self = agent

    input_how = "request_id"
    overwrite = False
    input_, action = helper.prepare_input_and_action(agent.__full_name__, case_id, input_how, overwrite)

    case = convert_action_to_case(action, input_)
    self.load_configs(input_.header_args, case)
    self.log(f"{case.id}: Processing new case")

    documents = await convert_user_inputs_to_case_documents_async(action.evidence_documents, case_id, "evidence")
    documents = await self.process_documents(documents)
    documents[0].model_dump(exclude_none=True)
    documents[0].metadata
    insert_case_documents(table, documents)
    insert_case(table, case)

    load_documents = True
    load_task_executions = True
    include_runtime_fields = True
    case = get_case(
        table, case_id, load_documents=load_documents, load_task_executions=load_task_executions, include_runtime_fields=include_runtime_fields
    )
    documents_in_db = get_case_documents(table, case_id, include_runtime_fields=include_runtime_fields)
    assert len(documents_in_db) == len(documents)

    items_to_delete = count_case_items_to_delete(table, case_id, delete_documents=True, delete_task_executions=True)
    print(f"Items to delete for '{case_id}': {items_to_delete}")
    delete_case(table, case_id, delete_documents=True, delete_task_executions=True)


def test_check_all_cases_dict():
    table = get_table()
    columns_to_retrieve = None
    all_cases = get_all_cases(table, columns_to_retrieve)

    # Verify we have cases and can access the first case ID
    assert len(all_cases) > 0, "No cases found"
    assert "id" in all_cases[0], "Case ID not found in retrieved data"

    # Print all case IDs
    for case in all_cases:
        print(case["id"])


if __name__ == "__main__":
    test_check_all_cases_dict()
