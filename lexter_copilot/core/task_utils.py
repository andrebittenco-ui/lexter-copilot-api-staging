"""Task utility functions for enhancing task creation process."""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from lexter_copilot.core.app_logger import logger


def round_due_date_minutes(due_date: Optional[datetime]) -> Optional[datetime]:
    """Round due date minutes to 0, 15, 30, or 45. Prefer 0.

    Args:
        due_date: The original due date

    Returns:
        Due date with rounded minutes, or None if input is None
    """
    if due_date is None:
        return None

    minute = due_date.minute

    # Define the rounding thresholds - prefer 0
    if minute <= 7:
        rounded_minute = 0
    elif minute <= 22:
        rounded_minute = 15
    elif minute <= 37:
        rounded_minute = 30
    elif minute <= 52:
        rounded_minute = 45
    else:
        # Round up to next hour at 0 minutes
        return due_date.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)

    return due_date.replace(minute=rounded_minute, second=0, microsecond=0)


def determine_task_tags(title: str, description: Optional[str] = None, custom_tags: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """Determine tags for a task. Only hardcode GERID if 'gerid' is present."""
    tags = [{"name": "AI Created", "color": "#6366f1"}]

    combined_text = f"{title.lower()} {(description or '').lower()}"

    if "gerid" in combined_text:
        tags.append({"name": "GERID", "color": "#dc2626"})

    if custom_tags:
        for tag_name in custom_tags:
            if not any(tag["name"] == tag_name for tag in tags):
                tags.append({"name": tag_name, "color": "#6b7280"})

    logger.debug(f"Determined tags for task '{title}': {[tag['name'] for tag in tags]}")
    return tags


def enhance_task_creation_data(
    title: str, description: Optional[str] = None, due_date: Optional[datetime] = None, tags: Optional[List[str]] = None, **kwargs
) -> Dict[str, Any]:
    """Enhance task creation data with AI improvements.

    Args:
        title: Task title
        description: Task description
        due_date: Task due date
        tags: Custom tags
        **kwargs: Additional task data

    Returns:
        Enhanced task data dictionary
    """
    enhanced_data = kwargs.copy()
    enhanced_data.update(
        {
            "title": title,
            "description": description,
        }
    )

    # Round due date minutes
    if due_date:
        enhanced_data["due_date"] = round_due_date_minutes(due_date)
        logger.debug(f"Rounded due date from {due_date} to {enhanced_data['due_date']}")
    else:
        enhanced_data["due_date"] = None

    # Determine and add tags
    enhanced_tags = determine_task_tags(title, description, tags)
    enhanced_data["tags"] = enhanced_tags

    return enhanced_data
