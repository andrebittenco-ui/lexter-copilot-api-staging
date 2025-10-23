import json
import uuid
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List

import boto3
import gspread
import pandas as pd
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import slack_client


def handler(event: Dict, context: Dict) -> Dict:
    """Lambda handler for oncall rotation management."""
    logger.info("Starting oncall rotation job")

    try:
        # Download Google credentials from S3
        google_credentials = json.loads(cfg.secrets.GCP_ONCALL_ROTATION_CREDENTIALS_SECRET_KEY.get_secret_value())

        # Get oncall allocations for today
        allocations_df = get_oncall_allocations(google_credentials)

        if allocations_df.empty:
            logger.info("No oncall allocations found for today")
            return {"statusCode": 200, "body": json.dumps({"message": "No oncall allocations found for today"})}

        # Update Slack groups and alert channels
        stats = update_slack_oncall(allocations_df)

        logger.info(f"Oncall rotation job completed with stats: {stats}")

        return {"statusCode": 200, "body": json.dumps({"message": "Oncall rotation job completed successfully", "stats": stats})}

    except Exception as e:
        logger.error(f"Error in oncall rotation job: {str(e)}")
        return {"statusCode": 500, "body": json.dumps({"message": "Job failed", "error": str(e)})}


def download_google_credentials() -> dict:
    """Download Google credentials from S3."""
    bucket_name = "sagemaker-jobs-credentials"
    s3_key = "sagemaker_lexter_google_id.json"

    s3 = boto3.client("s3")

    # Download to temporary file
    temp_path = Path(f"/tmp/google_credentials_{uuid.uuid4().hex}.json")
    s3.download_file(bucket_name, s3_key, str(temp_path))

    # Load credentials
    with open(temp_path, "r") as f:
        credentials = json.load(f)

    # Cleanup
    temp_path.unlink()

    print(json.dumps(credentials, indent=4))
    return credentials


def get_oncall_allocations(google_credentials: dict) -> pd.DataFrame:
    """Get oncall allocations for today from Google Sheets."""
    try:
        # Initialize Google Sheets client
        sa = gspread.service_account_from_dict(google_credentials)
        sheet = sa.open("OnCallSchedule")

        today_str = datetime.now().strftime("%Y-%m-%d")
        logger.info(f"Looking for oncall allocations for date: {today_str}")

        # Read schedule sheet
        schedule_sheet = sheet.worksheet("SCHEDULE")
        schedule_df = pd.DataFrame(schedule_sheet.get_all_records()).set_index("date")

        # Read groups sheet
        groups_sheet = sheet.worksheet("GROUPS")
        groups_df = pd.DataFrame(groups_sheet.get_all_records())

        # Read users sheet
        users_sheet = sheet.worksheet("USERS")
        users_df = pd.DataFrame(users_sheet.get_all_records()).set_index("user_name")

        # Check if today's date exists in schedule
        if today_str not in schedule_df.index:
            logger.warning(f"No schedule found for {today_str}")
            return pd.DataFrame()

        # Create mappings
        channel_groups_dict = {row["channel"]: row["group_id"] for _, row in groups_df.iterrows() if row["channel"]}
        team_groups_dict = {row["team"]: row["group_id"] for _, row in groups_df.iterrows() if row["team"]}

        # Parse today's allocation
        allocation_row = schedule_df.loc[today_str]

        allocations = defaultdict(dict)
        for col, val in allocation_row.items():
            if not val:  # Skip empty values
                continue

            col_split = col.split("_")
            if len(col_split) >= 2 and col_split[0] in ["user", "channel"]:
                index = col_split[-1]
                allocations[index][col_split[0]] = val

        # Convert to DataFrame
        allocations_df = pd.DataFrame(allocations.values())

        # Skip if no allocations
        if allocations_df.empty:
            return allocations_df

        # Merge with user data
        allocations_df = allocations_df.merge(users_df, left_on="user", right_index=True, how="left")

        # Add group mappings
        allocations_df["channel_group_id"] = allocations_df["channel"].apply(lambda x: channel_groups_dict.get(x))
        allocations_df["team_group_id"] = allocations_df["team"].apply(lambda x: team_groups_dict.get(x))

        logger.info(f"Found {len(allocations_df)} oncall allocations for today")
        return allocations_df

    except Exception as e:
        logger.error(f"Error getting oncall allocations: {str(e)}")
        raise


def update_slack_oncall(allocations_df: pd.DataFrame) -> Dict:
    """Update Slack groups and alert channels with oncall assignments."""
    stats = {"group_updates": 0, "channel_alerts": 0, "failed_group_updates": 0, "failed_channel_alerts": 0}

    try:
        # Update channel groups
        for group_id, group_allocations_df in allocations_df.groupby("channel_group_id"):
            if pd.isna(group_id):
                continue

            user_ids = group_allocations_df["user_id"].dropna().unique().tolist()
            if user_ids:
                success = try_update_group(slack_client, group_id, user_ids)
                if success:
                    stats["group_updates"] += 1
                else:
                    stats["failed_group_updates"] += 1

        # Update team groups
        for group_id, group_allocations_df in allocations_df.groupby("team_group_id"):
            if pd.isna(group_id):
                continue

            user_ids = group_allocations_df["user_id"].dropna().unique().tolist()
            if user_ids:
                success = try_update_group(slack_client, group_id, user_ids)
                if success:
                    stats["group_updates"] += 1
                else:
                    stats["failed_group_updates"] += 1

        # Alert channels
        for channel, channel_allocations_df in allocations_df.groupby("channel"):
            if pd.isna(channel) or not channel:
                continue

            user_ids = channel_allocations_df["user_id"].dropna().unique().tolist()
            if user_ids:
                success = try_alert_channel(channel, user_ids)
                if success:
                    stats["channel_alerts"] += 1
                else:
                    stats["failed_channel_alerts"] += 1

        return stats

    except Exception as e:
        logger.error(f"Error updating Slack oncall: {str(e)}")
        raise


def try_update_group(slack_client: WebClient, group_id: str, user_ids: List[str]) -> bool:
    """Update Slack user group with error handling."""
    try:
        user_ids_str = ", ".join(user_ids)
        response = slack_client.api_call(
            api_method="usergroups.users.update",
            params={"usergroup": group_id, "users": user_ids_str},
        )
        if response.status_code != 200:
            logger.error(f"Failed to update usergroup '{group_id}': {response.status_code}")
            return False

        logger.info(f"Updated usergroup '{group_id}' with users '{user_ids_str}'")
        return True

    except SlackApiError as e:
        logger.error(f"Failed to update usergroup '{group_id}': {e.response['error']}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error updating usergroup '{group_id}': {str(e)}")
        return False


def try_alert_channel(channel: str, user_ids: List[str]) -> bool:
    """Alert channel about oncall assignments with error handling."""
    try:
        users_msg_str = ", ".join([f"<@{u}>" for u in user_ids])
        msg_str = f":mega: Entrando no oncall: {users_msg_str}"

        response = slack_client.chat_postMessage(
            channel=channel,
            text="-",
            blocks=[{"type": "section", "text": {"type": "mrkdwn", "text": msg_str}}],
        )
        if response.status_code != 200:
            logger.error(f"Failed to alert channel '{channel}': {response.status_code}")
            return False

        logger.info(f"Alerted channel '{channel}' with users {user_ids}")
        return True

    except SlackApiError as e:
        logger.error(f"Failed to alert channel '{channel}': {e.response['error']}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error alerting channel '{channel}': {str(e)}")
        return False


if __name__ == "__main__":
    event = {}
    context = {}
    handler(event, context)
