from pathlib import Path
from typing import List, Optional

import yaml
from slack_sdk.errors import SlackApiError

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.slack.app_client import get_slack_client
from lexter_copilot.external_services.slack.schemas import SlackChannel, SlackUser


def list_slack_users(limit: int = 100) -> List[SlackUser]:
    """List all users in the Slack workspace.

    Args:
        limit: Maximum number of users to return (default: 100)

    Returns:
        List[SlackUser]: List of user objects
    """
    try:
        client = get_slack_client()
        users = []
        cursor = None

        while True:
            response = client.users_list(limit=min(limit - len(users), 200), cursor=cursor)  # API max per request

            if not response["ok"]:
                logger.error(f"Failed to list users: {response.get('error', 'Unknown error')}")
                break

            members = response.get("members", [])
            users.extend(members)

            # Check pagination
            cursor = response.get("response_metadata", {}).get("next_cursor")
            if not cursor or len(users) >= limit:
                break

        # Filter and format users
        active_users = []
        for user in users[:limit]:
            if not user.get("deleted", False) and not user.get("is_bot", False):
                user_obj = SlackUser(
                    id=user["id"],
                    name=user["name"],
                    real_name=user.get("real_name", ""),
                    display_name=user.get("profile", {}).get("display_name", ""),
                    email=user.get("profile", {}).get("email", ""),
                    is_admin=user.get("is_admin", False),
                    is_owner=user.get("is_owner", False),
                    status=user.get("profile", {}).get("status_text", ""),
                    timezone=user.get("tz", ""),
                )
                active_users.append(user_obj)

        logger.info(f"Retrieved {len(active_users)} active users from Slack")
        return active_users

    except SlackApiError as e:
        logger.error(f"Slack API error when listing users: {e.response['error']}")
        return []
    except Exception as e:
        logger.error(f"Error listing Slack users: {str(e)}")
        return []


def get_slack_users_file() -> Path:
    """Get path to SLACK_USERS.yml file in slack directory"""
    slack_dir = Path(__file__).parent
    return slack_dir / "SLACK_USERS.yml"


def update_slack_users_file() -> None:
    """Update SLACK_USERS.yml file with current list of users"""
    try:
        users = list_slack_users(limit=1000)
        sorted_users = sorted(users, key=lambda x: x.name)
        users_data = [
            {
                "id": user.id,
                "name": user.name,
                "real_name": user.real_name,
                "display_name": user.display_name,
            }
            for user in sorted_users
        ]

        users_file = get_slack_users_file()
        with open(users_file, "w") as f:
            yaml.dump({"users": users_data}, f)

        logger.info(f"Updated Slack users file with {len(users)} users")

    except Exception as e:
        logger.error(f"Error updating Slack users file: {str(e)}")
        raise


def list_slack_channels(types: str = "public_channel,private_channel", limit: int = 100) -> List[SlackChannel]:
    """List channels in the Slack workspace.

    Args:
        types: Comma-separated list of channel types to include
               (public_channel, private_channel, mpim, im)
        limit: Maximum number of channels to return (default: 100)

    Returns:
        List[SlackChannel]: List of channel objects
    """
    try:
        client = get_slack_client()
        channels = []
        cursor = None

        while True:
            response = client.conversations_list(types=types, limit=min(limit - len(channels), 200), cursor=cursor)  # API max per request

            if not response["ok"]:
                logger.error(f"Failed to list channels: {response.get('error', 'Unknown error')}")
                break

            channel_data = response.get("channels", [])
            channels.extend(channel_data)

            # Check pagination
            cursor = response.get("response_metadata", {}).get("next_cursor")
            if not cursor or len(channels) >= limit:
                break

        # Filter and format channels
        channel_list = []
        for channel in channels[:limit]:
            if not channel.get("is_archived", False):
                channel_obj = SlackChannel(
                    id=channel["id"],
                    name=channel["name"],
                    is_private=channel.get("is_private", False),
                    is_general=channel.get("is_general", False),
                    purpose=channel.get("purpose", {}).get("value", ""),
                    topic=channel.get("topic", {}).get("value", ""),
                    num_members=channel.get("num_members", 0),
                    created=channel.get("created", 0),
                    creator=channel.get("creator", ""),
                )
                channel_list.append(channel_obj)

        logger.info(f"Retrieved {len(channel_list)} active channels from Slack")
        return channel_list

    except SlackApiError as e:
        logger.error(f"Slack API error when listing channels: {e.response['error']}")
        return []
    except Exception as e:
        logger.error(f"Error listing Slack channels: {str(e)}")
        return []


def get_slack_user_by_email(email: str) -> Optional[SlackUser]:
    """Get user information by email address.

    Args:
        email: User's email address

    Returns:
        Optional[SlackUser]: User information if found, None otherwise
    """
    try:
        client = get_slack_client()
        response = client.users_lookupByEmail(email=email)

        if response["ok"]:
            user = response.get("user")
            if user:
                return SlackUser(
                    id=user["id"],
                    name=user["name"],
                    real_name=user.get("real_name", ""),
                    display_name=user.get("profile", {}).get("display_name", ""),
                    email=user.get("profile", {}).get("email", ""),
                    is_admin=user.get("is_admin", False),
                    is_owner=user.get("is_owner", False),
                    status=user.get("profile", {}).get("status_text", ""),
                    timezone=user.get("tz", ""),
                )
        else:
            logger.warning(f"User not found for email: {email}")
            return None

    except SlackApiError as e:
        if e.response["error"] == "users_not_found":
            logger.info(f"No user found with email: {email}")
            return None
        logger.error(f"Slack API error when looking up user by email: {e.response['error']}")
        return None
    except Exception as e:
        logger.error(f"Error looking up user by email: {str(e)}")
        return None


def get_slack_channel_by_name(channel_name: str) -> Optional[SlackChannel]:
    """Get channel information by channel name.

    Args:
        channel_name: Channel name (with or without # prefix)

    Returns:
        Optional[SlackChannel]: Channel information if found, None otherwise
    """
    try:
        client = get_slack_client()

        # Remove # prefix if present
        clean_name = channel_name.lstrip("#")

        # Try to get channel info directly
        try:
            response = client.conversations_info(channel=clean_name)
            if response["ok"]:
                channel = response.get("channel")
                if channel:
                    return SlackChannel(
                        id=channel["id"],
                        name=channel["name"],
                        is_private=channel.get("is_private", False),
                        is_general=channel.get("is_general", False),
                        purpose=channel.get("purpose", {}).get("value", ""),
                        topic=channel.get("topic", {}).get("value", ""),
                        num_members=channel.get("num_members", 0),
                        created=channel.get("created", 0),
                        creator=channel.get("creator", ""),
                    )
        except SlackApiError:
            # If direct lookup fails, search through all channels
            pass

        # Fallback: search through all channels
        channels = list_slack_channels(limit=1000)
        for channel in channels:
            if channel.name == clean_name:
                return channel

        logger.warning(f"Channel not found: {channel_name}")
        return None

    except Exception as e:
        logger.error(f"Error looking up channel by name: {str(e)}")
        return None


if __name__ == "__main__":
    users = list_slack_users()
    print(users)
    update_slack_users_file()
