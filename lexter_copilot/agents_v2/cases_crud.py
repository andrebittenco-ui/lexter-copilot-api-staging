import json
import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

from lexter_copilot import schemas
from lexter_copilot.agents_v2.logic.generate_executions_report import generate_executions_report
from lexter_copilot.agents_v2.logic.lines_to_html import convert_case_markdown_files
from lexter_copilot.agents_v2.utils import get_digits_prefix
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import SRC_DIR
from lexter_copilot.schemas import cases as case_schemas

# Define base directory for case storage
CASES_DB_DIR = SRC_DIR / "data/cases_db"


def is_lambda_environment() -> bool:
    """Check if the code is running in an AWS Lambda environment."""
    return "AWS_LAMBDA_FUNCTION_NAME" in os.environ


def get_writable_directory() -> Path:
    """Get the appropriate writable directory based on the environment."""
    if is_lambda_environment():
        return Path("/tmp")
    else:
        return CASES_DB_DIR


def export_case_to_markdown_files(
    agent_full_name: str,
    case: case_schemas.Case,
    tasks_cfg: Dict[str, case_schemas.Task],
    convert_to_html: bool = False,
    export_input_file: bool = False,
    zip_results: bool = False,
) -> Optional[Path]:
    """Export case data to markdown and yaml files."""
    save_case(agent_full_name, case)

    case_dir, outputs_dir = setup_case_directories(agent_full_name, case)

    # Save various outputs
    if export_input_file:
        export_and_save_input_file(agent_full_name, case, case_dir)
    save_task_outputs(case, tasks_cfg, outputs_dir)
    save_tasks_config(tasks_cfg, case_dir)
    generate_executions_report(case.task_executions, case_dir)
    save_html_output(case, agent_full_name, case_dir)
    _consolidate_and_export_qa(case, tasks_cfg, case_dir)
    _export_documents_table(case, case_dir)

    if convert_to_html:
        convert_case_markdown_files(case_dir)
        _save_single_html_report(case, agent_full_name, case_dir)

    # Export output to output.json if it exists
    if hasattr(case, agent_full_name):
        output = getattr(case, agent_full_name)
        output_path = case_dir / "output.json"
        output_path.write_text(output.model_dump_json(exclude_none=True))

    if zip_results:
        zip_path = case_dir.parent / f"{case.id}.zip"
        shutil.make_archive(str(zip_path.with_suffix("")), "zip", case_dir)
        return zip_path

    return None


def get_case_path(agent_full_name: str, case_id: str) -> Path:
    """Get the path for case data storage"""
    writable_dir = get_writable_directory()
    return writable_dir / agent_full_name / case_id / "case_data.json"


def load_case(
    agent_full_name: str,
    case_id: str,
    overwrite: bool = False,
) -> Optional[case_schemas.Case]:
    """Load case data from local storage if it exists.

    Args:
        case_id: The ID of the case to load
        full_name: Optional full name of output to parse into OutputBody schema

    Returns:
        The loaded case if found, None otherwise
    """
    case_path = get_case_path(agent_full_name, case_id)
    if not case_path.exists():
        logger.warning(f"Case {case_id} not found at '{case_path}'")
        return None

    try:
        with open(case_path, "r", encoding="utf-8") as f:
            case_data = json.loads(f.read())

            # Only keep fields defined in LegalCase schema if overwrite is True
            if overwrite:
                case_data = {k: v for k, v in case_data.items() if k in case_schemas.Case.model_fields}
                case_data["task_executions"] = {}

            case = case_schemas.Case(**case_data)

            output = getattr(case, agent_full_name, None)
            if output:
                output = schemas.OutputBody(**output)
                setattr(case, agent_full_name, output)

            return case

    except (json.JSONDecodeError, IOError) as e:
        logger.error(f"Failed to load case {case_id}: {e}")
        return None


def save_case(agent_full_name: str, case: case_schemas.Case):
    """Save current case data to local storage"""
    case_path = get_case_path(agent_full_name, case.id)
    case_path.parent.mkdir(parents=True, exist_ok=True)
    case_json = case.model_dump_json(indent=2, exclude_none=True)
    if case_json:
        with open(case_path, "w") as f:
            f.write(case_json)
    logger.info(f"'{get_digits_prefix(case.id)}': Case saved to '{case_path.relative_to(case_path.parent)}'")


def setup_case_directories(agent_full_name: str, case: case_schemas.Case) -> tuple[Path, Path]:
    """Setup and clean case directories"""
    case_dir = get_case_path(agent_full_name, case.id).parent
    case_dir.mkdir(parents=True, exist_ok=True)

    outputs_dir = case_dir / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    # Clean existing markdown files
    for file in case_dir.glob("*.md"):
        file.unlink()
    for file in outputs_dir.glob("*.md"):
        file.unlink()

    return case_dir, outputs_dir


def export_and_save_input_file(
    agent_full_name: str,
    case: case_schemas.Case,
    case_dir: Path,
) -> None:
    """Save case input data to a markdown file."""
    input_file_path = case_dir / "input.md"
    try:
        INPUT_KEYS = [
            "id",
            "client",
            "area",
            "legal_piece_micro_type",
            "legal_piece_macro_type",
            "case_breakdown",
            "documents",
        ]
        input_dict = {key: value for key, value in case.model_dump(exclude_none=True).items() if key in INPUT_KEYS}
        logger.debug(f"Input keys: {input_dict.keys()}")
        input_md = prepare_input_md(input_dict)
        with open(input_file_path, "w", encoding="utf-8") as f:
            f.write(input_md)
    except IOError as e:
        logger.error(f"Failed to write input file: {e}")
        raise


def prepare_input_md(
    input_dict: dict,
    level: int = 1,
    max_value_length: int = 200,
) -> str:
    """Convert dictionary to markdown with headers.

    Args:
        input_dict: Input dictionary
        level: Header level (1-6)
        max_value_length: Max length before truncating values
    """
    if not 1 <= level <= 6:
        raise ValueError("Header level must be between 1 and 6")

    if input_dict is None:
        return "None\n\n"

    md_lines = []
    for key, value in input_dict.items():
        md_lines.append(f"{'#' * level} {key}\n")

        if value is None:
            md_lines.append("None\n\n")
        elif isinstance(value, dict):
            if not value:
                md_lines.append("Empty dict\n\n")
            else:
                md_lines.append(f"{prepare_input_md(value, min(level + 1, 6), max_value_length)}\n")
        elif isinstance(value, list):
            if not value:
                md_lines.append("Empty list\n\n")
            else:
                for item in value:
                    if isinstance(item, dict):
                        md_lines.append(prepare_input_md(item, min(level + 1, 6), max_value_length))
                    else:
                        md_lines.append(f"{str(item)}\n\n")
        else:
            str_value = str(value)
            if len(str_value) > max_value_length:
                md_lines.append(f"{str_value[:max_value_length]}... (truncated)\n\n")
            else:
                md_lines.append(f"{str_value}\n\n")

    return "".join(md_lines)


def save_task_outputs(case: case_schemas.Case, tasks_cfg: Dict[str, case_schemas.Task], outputs_dir: Path) -> None:
    """Save individual task outputs"""
    for field_name, field_value in case:
        if not isinstance(field_value, dict):
            continue

        for iter_num, iter_result in field_value.items():
            if not isinstance(iter_result, dict) or "output" not in iter_result:
                continue

            pos = tasks_cfg[field_name].pos if field_name in tasks_cfg else 99
            save_individual_output_file(outputs_dir, pos, field_name, iter_num, iter_result["output"])


def save_individual_output_file(case_output_dir: Path, task_pos: int, task_name: str, task_iteration: str, result: str) -> None:
    """Save individual task output to a markdown file."""
    output_file_path = case_output_dir / f"{task_pos:02d}_{task_name}_iter{task_iteration}.md"
    try:
        with open(output_file_path, "w", encoding="utf-8") as f:
            f.write(result)
    except IOError as e:
        logger.error(f"Failed to write output file for {task_name}: {e}")
        raise


def save_tasks_config(tasks_cfg: Dict[str, case_schemas.Task], case_dir: Path) -> None:
    """Save tasks configuration to YAML"""
    tasks_cfg_yaml_path = case_dir / "tasks_cfg.yaml"
    try:
        with open(tasks_cfg_yaml_path, "w", encoding="utf-8") as f:
            yaml.dump(
                {task_name: task.model_dump(exclude_none=True) for task_name, task in tasks_cfg.items()},
                f,
                default_flow_style=False,
                sort_keys=False,
                allow_unicode=True,
                indent=4,
            )
    except IOError as e:
        logger.error(f"Failed to write tasks configuration to yaml file: {e}")
        raise


def save_html_output(case: case_schemas.Case, agent_full_name: str, case_dir: Path) -> None:
    """Save HTML output if available"""
    output = getattr(case, agent_full_name, None)
    if not output or not isinstance(output, schemas.OutputBody):
        return

    action = output.messages[-1].actions[0]
    if not isinstance(action, schemas.ReplaceEntireDocumentActionFormatted):
        return

    # Save HTML file if exists
    if action.html_str:
        with open(case_dir / "output.html", "w", encoding="utf-8") as f:
            f.write(action.html_str)


def _consolidate_and_export_qa(case: case_schemas.Case, tasks_cfg: Dict[str, case_schemas.Task], case_dir: Path) -> str:
    """Consolidate QA analysis results from all QA tasks into a markdown report."""
    consolidated_qa_output = ["# Resultado da Análise de Qualidade\n"]

    # Get all QA tasks and sort them
    qa_results = []
    for field_name, field_value in case.__dict__.items():
        if not isinstance(field_value, dict) or not field_name.startswith("qa_"):
            continue
        qa_results.append((field_name, field_value))

    # Sort QA results (qa_summary first, then by position)
    qa_results.sort(key=lambda x: (0 if x[0] == "qa_summary" else 1, x[1].get("pos", float("inf")), x[0]))

    # Process each QA task
    for task_name, task_results in qa_results:
        if not task_results or "0" not in task_results or "output" not in task_results["0"]:
            continue

        task_output = task_results["0"]["output"]
        task_name = task_results.get("name", task_name)

        consolidated_qa_output.extend([f"## {task_name.upper()}\n", f"{task_output.strip()}\n\n", "---\n\n"])

    # Save and return results
    qa_content = "".join(consolidated_qa_output)
    if len(consolidated_qa_output) > 1:
        qa_output_path = case_dir / "qa_analysis.md"
        with open(qa_output_path, "w", encoding="utf-8") as f:
            f.write(qa_content)

    return qa_content


def _export_documents_table(case: case_schemas.Case, case_dir: Path) -> None:
    """Export a table showing which fields are populated for each document."""
    if not case.documents:
        return

    # Define fields to check based on CaseDocument schema
    fields = ["ocr_path", "ocr_text", "document_type", "summary", "detailed_description", "case_related_description"]

    # Create markdown table header
    table_lines = ["# Documents Analysis\n\n"]
    table_lines.append("| Document Name (ID) | " + " | ".join(fields) + " |\n")
    table_lines.append("|" + "|".join(["---"] * (len(fields) + 1)) + "|\n")

    # Add a row for each document
    for doc in case.documents:
        name_with_id = f"{doc.name or 'Unnamed'} ({doc.document_id})" if doc.document_id else doc.name or "Unnamed"
        row = [name_with_id]  # First column is document name with ID
        for field in fields:
            value = getattr(doc, field, None)
            # Use ✅ for populated fields, ❌ for empty ones
            row.append("✅" if value else "❌")
        table_lines.append("| " + " | ".join(row) + " |\n")

    # Save table to file
    docs_table_path = case_dir / "documents_analysis.md"
    with open(docs_table_path, "w", encoding="utf-8") as f:
        f.write("".join(table_lines))


def _save_single_html_report(case: case_schemas.Case, agent_full_name: str, case_dir: Path) -> None:
    """Create a single HTML report with expandable cards for each key-value pair."""
    html_content = _generate_html_content(case, agent_full_name)
    _save_html_file(html_content, case, case_dir)


def _generate_html_content(case: case_schemas.Case, agent_full_name: str) -> str:
    """Generate the HTML content for the report."""
    input_cards, intermediate_cards, qa_cards, output_cards = _generate_section_cards(case, agent_full_name)

    return _get_html_template().format(
        case_id=case.id,
        inputs_content="\n".join(input_cards),
        intermediate_content="\n".join(intermediate_cards),
        qa_content="\n".join(qa_cards),
        outputs_content="\n".join(output_cards),
    )


def _generate_section_cards(case: case_schemas.Case, agent_full_name: str) -> Tuple[List[str], List[str], List[str], List[str]]:
    """Generate cards for each section of the report."""
    input_cards = []
    intermediate_cards = []
    qa_cards = []
    output_cards = []

    case_dict = case.model_dump(exclude_none=True)

    for key, value in sorted(case_dict.items()):
        if key == agent_full_name and isinstance(value, dict):
            _add_agent_output_cards(key, value, output_cards)
        elif key.startswith("qa_") and value:
            qa_cards.append(_create_card(key, value))
        elif key in _get_input_keys() and value:
            input_cards.append(_create_card(key, value))
        elif value:
            intermediate_cards.append(_create_card(key, value))

    return input_cards, intermediate_cards, qa_cards, output_cards


def _add_agent_output_cards(agent_key: str, value: Dict, output_cards: List[str]) -> None:
    """Add cards for agent-specific outputs."""
    for output_key, output_value in sorted(value.items()):
        if output_value:
            output_cards.append(_create_card(f"{agent_key} - {output_key}", output_value))


def _create_card(title: str, content: str) -> str:
    """Create an HTML card with expandable content."""
    formatted_content = _format_value(content)
    return f"""<div class="card">
            <div class="card-header">
                <h3 style="margin: 0">{title}</h3>
            </div>
            <div class="card-content">
                {formatted_content}
            </div>
        </div>"""


def _format_value(value) -> str:
    """Format different value types into HTML."""
    if value is None:
        return "<em>None</em>"
    elif isinstance(value, list):
        items = [f'<div class="list-item">• {_format_value(item)}</div>' for item in value]
        return "\n".join(items)
    elif isinstance(value, dict):
        return _format_dict_value(value)
    elif isinstance(value, str) and (value.startswith("#") or value.startswith("-")):
        return f'<div class="markdown">{value}</div>'
    else:
        return str(value)


def _format_dict_value(value: Dict) -> str:
    """Format dictionary values into HTML."""
    items = []
    for k, v in sorted(value.items(), key=lambda x: str(x[0])):
        items.append(f'<div class="list-item">' f'<span class="dict-key">{k}:</span>' f'<span class="dict-value">{_format_value(v)}</span>' f"</div>")
    return "\n".join(items)


def _get_input_keys() -> List[str]:
    """Return list of input keys."""
    return [
        "id",
        "client",
        "area",
        "legal_piece_micro_type",
        "legal_piece_macro_type",
        "case_breakdown",
        "documents",
    ]


def _save_html_file(html_content: str, case: case_schemas.Case, case_dir: Path) -> None:
    """Save HTML content to file."""
    html_path = case_dir / "case_report.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    logger.info(f"'{get_digits_prefix(case.id)}': Saved HTML report to '{html_path.relative_to(html_path.parent)}'")


def _get_html_template() -> str:
    """Return the HTML template string."""
    return """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Case Report</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 40px;
        }}
        .card {{
            border: 1px solid #ddd;
            border-radius: 4px;
            margin-bottom: 10px;
        }}
        .card-header {{
            background-color: #f8f9fa;
            padding: 10px;
            cursor: pointer;
            border-bottom: 1px solid #ddd;
        }}
        .card-header:hover {{
            background-color: #e9ecef;
        }}
        .card-content {{
            padding: 15px;
            display: none;
            white-space: pre-wrap;
        }}
        .expanded .card-content {{
            display: block;
        }}
        .list-item {{
            margin-left: 20px;
            margin-bottom: 5px;
        }}
        .dict-key {{
            font-weight: bold;
            color: #2c5282;
        }}
        .dict-value {{
            margin-left: 10px;
        }}
        .markdown {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
        }}
        .section {{
            margin-bottom: 40px;
            padding: 20px;
            border: 1px solid #e2e8f0;
            border-radius: 8px;
        }}
        .section-title {{
            font-size: 24px;
            color: #2d3748;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #e2e8f0;
        }}
    </style>
</head>
<body>
    <h1>Case Report: {case_id}</h1>
    <div class="section" id="inputs-section">
        <h2 class="section-title">Inputs</h2>
        {inputs_content}
    </div>
    <div class="section" id="intermediate-section">
        <h2 class="section-title">Intermediate Results</h2>
        {intermediate_content}
    </div>
    <div class="section" id="qa-section">
        <h2 class="section-title">Quality Analysis</h2>
        {qa_content}
    </div>
    <div class="section" id="outputs-section">
        <h2 class="section-title">Outputs</h2>
        {outputs_content}
    </div>
    <script>
        document.querySelectorAll('.card-header').forEach(header => {{
            header.addEventListener('click', () => {{
                header.parentElement.classList.toggle('expanded');
            }});
        }});
    </script>
</body>
</html>"""


if __name__ == "__main__":
    from pathlib import Path

    from lexter_copilot.agents_v2 import helper
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent
    from lexter_copilot.core.settings import SRC_DIR

    # Define test case
    case_name = "d159bf42-e7d3-4b49-b812-819bcef6ac81"
    input_how = "case_id"

    # Initialize agent
    agent = Agent()

    # Load case data
    case_id = agent.__full_name__ + "_" + case_name
    input_, action = helper.get_inputs_from_case_id(agent.__full_name__, case_id)

    # Load configs into agent
    agent.load_configs(input_.header_args, action.case)

    # Prepare case directory
    case_dir = get_case_path(agent.__full_name__, agent.case.id).parent
    assert case_dir.exists()

    # Export case files
    agent_full_name = agent.__full_name__
    case = agent.case
    tasks_cfg = agent.tasks_cfg
    convert_to_html = True
    export_input_file = True
    export_case_to_markdown_files(agent_full_name, case, tasks_cfg, convert_to_html=convert_to_html, export_input_file=export_input_file)
