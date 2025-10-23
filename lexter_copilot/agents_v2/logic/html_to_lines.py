import re
from typing import Dict, List, Optional

from bs4 import BeautifulSoup

from lexter_copilot import schemas
from lexter_copilot.enums import StyleType


def html_to_lines(html_str: str) -> List[schemas.LineMarkdown]:
    """Converts HTML string to a list of LineMarkdown objects."""

    if check_no_html_str(html_str):
        html_str = _add_html_tags(html_str)

    soup = BeautifulSoup(html_str, "html.parser")
    lines = []

    # Find all top-level elements that aren't nested inside other target elements
    elements = soup.find_all(["p", "div", "h1", "h2", "h3", "h4", "article", "br"], recursive=False)

    # element = elements[16]
    for i, element in enumerate(elements):
        if element.name == "br":
            continue

        if _is_page_break(element):
            lines.append(schemas.LineMarkdown(text="", type=StyleType.PAGE_BREAK))
            continue

        style_dict = _parse_style_string(element.get("style", ""))

        if element.name in ["article", "div"]:
            # Process paragraphs within container
            parent_style = style_dict
            lines.extend(_process_container_element(element, parent_style))
            continue

        line = _process_single_element(element, style_dict)
        if line:
            lines.append(line)

    return lines


def check_no_html_str(text: str) -> bool:
    """Check if string contains no HTML tags."""
    return not bool(re.search(r"<[^>]+>", text))


def _add_html_tags(text: str) -> str:
    """Wrap text in appropriate HTML tags based on markdown-style headers."""
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue

        if line.startswith("# "):
            # H1 header
            content = line[2:].strip()
            lines.append(f"<h1>{content}</h1>")
        elif line.startswith("## "):
            # H2 header
            content = line[3:].strip()
            lines.append(f"<h2>{content}</h2>")
        else:
            # Regular paragraph
            lines.append(f"<p>{line}</p>")

    return "\n".join(lines)


def _is_page_break(element) -> bool:
    """Check if element is a page break"""
    return element.get("class") and "page-break" in element.get("class")


def _process_container_element(element, parent_style: Dict) -> List[schemas.LineMarkdown]:
    """Process article/div elements that may contain paragraphs recursively"""
    lines = []

    # Handle direct text content in container
    if element.string:
        line = _process_single_element(element, parent_style)
        if line:
            lines.append(line)
        return lines

    # Handle nested elements recursively
    elements = element.find_all(["p", "h1", "h2", "h3", "h4", "div", "article"], recursive=False)
    # children = elements[2]
    for child in elements:
        child_style = _parse_style_string(child.get("style", ""))
        combined_style = {**parent_style, **child_style}

        # Recursively process nested containers
        if child.name in ["div", "article"]:
            nested_lines = _process_container_element(child, combined_style)
            lines.extend(nested_lines)
        else:
            line = _process_single_element(child, combined_style)
            if line:
                lines.append(line)

    # If no nested elements found but has content, process container as single element
    if not lines and element.text:
        line = _process_single_element(element, parent_style)
        if line:
            lines.append(line)

    return lines


def _remove_outer_html_tags(text: str) -> str:
    """Remove only the outermost opening and closing HTML tags from text"""
    text = re.sub(r"^<[^>]*>", "", text)  # Remove opening tag
    text = re.sub(r"<[^>]*>$", "", text)  # Remove closing tag
    return text


def _process_single_element(element, style_dict: Dict) -> Optional[schemas.LineMarkdown]:
    """Process a single HTML element into a LineMarkdown"""
    line_type = _determine_line_type(element.name, style_dict)
    text = _remove_outer_html_tags(str(element))

    if "italic" in style_dict:
        text = f"<em>{text}</em>"
    # if "strikethrough" in style_dict:
    #     text = f"<del>{text}</del>"
    # if "underline" in style_dict:
    #     text = f"<ins>{text}</ins>"

    if text:
        return schemas.LineMarkdown(text=text, type=line_type)
    return None


def _parse_style_string(style_str: str) -> Dict[str, str]:
    """Parse CSS style string into dictionary of properties"""
    if not style_str:
        return {}

    style_dict = {}
    pairs = [pair.strip() for pair in style_str.split(";") if pair.strip()]
    for pair in pairs:
        try:
            prop, val = pair.split(":")
            style_dict[prop.strip()] = val.strip()
        except ValueError:
            continue
    return style_dict


def _determine_line_type(tag: str, style_dict: Dict[str, str]) -> StyleType:
    """Map HTML tags and styles to StyleType enum"""
    if tag == "h1":
        return StyleType.H1
    elif tag == "h2":
        return StyleType.H2
    elif tag == "h3":
        return StyleType.H3
    elif tag == "h4":
        return StyleType.H4
    elif tag == "div" and "page-break" in style_dict.get("class", ""):
        return StyleType.PAGE_BREAK
    elif "padding" in style_dict:
        return StyleType.CITACAO
    return StyleType.P


if __name__ == "__main__":
    from lexter_copilot.core.settings import PROJ_DIR

    with open(PROJ_DIR / "assets/example.html", "r", encoding="utf-8") as f:
        html_str = f.read()

    lines = html_to_lines(html_str)
    # print(lines[1].model_dump(exclude_none=True))

    for line in lines:
        print(f"{line.type}: {line.text}")
