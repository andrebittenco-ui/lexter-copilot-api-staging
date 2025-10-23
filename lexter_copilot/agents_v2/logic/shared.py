import hashlib
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from lexter_copilot import schemas
from lexter_copilot.schemas import cases as case_schemas


def generate_trace_info() -> tuple[str, str, str]:
    return str(uuid.uuid4()), str(uuid.uuid4()), "LKK"


def create_document_id(pdf_path: Path) -> str:
    """Create a deterministic document_id by hashing the document content."""
    document_content = pdf_path.read_bytes()
    return hashlib.md5(str(document_content).encode()).hexdigest()


def get_ocr_fpaths(pdf_path: Path) -> List[Path]:
    pattern = f"*{pdf_path.stem}_ocr.txt"
    return sorted(pdf_path.parent.glob(pattern), reverse=True)


def get_segments_fpaths(case_dir: Path) -> List[Path]:
    pattern = "*_segments.txt"
    return sorted(case_dir.glob(pattern), reverse=True)


def prepare_output_path(case_dir: Path, suffix: str, extension: str = ".txt") -> Path:
    timestamp = datetime.now().strftime("%y%m%d%H%M")
    return case_dir / f"{timestamp}_{suffix}{extension}"


def get_segments_summary_fpath(case_dir: Path) -> Path:
    pattern = "*_segments_summaries.json"
    summary_files = sorted(case_dir.glob(pattern), reverse=True)
    if not summary_files:
        raise FileNotFoundError(f"No segments summary file found in {case_dir}")
    return summary_files[0]


def get_existing_output(case_dir: Path, pattern: str) -> Optional[Path]:
    existing_outputs = sorted(case_dir.glob(pattern), reverse=True)
    return existing_outputs[0] if existing_outputs else None


def extract_pages(ocr_text: str, max_pages: Optional[int] = None) -> Dict[int, str]:
    page_pattern = re.compile(r'<page id=(?:")?(\d+)(?:")?>(?:\n)?(.*?)(?:\n)?</page>', re.DOTALL)
    pages_dict = {int(match.group(1)): match.group(0) for match in page_pattern.finditer(ocr_text)}
    if max_pages:
        pages_dict = {page_id: page_content for page_id, page_content in pages_dict.items() if page_id <= max_pages}
    return pages_dict


def test_extract_pages():
    # Test with integer page id
    ocr_text_int = "<page id=1>\ncontent_here\n</page>\n<page id=2>\nmore_content\n</page>"
    result_int = extract_pages(ocr_text_int)
    assert result_int == {1: "<page id=1>\ncontent_here\n</page>", 2: "<page id=2>\nmore_content\n</page>"}, "Failed to parse integer page ids"

    # Test with string page id
    ocr_text_str = '<page id="1">\ncontent_here\n</page>\n<page id="2">\nmore_content\n</page>'
    result_str = extract_pages(ocr_text_str)
    assert result_str == {1: '<page id="1">\ncontent_here\n</page>', 2: '<page id="2">\nmore_content\n</page>'}, "Failed to parse string page ids"

    # Test with max_pages
    ocr_text_multi = "<page id=1>\ncontent1\n</page>\n<page id=2>\ncontent2\n</page>"
    result_max = extract_pages(ocr_text_multi, max_pages=1)
    assert len(result_max) == 1, "Failed to limit pages"
    assert 1 in result_max, "Wrong page filtered"
    assert 2 not in result_max, "Should not include page 2 when max_pages=1"


def prepare_page_text(content: str, page_id: int) -> str:
    cleaned_content = content.strip().replace("--- OCR End ---", "").replace("--- OCR Start ---", "")
    return f'<page id="{page_id}">\n{cleaned_content}\n</page>'


def prepare_input_for_message(task_inputs: Dict[str, Any]) -> str:
    """
    Format task inputs into a structured message string with proper indentation.

    Args:
        task_inputs: Dictionary of task inputs to format

    Returns:
        Formatted string with task inputs in a readable hierarchical structure
    """

    def format_multiline(text: str) -> str:
        """Format multiline text by wrapping it in code blocks"""
        if "\n" in str(text):
            return f"\n{text}\n"
        return text

    def format_input(key: str, value: Any, indent: str = "") -> str:
        """
        Format a single input value based on its type.
        Handles nested structures with proper indentation.
        """
        # Handle special types
        if isinstance(value, case_schemas.CaseDocument):
            return prepare_document_for_message(value, indent)

        if isinstance(value, schemas.UserInput):
            return f"{indent}- {key}: {format_multiline(value.text)}\n"

        # Handle collections
        if isinstance(value, (list, tuple)):
            items = []
            for i, item in enumerate(value):
                items.append(format_input(str(i), item, indent + "  "))
            return f"{indent}- {key}:\n{''.join(items)}"

        if isinstance(value, dict):
            items = []
            for k, v in value.items():
                items.append(format_input(k, v, indent + "  "))
            return f"{indent}- {key}:\n{''.join(items)}"

        # Handle primitive values
        return f"{indent}- {key}: {format_multiline(str(value))}\n"

    # Process all inputs with a blank line between each
    formatted = []
    for key, value in task_inputs.items():
        formatted.append(format_input(key, value))
        formatted.append("\n")

    return "".join(formatted)


def prepare_document_for_message(
    document: case_schemas.CaseDocument,
    indent: str = "",
) -> str:
    """Format a document for inclusion in a message"""
    return f"{indent}- Documento {document.name} ({document.context})\n```\n{document.ocr_text}\n```\n"
