import os
import re
import tempfile
import time
import uuid
from pathlib import Path
from typing import List, Tuple, Union

import requests
import yaml

from lexter_copilot import enums, schemas
from lexter_copilot.core.app_logger import logger


# TODO: Move to simple_utils.py
def get_bucket_and_key(s3_location: str) -> Tuple[str, str]:
    match = re.match(r"s3://([^/]+)/(.+)", s3_location)
    if match:
        return match.group(1), match.group(2)
    else:
        raise ValueError("Invalid S3 location")


def get_action_from_input_messages(messages: List[schemas.Message]) -> enums.Action:
    last_msg = messages[-1]
    action = last_msg.actions[0].id if last_msg.actions else enums.Action.SENT_MSG
    return action


def check_is_post_chat_message_body(body: dict) -> bool:
    """Check if the body is a PostChatMessageBody"""
    try:
        schemas.PostChatMessageBody.model_validate(body)
        return True
    except Exception as e:
        logger.warning(f"Not able to parse PostChatMessageBody: {e}")
        return False


# TODO: Move to simple_utils.py
def save_yaml(data: dict, filepath: Union[str, Path]):
    """Save data as YAML file"""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w") as file:
        yaml.dump(
            data,
            file,
            default_flow_style=False,
            sort_keys=False,
            indent=4,
            allow_unicode=True,
        )


# TODO: Move to simple_utils.py
def download_file(url: str) -> Path:
    """Download file from URL and save to temp directory"""
    response = requests.get(url, stream=True)
    response.raise_for_status()

    # Create temp file with original extension
    original_filename = os.path.basename(url.split("?")[0])  # Remove query params
    _, ext = os.path.splitext(original_filename)

    # Use /tmp for Lambda compatibility
    tmp_file = Path("/tmp") / f"{next(tempfile._get_candidate_names())}{ext}"

    with open(tmp_file, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)

    return tmp_file


# TODO: Move to simple_utils.py
def clean_tags_text(text: str) -> str:
    """
    Clean text by removing XML/HTML-like tags and extracting content.

    If body tags exist (<body id=X>), extracts and joins content from all body tags.
    Otherwise, extracts content from any tags with pattern <tag id=X>.

    Normalizes whitespace by replacing newlines with spaces and removing duplicate spaces.

    Returns:
        str: The cleaned text with tags removed and content extracted
    """
    # First check if there are body tags
    body_pattern = "<body id=\\d+>(.*?)</body>"
    body_matches = re.findall(body_pattern, text, re.DOTALL)

    if body_matches:
        # If body tags exist, extract content from them
        text = " ".join(body_matches).strip()
    else:
        # If no body tags, remove all tags with pattern <tag_name id=num>...</tag_name>
        tag_pattern = "<[^>]+ id=\\d+>(.*?)</[^>]+>"
        matches = re.findall(tag_pattern, text, re.DOTALL)
        if matches:
            text = "\n".join(matches).strip()

    # Clean up whitespace
    text = text.replace("\n", " ").replace("  ", " ").replace("  ", " ").strip()
    return text


# TODO: Move to simple_utils.py
def test_clean_tags_text():
    # Test case 1: No tags
    text = "any content here"
    assert clean_tags_text(text) == "any content here"

    # Test case 2: With body and page tags
    text = "<page id=1>\n\n<body id=1> any content here </body></page>\n<page id=2>\n\n<body id=2> more content here </body></page>"
    assert clean_tags_text(text) == "any content here more content here"

    # Test case 3: Without body tag but with other tags
    text = "<page id=1>\n\nany content here </page>"
    assert clean_tags_text(text) == "any content here"

    # Test case 4: Multiple sibling tags under page
    text = """<page id=1>
    <header id=1>header content</header>
    <body id=1>body content
    <table id=1>table content</table>
    </body>
    <footer id=1>footer content</footer>
    </page>"""
    assert clean_tags_text(text) == "body content <table id=1>table content</table>"


# TODO: Move to simple_utils.py
def generate_time_ordered_id() -> str:
    """
    Generates a time-ordered ID with same length as UUID.
    Format: {timestamp}{uuid_segment} totaling 32 chars
    This ensures chronological sorting while maintaining uniqueness.
    """
    timestamp = int(time.time() * 1000)  # Millisecond precision
    timestamp_hex = f"{timestamp:x}"
    # Calculate remaining chars needed (32 - timestamp length)
    remaining_length = 32 - len(timestamp_hex)
    # Take just enough chars from UUID to total 32
    random_uuid = uuid.uuid4().hex[:remaining_length]
    return f"{timestamp_hex}{random_uuid}"


if __name__ == "__main__":
    url = "https://www.gstatic.com/webp/gallery/1.jpg"
    file_path = download_file(url)
