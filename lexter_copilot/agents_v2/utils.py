import asyncio
import base64
import os
import tempfile
import uuid
from io import BytesIO
from pathlib import Path
from typing import List, Optional

import fitz
import httpx
from PIL import Image

from lexter_copilot import schemas
from lexter_copilot.constants import GSI1, GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.documents import get_documents
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.utils import download_file


def convert_action_to_case(action: schemas.CreateOnePieceAction, input_: schemas.PostChatMessageBody) -> case_schemas.Case:
    if hasattr(action, "case") and action.case:  # see how to add this property to the schema (circular import occurs)
        return action.case
    case_id = input_.header_args.request_id or input_.messages[-1].id
    legal_case_dict = action.model_dump(exclude_none=True)
    legal_case_dict["id"] = case_id
    legal_case_dict["user_id"] = input_.header_args.user_id or "unknown"
    case = case_schemas.Case(**legal_case_dict)
    return case


async def convert_user_inputs_to_case_documents_async(
    user_inputs: List[schemas.FileUserInput],
    case_id: str,
    doc_type: str,
) -> List[case_schemas.CaseDocument]:
    """Convert list of user inputs to case documents asynchronously."""
    logger.info("Converting user inputs to case documents asynchronously")
    if not user_inputs:
        return []

    if all(user_input.file.documentId for user_input in user_inputs):
        document_ids = [user_input.file.documentId for user_input in user_inputs]
        dp_documents = get_documents(document_ids=document_ids)
    elif all(user_input.file.cortexId for user_input in user_inputs):
        cortex_document_ids = [user_input.file.cortexId for user_input in user_inputs]
        dp_documents = get_documents(cortex_document_ids=cortex_document_ids)
    else:
        raise ValueError("Either document_ids or cortex_document_ids must be provided")

    logger.info(f"Downloading {len(dp_documents)} documents")
    # TODO: fix this
    # tasks = [download_file_async(doc.location_get_url) for doc in dp_documents]
    # file_paths = await asyncio.gather(*tasks)
    file_paths = [download_file(doc.location_get_url) for doc in dp_documents]
    text_paths = [download_file(doc.text_location_get_url) for doc in dp_documents]

    logger.info(f"Downloaded {len(file_paths)} documents")

    documents = []
    for dp_doc, fpath, text_path in zip(dp_documents, file_paths, text_paths):
        doc_dict = dp_doc.model_dump(exclude_none=True, exclude={PK, SK, GSI1, GSI1_PK, GSI1_SK})
        doc_dict["fpath"] = fpath
        doc_dict["ocr_path"] = text_path
        doc_dict["ocr_text"] = text_path.read_text()
        doc_dict["case_id"] = case_id
        doc_dict["doc_type"] = doc_type
        documents.append(case_schemas.CaseDocument.model_validate(doc_dict))

    logger.info(f"Converted {len(documents)} documents")
    return documents


async def download_file_async(url: str) -> Path:
    """Download file from URL and save to temp directory"""
    logger.debug("Downloading file")

    # Create temp file with original extension
    original_filename = os.path.basename(url.split("?")[0])
    _, ext = os.path.splitext(original_filename)
    tmp_file = Path("/tmp") / f"{next(tempfile._get_candidate_names())}{ext}"

    attempts = 3
    last_exception = None

    async with httpx.AsyncClient() as client:
        for attempt in range(attempts):
            try:
                async with client.stream("GET", url) as response:
                    response.raise_for_status()

                    with open(tmp_file, "wb") as f:
                        async for chunk in response.aiter_bytes():
                            f.write(chunk)

                return tmp_file

            except Exception as e:
                last_exception = e
                if tmp_file.exists():
                    tmp_file.unlink()

                if attempt < attempts - 1:
                    logger.warning(f"Download attempt {attempt + 1} failed, retrying...")
                    continue
                else:
                    logger.error(f"All {attempts} download attempts failed")
                    raise last_exception


def test_convert_user_inputs_to_case_documents_async():
    from lexter_copilot.core.config import cfg

    if cfg.STAGE != "staging":
        return
    user_inputs = [
        schemas.FileUserInput(file=schemas.File(id="af0affcd-0527-4251-bd78-5b98c27d982b", cortexId="62735")),
        schemas.FileUserInput(file=schemas.File(id="e10996ba-ddaa-4b6d-b369-01af4800ffda", cortexId="62721")),
        schemas.FileUserInput(file=schemas.File(id="c326ad85-62b3-4978-95a6-96a9585efd0e", cortexId="62726")),
        schemas.FileUserInput(file=schemas.File(id="00722e0b-e0ea-4c39-b0d2-375f6725c577", cortexId="62720")),
        schemas.FileUserInput(file=schemas.File(id="460fa337-3044-471e-a679-7bbe78bcf14a", cortexId="62719")),
        schemas.FileUserInput(file=schemas.File(id="2406c9fd-1104-4cab-b6d6-8ce295e2a3ab", cortexId="62739")),
        schemas.FileUserInput(file=schemas.File(id="033c1660-40cc-44db-85df-ee477fb48d0a", cortexId="62725")),
        schemas.FileUserInput(file=schemas.File(id="e006484e-2aac-48e3-86eb-ff4415dc90c1", cortexId="62727")),
        schemas.FileUserInput(file=schemas.File(id="676a13cd-3821-4e1c-95ac-140ee75bc1e5", cortexId="62731")),
        schemas.FileUserInput(file=schemas.File(id="6d70ae6d-5edc-4af3-a8fd-014df7079199", cortexId="62724")),
        schemas.FileUserInput(file=schemas.File(id="d7a09632-12fe-4ff9-9535-75ed1683a122", cortexId="62738")),
        schemas.FileUserInput(file=schemas.File(id="0968c600-59f5-4f9a-ae59-d6c103919f55", cortexId="62734")),
        schemas.FileUserInput(file=schemas.File(id="81536083-b77f-43cd-a5f8-8f134011997f", cortexId="62733")),
        schemas.FileUserInput(file=schemas.File(id="a91273af-030f-4aae-9b9a-6ab0350f1a42", cortexId="62723")),
        schemas.FileUserInput(file=schemas.File(id="d9f5dd32-2e90-4c38-93ad-24aafb8127cf", cortexId="62728")),
        schemas.FileUserInput(file=schemas.File(id="8b08fa0c-b453-47c6-9b00-409f0f990f2a", cortexId="62736")),
        schemas.FileUserInput(file=schemas.File(id="f5b7d1c5-c493-4366-ab9d-f77405151a8f", cortexId="62722")),
        schemas.FileUserInput(file=schemas.File(id="c82189e7-f058-446c-bb19-c582f0e036d2", cortexId="62732")),
        schemas.FileUserInput(file=schemas.File(id="fc1a0561-708b-4439-ad34-5af05097ea10", cortexId="62737")),
        schemas.FileUserInput(file=schemas.File(id="8e58c693-c70f-4d1c-be93-695f18bb5e67", cortexId="62730")),
        schemas.FileUserInput(file=schemas.File(id="95f432e9-2bda-4983-821e-f8cd05f5d810", cortexId="62729")),
        schemas.FileUserInput(file=schemas.File(id="88b16133-6f2b-4c43-b596-281c17ff4d45", cortexId="62740")),
    ]
    documents = asyncio.run(convert_user_inputs_to_case_documents_async(user_inputs, "123", "evidence"))
    assert len(documents) == 22
    for doc in documents:
        assert doc.fpath.exists()


def get_digits_prefix(string: Optional[str], num_digits: int = 9) -> str:
    if string is None:
        return ""
    digits = "".join(filter(str.isdigit, string))
    return digits[:num_digits]


def convert_pdf_to_images(pdf_path: str) -> List[Image.Image]:
    """
    Converts a PDF file to a list of PIL Image objects.

    Args:
        pdf_path (str): Path to the PDF file.

    Returns:
        List[Image.Image]: List of PIL Image objects.
    """
    pdf_document = fitz.open(pdf_path)
    return [Image.frombytes("RGB", [page.get_pixmap().width, page.get_pixmap().height], page.get_pixmap().samples) for page in pdf_document]


def save_images_as_pdf(images: List[Image.Image], fpath: Optional[Path] = None) -> Path:
    """
    Saves a list of PIL Image objects as a PDF file.

    Args:
        images (List[Image.Image]): List of PIL Image objects to save.
        fpath (Optional[Path]): Path where to save the PDF file. If None, creates a temporary file.

    Returns:
        Path: Path to the saved PDF file.
    """
    if not images:
        raise ValueError("No images provided")

    if fpath is None:
        fpath = Path(f"/tmp/images_{uuid.uuid4()}.pdf")

    # Create parent directory if it doesn't exist
    if fpath.parent:
        fpath.parent.mkdir(parents=True, exist_ok=True)

    # Convert first image to PDF
    images[0].save(fpath, "PDF", save_all=True, append_images=images[1:], resolution=100.0)  # Append the rest of the images

    return fpath


def calculate_chunk_sizes(total_items: int, num_chunks: int) -> List[int]:
    """
    Calculate chunk sizes to evenly distribute items across chunks.

    Args:
        total_items (int): Total number of items to distribute.
        num_chunks (int): Number of chunks to distribute items into.

    Returns:
        List[int]: A list of chunk sizes.
    """
    base_size = total_items // num_chunks
    remainder = total_items % num_chunks

    chunk_sizes = [base_size] * num_chunks

    for i in range(remainder):
        chunk_sizes[i] += 1

    return chunk_sizes


def encode_image(image: Image.Image) -> str:
    """
    Encode a PIL Image object to a base64 string.

    Args:
        image (Image.Image): PIL Image object to encode.

    Returns:
        str: Base64 encoded string of the image.
    """
    buffered = BytesIO()
    image.save(buffered, format="PNG", optimize=True, quality=95)
    return base64.b64encode(buffered.getvalue()).decode("utf-8")


def test_save_images_as_pdf() -> Path:
    """
    Test function that creates a PDF with 5 pages using the logo icon image.

    Returns:
        Path: Path to the saved PDF file.
    """
    # Load the test image
    test_image_path = Path("/workspaces/lexter-copilot-api/lexter_copilot/front/assets/imgs/logo_icon.jpg")
    test_image = Image.open(test_image_path)

    # Create list with 5 copies of the image
    images = [test_image] * 5

    # Save as PDF in a temporary location
    output_path = Path(__file__).parent / "data" / "test_pdf.pdf"
    result_path = save_images_as_pdf(images, output_path)
    result_path.absolute()

    logger.info(f"Test PDF saved to: {result_path}")
    return result_path


if __name__ == "__main__":
    test_convert_user_inputs_to_case_documents_async()
