import base64
import concurrent.futures
import json
from pathlib import Path

import markdown
import requests

from lexter_copilot import schemas, styles
from lexter_copilot.agents_v2.utils import get_digits_prefix
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import ASSETS_DIR
from lexter_copilot.external_services.clients import documents_pipeline_client

DEFAULT_CSS_FILE = ASSETS_DIR / "index.css"
DEFAULT_CSS = DEFAULT_CSS_FILE.read_text(encoding="utf-8")


def log(msg: str, case_id: str = None, how: str = "info"):
    """Log with case ID prefix if available"""
    log_func = getattr(logger, how, logger.info)
    prefix = get_digits_prefix(case_id)
    log_func(f"{prefix} {msg}")


def convert_case_markdown_files(case_dir: Path) -> None:
    """
    Converts all markdown files in a case directory to HTML files.

    Args:
        case_dir (Path): Path to the case directory containing markdown files
    """
    case_id = case_dir.name if case_dir.name != "consolidated" else None

    # Find all markdown files in case directory
    markdown_files = list(case_dir.glob("**/*.md"))

    if not markdown_files:
        log(f"No markdown files found in {case_dir}", case_id)
        return

    # Create output directory if it doesn't exist
    output_dir = case_dir / "html"
    output_dir.mkdir(exist_ok=True)
    log(f"Created output directory '{output_dir.name}'", case_id)

    # Copy images directory if it exists
    images_dir = case_dir / "images"
    if images_dir.exists():
        output_images_dir = output_dir / "images"
        output_images_dir.mkdir(exist_ok=True)
        for image_file in images_dir.glob("**/*"):
            if image_file.is_file():
                rel_path = image_file.relative_to(images_dir)
                output_path = output_images_dir / rel_path
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(image_file.read_bytes())
        log(f"Copied images directory to '{output_images_dir.relative_to(case_dir)}'", case_id)

    # Convert each markdown file to HTML
    # md_file = markdown_files[1]
    for md_file in markdown_files:
        # Create equivalent HTML output path
        rel_path = md_file.relative_to(case_dir)
        html_path = output_dir / rel_path.with_suffix(".html")
        html_path.parent.mkdir(parents=True, exist_ok=True)

        log(f"Converting {md_file.name} to HTML", case_id, "debug")

        # Read markdown and convert to HTML
        markdown_text = md_file.read_text(encoding="utf-8")
        html = markdown_to_html(markdown_text)

        # Add HTML boilerplate with CSS
        full_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>QA Analysis Results</title>
    <style>
        {DEFAULT_CSS}
    </style>
</head>
<body>
{html}
</body>
</html>"""

        # Write HTML file
        html_path.write_text(full_html, encoding="utf-8")
        log(f"Saved HTML file: {html_path.name}", case_id, "debug")


def markdown_to_html(markdown_text: str) -> str:
    """
    Converts markdown text to HTML using the markdown library.

    Args:
        markdown_text (str): Input markdown text

    Returns:
        str: HTML string
    """
    # Convert single newlines to <br> tags before markdown conversion
    markdown_text = markdown_text.replace("\n", "  \n")

    # Use extensions to support additional markdown features
    html = markdown.markdown(markdown_text, extensions=["extra", "tables", "sane_lists", "toc", "fenced_code"])
    return html


def convert_markdown_to_html_file(input_file: Path, output_file: Path, case_id: str = None) -> None:
    """
    Reads a markdown file and converts it to HTML file.

    Args:
        input_file (Path): Path to input markdown file
        output_file (Path): Path to output HTML file
        case_id (str, optional): Case ID for logging
    """
    log(f"Converting markdown file '{input_file.name}' to HTML", case_id, "debug")

    # Read markdown content
    with input_file.open("r", encoding="utf-8") as f:
        markdown_content = f.read()

    # Convert to HTML using the improved function
    html_content = markdown_to_html(markdown_content)

    # Add HTML boilerplate
    full_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <title>QA Analysis Results</title>
    <style>
        {DEFAULT_CSS}
    </style>
</head>
<body>
{html_content}
</body>
</html>"""

    # Write to output file
    with output_file.open("w", encoding="utf-8") as f:
        f.write(full_html)

    log(f"HTML file saved successfully: {output_file}", case_id)


def convert_file_to_html(input_file: Path, output_file: Path, case_id: str = None) -> None:
    """
    Reads a JSON input file, transforms it to HTML, and saves the output HTML file.

    Args:
    input_file (Path): Path to the input JSON file.
    output_file (Path): Path to save the output HTML file.
    case_id (str, optional): Case ID for logging
    """
    log(f"Converting JSON file {input_file.name} to HTML", case_id, "debug")

    # Read the input JSON file
    with input_file.open("r", encoding="utf-8") as f:
        input_data = json.load(f)

    body = schemas.ReplaceEntireDocumentActionFormatted(**input_data)
    html_content = lines_and_styles_to_html(body.lines, body.stylesMap)

    # Save the HTML content to the output file
    with output_file.open("w", encoding="utf-8") as f:
        f.write(html_content)

    log(f"HTML file saved successfully: {output_file}", case_id)


def lines_and_styles_to_html(
    lines: list[schemas.LineMarkdown],
    styles_map: dict[str, schemas.Style],
    css_file: Path = DEFAULT_CSS_FILE,
) -> str:
    log("Converting formatted document to HTML", None, "debug")

    content = []
    signed_urls_map = _get_signed_urls_for_images(lines)

    for line in lines:
        if line.type == styles.StyleType.PAGE_BREAK:
            content.append(_create_page_break())
            continue

        if line.type == styles.StyleType.IMAGE:
            image_html = _create_image_html(line, signed_urls_map)
            if image_html:
                content.append(image_html)
            continue

        style = styles_map.get(line.type)
        if not style:
            continue

        content.append(_create_styled_text(line.text, style))

    css_content = _get_css_content(css_file)
    return _create_html_document("\n".join(content), css_content)


def _get_signed_urls_for_images(lines: list[schemas.LineMarkdown]) -> dict:
    """Get signed URLs for all images in the document using multithreading"""
    image_locations = [line.location for line in lines if line.type == styles.StyleType.IMAGE]
    if not image_locations:
        log("No images found in document", None, "debug")
        return {}

    log(f"Getting signed URLs for {len(image_locations)} images", None, "info")
    signed_urls = documents_pipeline_client.get_images_presigned_urls(image_locations)
    signed_urls_map = {}

    def download_image(url_tuple):
        location, signed_url = url_tuple
        try:
            log(f"Downloading image from {location}", None, "debug")
            response = requests.get(signed_url)
            response.raise_for_status()
            img_str = base64.b64encode(response.content).decode()
            return location, img_str
        except Exception as e:
            logger.error(f"Error downloading image from {signed_url}: {str(e)}")
            return location, None

    # Use ThreadPoolExecutor to download images in parallel
    log("Starting parallel image downloads", None, "debug")
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        future_to_url = {executor.submit(download_image, (loc, url)): (loc, url) for loc, url in zip(image_locations, signed_urls)}

        for future in concurrent.futures.as_completed(future_to_url):
            location, img_str = future.result()
            if img_str:
                signed_urls_map[location] = img_str
                log(f"Successfully downloaded image from {location}", None, "debug")

    log(f"Downloaded {len(signed_urls_map)} images successfully", None, "info")
    return signed_urls_map


def _create_page_break() -> str:
    """Create HTML for a page break"""
    return '<div class="page-break" style="page-break-after: always; position: absolute; background-color: #f1f1f1; width: 100%; height: 10px; left: 0; user-select: none; pointer-events: none;"></div><br>'


def _create_image_html(line: schemas.LineMarkdown, signed_urls_map: dict) -> str:
    """Create HTML for an image"""
    try:
        img_str = signed_urls_map.get(line.location)
        if not img_str:
            return ""
        return (
            f'<div style="text-align: center;">'
            f'<img src="data:image/png;base64,{img_str}" '
            f'style="max-width: 100%; max-height: 100vh;"/>'
            f"</div>"
        )
    except Exception as e:
        logger.error(f"Error creating HTML for image from location {line.location}: {str(e)}")
        return ""


def _create_styled_text(text: str, style: schemas.Style) -> str:
    """Create HTML for styled text"""
    text = text or ""
    style_attrs = _get_style_attributes(style)
    text = _apply_text_decorations(text, style)

    html = f'<p style="{"; ".join(style_attrs)}">{text}</p>'
    if style.lines_after:
        html += "<br>" * style.lines_after
    return html


def _get_style_attributes(style: schemas.Style) -> list:
    """Get CSS style attributes from Style object"""
    attrs = []
    if style.alignment:
        attrs.append(f"text-align: {style.alignment.lower()}")
    if style.font_size:
        attrs.append(f"font-size: {style.font_size}pt")
    if style.font_name:
        attrs.append(f"font-family: '{style.font_name}'")
    return attrs


def _apply_text_decorations(text: str, style: schemas.Style) -> str:
    """Apply text decorations (underline, bold, uppercase)"""
    if style.underline:
        text = f"<u>{text}</u>"
    if style.bold:
        text = f"<strong>{text}</strong>"
    if style.uppercase:
        text = f'<span style="text-transform: uppercase">{text}</span>'
    return text


def _get_css_content(css_file: Path) -> str:
    """Get CSS content from file or default"""
    if css_file and css_file.exists():
        return css_file.read_text(encoding="utf-8")
    return DEFAULT_CSS


def _create_html_document(content: str, css_content: str) -> str:
    """Create complete HTML document"""
    return f"""
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Documento Formatado</title>
        <style>
            {css_content}
        </style>
    </head>
    <body>
    {content}
    </body>
    </html>
    """


if __name__ == "__main__":
    from pathlib import Path

    from lexter_copilot.core.settings import SRC_DIR

    cases_dir = SRC_DIR / "data/cases_db/agnostic_complaint_v6"
    case_name = "consolidated"
    case_dir = cases_dir / case_name

    log(f"Processing case directory: {case_dir}", case_name)
    convert_case_markdown_files(case_dir)
