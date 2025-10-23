import copy
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import boto3
import requests
from pypdf import PdfReader, PdfWriter

from lexter_copilot import schemas
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.clients import laas_client, laas_documents_pipeline_client
from lexter_copilot.external_services.laas_core.schemas import conversations as conv_schemas
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimSignableDocumentType
from lexter_copilot.external_services.laas_documents_pipeline.schemas import UploadDocument
from lexter_copilot.external_services.sns_alerts import publish_alert, sns_client
from lexter_copilot.logic.autentique import DocumentInput, SignerInput, SignerName, partners_signers
from lexter_copilot.logic.placeholder import DocumentPlaceholderManager
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.services.partner_configs.crud import get_autentique_client_for_signer
from lexter_copilot.simple_utils import flatten_multiline_text


# TODO: All places that use this method should use the LaasMessagesMemoryPiece.get_info() instead
def prepare_messages_strs(
    laas_messages: List[conv_schemas.Message],
    include_time: bool = False,
    include_time_diff: bool = False,
) -> Tuple[List[str], Dict[str, str]]:
    """Format LAAS Core messages into strings, replacing document IDs with readable codes."""
    media_doc_ids = [m.media.document_id for m in laas_messages if m.media]
    media_docs_texts_map = laas_documents_pipeline_client.get_docs_texts(media_doc_ids)

    # Create readable document ID mapping
    doc_id_map = {}
    for i, doc_id in enumerate(media_doc_ids, 1):
        if doc_id not in doc_id_map:
            doc_id_map[doc_id] = f"DDD_{i:03d}"

    # Process messages with time differences
    messages_strs = []
    prev_message = None

    for laas_message in laas_messages:
        msg_str = prepare_message_str(
            laas_message,
            prev_message,
            media_docs_texts_map,
            include_time=include_time,
            include_time_diff=include_time_diff,
        )
        # Replace document IDs with readable codes
        for doc_id, ddd_id in doc_id_map.items():
            msg_str = msg_str.replace(doc_id, ddd_id)

        messages_strs.append(msg_str)
        prev_message = laas_message

    return messages_strs, doc_id_map


def prepare_message_str(
    laas_message: conv_schemas.Message,
    prev_message: Optional[conv_schemas.Message] = None,
    media_docs_texts_map: Optional[Dict[str, str]] = None,
    include_time: bool = True,
    include_time_diff: bool = True,
) -> str:
    """Format a LAAS Core message into a string representation based on its type."""
    # Get content based on message type
    if laas_message.type == conv_schemas.MessageType.AUDIO:
        content = _format_audio_content(laas_message)
    elif laas_message.type == conv_schemas.MessageType.IMAGE:
        content = _format_image_content(laas_message, media_docs_texts_map)
    elif laas_message.type == conv_schemas.MessageType.DOCUMENT:
        content = _format_document_content(laas_message, media_docs_texts_map)
    else:
        content = laas_message.body

    # Remove assistant name prefix if present
    if laas_message.role == "assistant" and isinstance(content, str):
        content = remove_assistant_message_prefix(content)

    # Format time information if needed
    time_info = ""
    if include_time:
        time_diff_str = ""
        if include_time_diff and prev_message:
            time_diff_str = get_time_difference(laas_message, prev_message)

        time_info = f"[{laas_message.timestamp_str}]{time_diff_str}"

    # Construct the final message string
    prefix = f"> {time_info} " if time_info else "> "
    return f"{prefix}[{laas_message.role}] {flatten_multiline_text(content)}".strip()


def remove_assistant_message_prefix(message: str) -> str:
    """Remove the assistant name prefix from a message."""
    pattern = r"^\*[^*]+\*\n\n"
    return re.sub(pattern, "", message)


def get_time_difference(current_message: conv_schemas.Message, previous_message: conv_schemas.Message) -> str:
    """Calculate time difference between two LAAS Core messages."""
    time_diff = current_message.datetime_obj - previous_message.datetime_obj
    seconds = time_diff.total_seconds()
    minutes = seconds / 60

    if seconds < 60:
        return f" (+{int(seconds)}s)"
    elif minutes < 60:
        return f" (+{int(minutes)}m)"
    else:
        hours = int(minutes / 60)
        remaining_minutes = int(minutes % 60)
        if remaining_minutes > 0:
            return f" (+{hours}h{remaining_minutes}m)"
        else:
            return f" (+{hours}h)"


def _format_audio_content(laas_message: conv_schemas.Message) -> str:
    """Format LAAS Core audio message content."""
    if laas_message.body == laas_message.transcription:
        return f"-Transcrição de áudio- {laas_message.transcription}"
    else:
        return f"{laas_message.body} -Transcrição de áudio- {laas_message.transcription}"


def _format_media_content(
    laas_message: conv_schemas.Message,
    media_docs_texts_map: Optional[Dict[str, str]] = None,
    media_type: str = "Imagem",
) -> str:
    """Format LAAS Core media content for images and documents."""
    if not laas_message.media or not laas_message.media.document_id:
        return f"Não foi possível processar a {media_type.lower()}. Mídia ou documento não encontrado."

    document_id = laas_message.media.document_id

    if media_docs_texts_map and document_id in media_docs_texts_map:
        doc_str = media_docs_texts_map[document_id]
    else:
        media_docs_texts_map_ = laas_documents_pipeline_client.get_docs_texts([document_id])
        doc_str = media_docs_texts_map_[document_id]

    if not laas_message.body:
        return f"-{media_type} {document_id}: {doc_str}"
    else:
        return f"-Mensagem: {laas_message.body}; -{media_type} {document_id}: {doc_str}"


def _format_image_content(
    laas_message: conv_schemas.Message,
    media_docs_texts_map: Optional[Dict[str, str]] = None,
) -> str:
    """Format LAAS Core image message content."""
    return _format_media_content(laas_message, media_docs_texts_map, "Imagem")


def _format_document_content(
    laas_message: conv_schemas.Message,
    media_docs_texts_map: Optional[Dict[str, str]] = None,
) -> str:
    """Format LAAS Core document message content."""
    return _format_media_content(laas_message, media_docs_texts_map, "Documento")


def prepare_extra_body(
    base_agent: BaseAgent,
    current_agent_name: str,
    header_args: Optional[HeaderArgs] = None,
) -> Dict[str, Any]:
    """This function will prepare the metadata for the agent to store in the observability system."""

    agent_name_version = base_agent.__name__ + "-" + base_agent.__version__
    metadata_dict: Dict[str, Any] = {
        "trace_name": agent_name_version,
        "generation_name": f"{current_agent_name}",
        "generation_id": f"{datetime.now().strftime('%Y-%m-%d-%H-%M-%S.%f')} - {current_agent_name}",
        "tags": cfg.langfuse.tags.copy(),
    }
    metadata_dict["tags"] += [agent_name_version, f"agent:{base_agent.__name__}", f"version:{base_agent.__version__}"]

    if header_args:
        metadata_dict["trace_user_id"] = header_args.user_id if header_args.user_id else "user_id_not_found"

        if header_args.request_id:
            metadata_dict["trace_id"] = f"{header_args.request_id}"

        if header_args.session_id:
            metadata_dict["session_id"] = f"{header_args.claim_id}-{header_args.partner_id}"

        # Initialize trace_metadata dict
        metadata_dict["trace_metadata"] = {"subagent_name": current_agent_name}

        if header_args.partner_id:
            metadata_dict["trace_metadata"]["partner_id"] = header_args.partner_id

    metadata = schemas.LiteLLMMetadata(**metadata_dict)
    return {"metadata": metadata.model_dump(exclude_none=True)}


def extract_company_info(header_args: HeaderArgs) -> Dict[str, Any]:
    assistant_name = header_args.get("x-assistant-name") or "Lia"
    company_name = header_args.get("company_name") or "Escritório"
    partner_id = header_args.get("partner_id") or "5fd13c33e96a640f022410e6"
    user_number = header_args.get("session_id") or "5511984476477"

    company_info = {
        "ASSISTANT_NAME": assistant_name,
        "COMPANY_NAME": company_name,
        "PARTNER_ID": partner_id,
        "USER_NUMBER": user_number,
    }
    return company_info


def clean_interview_message(message: str) -> str:
    return re.sub(r"(?:###|\*\*\*) Grupo \d+:", "", message)


def write_date_in_portuguese() -> str:
    current_date = datetime.now()
    months = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
    day = current_date.day
    month = months[current_date.month - 1]
    year = current_date.year
    return f"{day} de {month} de {year}"


def generate_document_files(
    applicant_data: Dict[str, Any],
    templates_and_outputs: List[Tuple[Path, Path]],
) -> List[Path]:
    """Generate document files from templates."""
    generated_paths = []

    applicant_data_ = copy.deepcopy(applicant_data)
    # Get current date and format it as day, month name, and year in Portuguese
    applicant_data_["data_atual"] = write_date_in_portuguese()

    for template_path, output_path in templates_and_outputs:
        document_manager = DocumentPlaceholderManager(input_fpath=template_path)
        document_manager.replace_placeholders(output_path=str(output_path), user_info=applicant_data_)
        generated_paths.append(output_path)

    logger.info("Documents generated successfully and saved to disk.")
    return generated_paths


def upload_documents_and_get_urls(partner_id: str, document_paths: list) -> Dict[str, Any]:
    """Upload documents to the pipeline and get signed URLs."""
    logger.info("Posting to Documents Pipeline...")
    document_urls = {}

    for path in document_paths:
        doc_type = "contract" if "contract" in path.name else "proxy"

        # Upload document
        doc_res = laas_documents_pipeline_client.upload_document(
            fpath=path,
            body_in=UploadDocument(
                partner_id=partner_id,
                user_id="test_romulo",
                skip_processing=True,
            ),
        )

        # Get signed URL
        signed_url_res = laas_documents_pipeline_client.get_document(doc_res["document_id"], add_location_get_url=True, expiration=72 * 3600)
        signed_pdf_upload_url = laas_documents_pipeline_client.post_documents_upload_url(path.with_suffix(".pdf").name)
        logger.info(f"Signed PDF upload URL: {signed_pdf_upload_url}")

        document_urls[doc_type] = {
            "path": path,
            "document_id": doc_res["document_id"],
            "url": signed_url_res["location_get_url"],
            "pdf_upload_url": signed_pdf_upload_url,
        }
    return document_urls


def send_document_notification(claim_id: str, document_urls: Dict[str, Any]):
    """Send notification about generated documents to Slack."""
    # Build document links dynamically
    document_links = []
    for doc_type, doc_info in document_urls.items():
        if isinstance(doc_info, dict) and "url" in doc_info:
            doc_name = doc_type.title() if doc_type == "contract" else "Procuração"
            document_links.append(f":link: <{doc_info['url']}|Ver {doc_name}>")

    document_links_text = "\n".join(document_links)

    alert_res = publish_alert(
        sns_client=sns_client,
        msg_dict=f""":information_source: [AVISO] Documentos gerados com sucesso
• Cliente: {claim_id}
:link: <{urls.claim(claim_id)}|Abrir Claim>
{document_links_text}""",
        channel_name=cfg.external_services.LIA_DOCUMENTS_SLACK_CHANNEL_NAME,
    )
    logger.info(f"Alert response: {alert_res}")


def send_docs_signature(
    claim_id: str,
    requester_phone: str,
    requester_name: str,
    partner_name: SignerName,
    document_path: Path,
    document_type: ClaimSignableDocumentType,
) -> bool:
    """Send documents for signature."""

    # Format phone number using the validation function
    phone_number = validate_phone_number(requester_phone)

    try:
        signers = [SignerInput(name=requester_name, phone=phone_number, action="SIGN")]
        if cfg.STAGE == "production":
            signers.append(partners_signers[partner_name])

        autentique_client = get_autentique_client_for_signer(partner_name)
        authentique_doc_res = autentique_client.create_document(
            document=DocumentInput(name="Contrato de Prestação de Serviços", refusable=False, sortable=False),
            signers=signers,
            file_path=document_path,
        )
    except Exception as e:
        logger.error(f"Error in send_docs_signature: {e}. Phone Number used: {phone_number}")
        return False

    requester_signature_idx = authentique_doc_res["signatures"].index(
        next(
            (
                s
                for s in authentique_doc_res["signatures"]
                if s["name"] == requester_name and s["action"]["name"] == "SIGN" and s["name"] not in ["Daniele Carreira"]
            ),
            None,
        )
    )
    if authentique_doc_res["id"]:
        resp = laas_client.create_signable_document(
            claim_id=claim_id,
            name="Contrato de Prestação de Serviços e Procuração",
            external_id=authentique_doc_res["id"],
            signature_external_id=authentique_doc_res["signatures"][requester_signature_idx]["public_id"],
            signature_created_at=authentique_doc_res["signatures"][requester_signature_idx]["created_at"],
            type=document_type,
        )
        logger.info(f"Response from LAAS: {resp}")
        logger.info(f"Document sent to Autentique successfully: {authentique_doc_res['id']}")
        return True
    else:
        return False


def validate_phone_number(phone_number: str) -> str:
    """
    Validates and formats a phone number to ensure it's in the correct format.

    Args:
        phone_number (str): The phone number to validate and format

    Returns:
        str: The formatted phone number with proper country code
    """
    # Remove any non-digit characters
    cleaned_number = "".join(filter(str.isdigit, phone_number))

    # If number already has a plus sign, preserve it
    has_plus = phone_number.startswith("+")

    # Handle Brazilian numbers (default assumption)
    if not has_plus:
        # Add country code if not present
        if not cleaned_number.startswith("55"):
            cleaned_number = "55" + cleaned_number

        # Add the plus sign
        formatted_number = "+" + cleaned_number
    else:
        formatted_number = "+" + cleaned_number

    # For Brazilian numbers, ensure the 9 digit is present for mobile
    if formatted_number.startswith("+55") and len(formatted_number) == 13:
        # Insert the 9 digit after DDD (area code)
        formatted_number = formatted_number[:5] + "9" + formatted_number[5:]

    logger.debug(f"Phone number formatted: {phone_number} -> {formatted_number}")

    return formatted_number


def merge_pdf_files(pdfs_paths: List[Path], output_path: Optional[Path] = None) -> Path:
    """Merges multiple PDF files into one.

    Args:
        pdfs_paths: List of PDF file paths to merge
        output_path: Output path for merged PDF. Defaults to temp path.

    Returns:
        Path to merged PDF

    Raises:
        FileNotFoundError: If PDF file not found
        ValueError: If error reading/writing PDFs
    """
    # Generate output path if not provided
    output_path = output_path or Path(f"/tmp/merged_{int(time.time())}.pdf")

    # Validate input files exist and are readable
    for pdf_path in pdfs_paths:
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        try:
            # Test if file is readable
            with pdf_path.open("rb") as f:
                PdfReader(f)
        except Exception as e:
            raise ValueError(f"Error reading PDF file {pdf_path}: {e}")

    # Create a PDF merger object
    merger = PdfWriter()

    # Append each PDF
    for pdf_path in pdfs_paths:
        try:
            logger.debug(f"Appending {pdf_path} to {output_path}")
            with pdf_path.open("rb") as f:
                merger.append(f)
        except Exception as e:
            raise ValueError(f"Error appending PDF {pdf_path}: {e}")

    # Create output directory if it doesn't exist
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Write the merged PDF to the output path
    try:
        with output_path.open("wb") as f:
            merger.write(f)
    except Exception as e:
        raise ValueError(f"Error writing merged PDF to {output_path}: {e}")

    logger.debug(f"Successfully merged PDFs: {pdfs_paths} into {output_path}")
    return output_path


def convert_docx_to_pdf(docx_signed_get_url: str, pdf_signed_put_url: str) -> requests.Response:
    url = f"{cfg.external_services.FILE_CONVERTER_HOST}/convert_to_pdf"
    body = {"input_url": docx_signed_get_url, "output_url": pdf_signed_put_url}
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"basic {cfg.secrets.FILE_CONVERTER_SECRET_KEY.get_secret_value()}",
    }
    resp = requests.post(url, json=body, headers=headers)
    return resp


def download_s3_file(s3_location: str) -> Path:
    """
    Downloads a file from an S3 location.

    Args:
        s3_location: The S3 URL in the format s3://bucket-name/path/to/file

    Returns:
        Path object pointing to the downloaded file

    Raises:
        Exception: If download fails
    """
    logger.info(f"Downloading file from S3 location: {s3_location}")
    try:
        # Extract bucket and key from S3 location
        bucket, key = s3_location.replace("s3://", "").split("/", 1)

        # Create a temporary file path
        file_name = Path(key).name
        local_path = Path(f"/tmp/{file_name}")

        # Download the file
        s3_client = boto3.client("s3")
        s3_client.download_file(bucket, key, str(local_path))

        return local_path
    except Exception as e:
        logger.error(f"Error downloading file from S3: {e}")
        raise
