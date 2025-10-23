import base64
from typing import Dict, List

import requests

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.services.markdown_html import schemas
from lexter_copilot.services.markdown_html.enums import StyleType

PAGE_BREAK = '<div class="page-break" style=" page-break-after: always; position: absolute; background-color: #F1F1F1; width: 100%; height: 10px; left: 0; user-select: none; pointer-events: none;"></div><br></br>\n\n'


def convert_lines_and_styles_to_html(lines: List[schemas.LineMarkdown], styles_map: Dict[str, schemas.Style]) -> str:
    html_elements = []
    images_signed_urls_map = get_signed_urls_for_images(lines)

    for line in lines:
        if line.type == StyleType.PAGE_BREAK:
            html_elements.append(PAGE_BREAK)
            continue

        if line.type == StyleType.DOC_TAB_BREAK:
            continue

        if line.type == StyleType.IMAGE:
            html_elements.append(process_image_line(line, images_signed_urls_map))
            continue

        line_style = styles_map.get(line.type.value)
        if not line_style:
            continue

        html_elements.append(create_html_element(line, line_style))

    html_content = "\n".join(html_elements)
    return wrap_html_template(html_content)


def get_signed_urls_for_images(lines: List[schemas.LineMarkdown]) -> Dict[str, str]:
    image_locations = [line.location for line in lines if line.type == StyleType.IMAGE and line.location]
    if not image_locations:
        return {}
    signed_urls = documents_pipeline_client.get_images_presigned_urls(image_locations)
    return dict(zip(image_locations, signed_urls))


def process_image_line(line: schemas.LineMarkdown, signed_urls_map: Dict[str, str]) -> str:
    try:
        if not line.location:
            return ""
        signed_url = signed_urls_map[line.location]
        response = requests.get(signed_url)
        response.raise_for_status()
        img_str = base64.b64encode(response.content).decode()
        return (
            f'<div style="text-align: center;">'
            f'<img src="data:image/png;base64,{img_str}" '
            f'style="max-width: 100%; max-height: 100vh;"/>'
            f"</div>"
        )
    except Exception as e:
        logger.error(f"Error processing image from location {line.location}: {str(e)}")
        return ""


def create_html_element(line: schemas.LineMarkdown, style: schemas.Style) -> str:
    css = get_css_properties(style)
    html_tag = "h1" if line.type in [StyleType.H1, StyleType.H2] else "p"
    style_attr = f' style="{"; ".join(css)}"' if css else ""
    text = line.text or ""
    return f"<{html_tag}{style_attr}>{text}</{html_tag}>"


def get_css_properties(style: schemas.Style) -> List[str]:
    css = []
    if style.alignment:
        css.append(f"text-align: {style.alignment.value}")
    if style.font_size:
        css.append(f"font-size: {style.font_size}pt")
    if style.font_name:
        css.append(f"font-family: {style.font_name}")
    if style.bold:
        css.append("font-weight: bold")
    if style.underline:
        css.append("text-decoration: underline")
    if style.uppercase:
        css.append("text-transform: uppercase")
    if style.padding_left:
        css.append(f"padding-left: {style.padding_left}px")
    if style.line_height:
        css.append(f"line-height: {style.line_height}")
    if style.lines_after:
        css.append(f"margin-bottom: {style.lines_after}em")
    return css


def wrap_html_template(html_content: str) -> str:
    """Wraps content in HTML template with basic styling.

    Args:
        content: HTML content to wrap

    Returns:
        Complete HTML document as string
    """
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Petição Inicial</title>
<style>
    body {{
        max-width: 1200px;
        margin: 0 auto;
    }}
</style>
</head>
<body>
{html_content}
</body>
</html>"""


def map_referenced_document_ids_to_numbers(documents, content: str) -> Dict[str, str]:
    """Maps document IDs that are referenced in the content to numbered keys (01, 02, etc).
    Documents are numbered based on order of first appearance in content.

    Args:
        content: Text content containing document ID references

    Returns:
        Dictionary mapping numbered keys to referenced document IDs (e.g. {'01': 'DDD_abc123'})
    """
    referenced_docs = []

    # Get documents and their first positions
    for document in documents:
        if document.document_id in content:
            pos = content.index(document.document_id)
            referenced_docs.append((pos, document.document_id))

    # Sort by position of first appearance
    referenced_docs.sort(key=lambda x: x[0])

    # Create mapping with ordered numbers
    referenced_doc_mapping = {}
    for i, (_, doc_id) in enumerate(referenced_docs, 1):
        numbered_key = f"{i:02d}"
        referenced_doc_mapping[numbered_key] = doc_id

    return referenced_doc_mapping
