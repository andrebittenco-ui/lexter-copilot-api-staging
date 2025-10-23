import json
from typing import Dict, List, Optional, Tuple

import boto3
import requests

from lexter_copilot import enums, lexter_events, schemas, utils
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import documents_pipeline_client as dp_client
from lexter_copilot.external_services.clients import laas_client, laas_documents_pipeline_client
from lexter_copilot.external_services.documents_pipeline.enums import DocumentStatus
from lexter_copilot.external_services.documents_pipeline.schemas import DocumentOut
from lexter_copilot.external_services.laas_core.schemas.claim_documents import ClaimFile
from lexter_copilot.external_services.lexter_nlp_light import s3
from lexter_copilot.external_services.slack.schemas import SlackField
from lexter_copilot.external_services.slack.send_claim_slack_alert import send_claim_slack_alert
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.schemas.step_functions import Context
from lexter_copilot.utils import clean_tags_text

s3_client = boto3.client("s3")


def check_files(body: dict, context: Context) -> schemas.CheckFilesOutputBody:
    """Check the status of all files in the event body"""
    header_args = HeaderArgs.model_validate(body.get("header_args", {}))
    external_id = context.Execution.Name

    how_files = find_how_files_in_body(body)
    # TODO: refactor this how_files
    action, files = get_action_and_files_from_event(how_files, body)

    lexter_events.send_event(header_args, action, enums.SubAction.START, external_id=external_id)
    logger.info("start event sent")

    output = check_files_from_files(files)
    logger.info("Done processing files")

    payload = {"retry_count": context.State.RetryCount}
    lexter_events.send_event(header_args, action, enums.SubAction.END, external_id=external_id, payload=payload)
    logger.info("end event sent")

    return output


def get_action_and_files_from_event(
    how_files: str,
    body: dict,
) -> Tuple[enums.Action, List[schemas.File]]:
    """Get action and files from the event body"""
    # Get files
    if how_files == "PostChatMessageBody":
        files = get_files_from_post_chat_message_body(body)
    elif how_files == "document_ids":
        files = [schemas.File(documentId=document_id) for document_id in body["document_ids"]]
    elif how_files == "cortex_document_ids":
        files = [schemas.File(cortexId=cortex_document_id) for cortex_document_id in body["cortex_document_ids"]]
    else:
        files = []

    # Get action
    if utils.check_is_post_chat_message_body(body):
        input_ = schemas.PostChatMessageBody.model_validate(body)
        action = utils.get_action_from_input_messages(input_.messages)
    else:
        raise TypeError("Invalid body")
    return action, files


def find_how_files_in_body(body: dict) -> str:
    """Find how files are in the event body"""
    if utils.check_is_post_chat_message_body(body):
        return "PostChatMessageBody"
    elif body.get("document_ids"):
        return "document_ids"
    elif body.get("cortex_document_ids"):
        return "cortex_document_ids"
    else:
        return "unknown"


def get_files_from_post_chat_message_body(
    body: dict,
) -> List[schemas.File]:
    """Get the files from a PostChatMessageBody."""
    input_ = schemas.PostChatMessageBody.model_validate(body)
    last_msg = input_.messages[-1]
    files = last_msg.files or []
    logger.info("Got action and files from PostChatMessageBody")
    return files


def check_files_from_user_inputs(user_inputs: List[schemas.UserInput]) -> schemas.CheckFilesOutputBody:
    """Check the status of all files in the user inputs"""
    files = []
    for user_input in user_inputs:
        if user_input.source == enums.SourceType.FILE:
            files.append(user_input.file)
    return check_files_from_files(files)


def check_files_from_files(files: List[schemas.File]) -> schemas.CheckFilesOutputBody:
    """Check the status of all files."""
    files_statuses, files_content = get_all_files_status_and_content(files)
    global_files_status = get_global_files_status(files_statuses)
    # TODO: Check if files should be uploaded to s3 when not every file is processed
    files_content_location = s3.upload_object(s3_client, files_content)
    output = schemas.CheckFilesOutputBody(status=global_files_status, files_content_location=files_content_location)
    return output


def get_all_files_status_and_content(
    files: List[schemas.File],
) -> Tuple[List[enums.FilesStatus], Dict[str, Optional[str]]]:
    """Get the status and content of all files."""
    files_statuses = []
    files_content = {}
    for file in files:
        file_status, file_content = get_file_status_and_content(file)
        files_statuses.append(file_status)
        files_content[file.id] = file_content
    logger.info("Got all files status and content")
    return files_statuses, files_content


def get_file_status_and_content(file: schemas.File) -> Tuple[enums.FilesStatus, Optional[str]]:
    """Get the status and content of a file."""
    if file.cortexId:
        cortex_document_id = file.cortexId
        file_status, file_content = get_file_status_and_content_from_cortex(cortex_document_id)
        # Log cortex document IDs for failed or in-progress files
        if file_status in [enums.FilesStatus.FAILED, enums.FilesStatus.IN_PROGRESS]:
            logger.info(f"Cortex document {cortex_document_id} status: {file_status.value}")
    elif file.documentId:
        file_status, file_content = get_file_status_and_content_from_documents_pipeline(file.documentId)
        # Log document IDs for failed or in-progress files
        if file_status in [enums.FilesStatus.FAILED, enums.FilesStatus.IN_PROGRESS]:
            logger.info(f"Document {file.documentId} status: {file_status.value}")
    else:
        raise ValueError(f"File {file.id} has no documentId or cortexId")
    return file_status, file_content


dp_file_status_map = {
    DocumentStatus.SKIP_PROCESSING: enums.FilesStatus.PROCESSED,
    DocumentStatus.PARSED: enums.FilesStatus.PROCESSED,
    DocumentStatus.UNREADABLE: enums.FilesStatus.FAILED,
}


def get_file_status_and_content_from_documents_pipeline(
    document_id: str,
) -> Tuple[enums.FilesStatus, Optional[str]]:
    """Get the status and content of a file from the documents pipeline"""
    doc_dict = dp_client.get_document(document_id, add_text_location_get_url=True)
    doc = DocumentOut.model_validate(doc_dict)
    file_status = dp_file_status_map.get(doc.status, enums.FilesStatus.IN_PROGRESS)
    file_content = None
    if file_status == enums.FilesStatus.PROCESSED:
        file_content = json.loads(requests.get(doc.text_location_get_url).content)
    return file_status, file_content


cx_file_status_map = {
    "PROCESSED": enums.FilesStatus.PROCESSED,
    "UNREADABLE": enums.FilesStatus.FAILED,
}


def get_file_status_and_content_from_cortex(
    cortex_document_id: str,
) -> Tuple[enums.FilesStatus, Optional[str]]:
    """Get the status and content of a file from the cortex"""
    doc_dict = dp_client.backoffice_api_get_document(cortex_document_id)
    file_status = cx_file_status_map.get(doc_dict["status"], enums.FilesStatus.IN_PROGRESS)
    file_content = None
    if file_status == enums.FilesStatus.PROCESSED:
        doc_cont_dict = dp_client.backoffice_api_get_document_content(cortex_document_id)
        file_content = doc_cont_dict["text"]
    return file_status, file_content


def get_global_files_status(
    files_statuses: List[enums.FilesStatus],
) -> enums.FilesStatus:
    """
    Get the global status of all files.
    If any file has failed, the global status will be failed.
    If any file is in progress, the global status will be in progress.
    Otherwise, the global status will be processed.
    """
    if any([status == enums.FilesStatus.FAILED for status in files_statuses]):
        global_files_status = enums.FilesStatus.FAILED
    elif any([status == enums.FilesStatus.IN_PROGRESS for status in files_statuses]):
        global_files_status = enums.FilesStatus.IN_PROGRESS
    else:
        global_files_status = enums.FilesStatus.PROCESSED
    return global_files_status


def get_content_from_user_input(s3_client, user_input: schemas.UserInput, input_: schemas.PostChatMessageBody) -> str:
    if user_input.source == enums.SourceType.CONTENT:
        content = input_.content
    elif user_input.source == enums.SourceType.FILE:
        _, content = get_file_status_and_content(user_input.file)
        content = clean_tags_text(content)
    elif user_input.source == enums.SourceType.TEXT:
        content = user_input.text
    return content


def get_content_from_user_input_process_skill(user_input: schemas.UserInput) -> str:
    if user_input.source == enums.SourceType.CONTENT:
        content = user_input.text
    elif user_input.source == enums.SourceType.FILE:
        _, content = get_file_status_and_content(user_input.file)
        content = clean_tags_text(content)
    elif user_input.source == enums.SourceType.TEXT:
        content = user_input.text
    return content


def check_laas_files(input_: ProcessSkillInput) -> schemas.CheckFilesOutputBody:
    """Check status of files for a LAAS claim.

    IMPORTANT: This function has been modified to ALWAYS return PROCESSED status
    even when there are failed documents. This is to prevent claim processing
    from being blocked by document failures. Instead, when failed documents are
    detected, an alert is sent with document details for debugging purposes.

    If claim_id exists, checks all claim files and returns global status.
    Otherwise returns PROCESSED status.
    """
    claim_id = input_.header_args.claim_id
    if claim_id:
        claim_files = laas_client.get_all_claim_files(claim_id=claim_id)
        if not claim_files:
            return schemas.CheckFilesOutputBody(status=enums.FilesStatus.PROCESSED)

        document_ids = [file.document_id for file in claim_files]
        get_docs_resp = laas_documents_pipeline_client.get_documents_by_ids(ids=document_ids)

        # Create mapping for quick lookups
        claim_files_by_doc_id = {file.document_id: file for file in claim_files}
        docs_by_id = {doc["document_id"]: doc for doc in get_docs_resp["Items"]}

        failed_doc_ids = [doc["document_id"] for doc in get_docs_resp["Items"] if dp_file_status_map.get(doc["status"]) == enums.FilesStatus.FAILED]
        in_progress_doc_ids = [
            doc["document_id"]
            for doc in get_docs_resp["Items"]
            if dp_file_status_map.get(doc["status"], enums.FilesStatus.IN_PROGRESS) == enums.FilesStatus.IN_PROGRESS
        ]

        if in_progress_doc_ids:
            logger.info(f"In progress document IDs: {in_progress_doc_ids}")
            return schemas.CheckFilesOutputBody(status=enums.FilesStatus.IN_PROGRESS)

        if failed_doc_ids:
            logger.info(f"Failed document IDs: {failed_doc_ids}")
            # CHANGED BEHAVIOR: Instead of returning FAILED status, send alert and continue with PROCESSED
            # This prevents claim processing from being blocked by document failures
            _send_failed_documents_alert(claim_id, failed_doc_ids, claim_files_by_doc_id, docs_by_id, input_.header_args)

        # Always return PROCESSED status, even if there were failed documents
        return schemas.CheckFilesOutputBody(status=enums.FilesStatus.PROCESSED)
    else:
        return schemas.CheckFilesOutputBody(status=enums.FilesStatus.PROCESSED)


def _send_failed_documents_alert(
    claim_id: str,
    failed_doc_ids: List[str],
    claim_files_by_doc_id: Dict[str, ClaimFile],
    docs_by_id: Dict[str, dict],
    header_args: HeaderArgs,
) -> None:
    """Send alert for failed documents with debugging information."""
    try:
        # Get claim object for alert
        claim = laas_client.get_claim(claim_id)

        # Build detailed information about failed documents
        failed_docs_info = []
        for doc_id in failed_doc_ids:
            claim_file = claim_files_by_doc_id.get(doc_id)
            doc_info = docs_by_id.get(doc_id, {})

            doc_name = claim_file.name if claim_file else "Unknown"
            doc_url = urls.document_pipeline_front(doc_id)
            doc_type = doc_info.get("type", "Unknown")

            failed_docs_info.append(f"- <{doc_url}|{doc_name}> ({doc_type})")

        # Prepare alert fields
        fields = [
            SlackField(
                title="Observação", value="```Processamento continua com status PROCESSED para evitar bloqueio do fluxo do caso```", short=False
            ),
            SlackField(title="Documentos com falha", value="\n".join(failed_docs_info)),
            SlackField(title="Total de documentos com falha", value=str(len(failed_doc_ids))),
        ]

        # Send alert using send_claim_slack_alert
        title = "LAAS Claim possui documentos com falha mas o processamento continua"
        success = send_claim_slack_alert(
            title=title,
            fields=fields,
            claim=claim,
            request_id=header_args.request_id or "",
            agent_name="Check Files",
            channel=cfg.external_services.LIA_NO_ACTION_NEEDED_SLACK_CHANNEL_NAME,
            color_name="yellow",
        )

        if success:
            logger.warning(f"Alert sent for failed documents in claim {claim_id}: {failed_doc_ids}")
        else:
            logger.error(f"Failed to send alert for failed documents in claim {claim_id}")

    except Exception as e:
        logger.error(f"Failed to send alert for failed documents in claim {claim_id}: {e}")


if __name__ == "__main__":
    from pathlib import Path

    from lexter_copilot.experiments.utils import try_get_process_skill_input_output

    fpath = Path("/workspaces/lexter-copilot-api/check_files_event.json")

    event = json.loads(fpath.read_text())["Payload"]
    body = event["Body"]
    context = Context.model_validate(event["Context"])

    # Option 1: Use request_id to get execution data
    request_id = "08983e75-d6de-42b9-8017-631bcf514df7"
    input_, output = try_get_process_skill_input_output(request_id)

    # claim_id = "684307550dfad8c3d22f4414"
    # claim = laas_client.get_claim(claim_id)
    # partner_id = claim.partner_id
    # partner_config = get_partner_config(partner_id)

    # session_id = uuid4().hex
    # request_id = uuid4().hex
    # print(f"Check traces at {cfg.langfuse.base_url}/project/{cfg.langfuse.project_id}/traces/{request_id}")
    # input_ = ProcessSkillInput.model_validate(
    #     {
    #         "skill_id": "laas_whatsapp_chat",
    #         "payload": {},
    #         "header_args": {
    #             "partner_id": partner_id,
    #             "claim_id": claim_id,
    #             "company_name": partner_config.name,
    #             "lexter_origin": "local",
    #             "session_id": session_id,
    #             "request_id": request_id,
    #             "product": "LAAS",
    #             "source": "local",
    #         },
    #     }
    # )
    check_files_output = check_laas_files(input_)
    print(check_files_output)
