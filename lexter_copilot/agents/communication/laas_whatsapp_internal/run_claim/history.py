"""
Functions for managing chat history within run_claim module.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List

from pydantic import BaseModel, Field

from lexter_copilot.agents.communication.laas_whatsapp_internal.message_sender import send_laas_message_with_audio_support
from lexter_copilot.agents.communication.laas_whatsapp_internal.reset_claim import reset_claim
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import Message as LaasMessage
from lexter_copilot.external_services.laas_core.schemas.conversations import MessageType
from lexter_copilot.schemas.base import DynamoItem
from lexter_copilot.services.claim_configs.crud import update_claim_config
from lexter_copilot.services.claim_configs.schemas import ClaimConfig

assistant_table = get_assistant_table()


class ChatHistory(BaseModel):
    """Chat history model containing claim information and messages"""

    claim_id: str
    claim: Claim
    laas_messages: List[LaasMessage]
    claim_config: ClaimConfig
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        populate_by_name = True
        extra = "ignore"


def load_chat_history_from_file(file_path: str) -> ChatHistory:
    """Load chat history from a JSON file.

    Args:
        file_path: Path to the JSON file containing chat history

    Returns:
        ChatHistory object
    """
    try:
        if not os.path.exists(file_path):
            logger.warning(f"Chat history file not found: {file_path}")
            raise FileNotFoundError(f"Chat history file not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return ChatHistory.model_validate(data)

    except Exception as e:
        logger.error(f"Error loading chat history from file {file_path}: {e}")
        raise e


def save_chat_history_to_file(chat_history: ChatHistory, claim_id: str) -> str:
    """Save chat history to a JSON file.

    Args:
        chat_history: ChatHistory object to save
        claim_id: Claim ID for the filename

    Returns:
        Path to the created file
    """
    try:
        # Create directory if it doesn't exist
        output_dir = Path("chat_histories")
        output_dir.mkdir(exist_ok=True)

        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"chat_history_{claim_id}_{timestamp}.json"
        file_path = output_dir / filename

        # Save to file
        chat_history_json = chat_history.model_dump_json(exclude_none=True, indent=2)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(chat_history_json)

        logger.info(f"Chat history saved to: {file_path}")
        return str(file_path)

    except Exception as e:
        logger.error(f"Error saving chat history to file: {e}")
        raise


def post_chat_history_to_laas(chat_history: ChatHistory, to_claim_id: str) -> None:
    """Post chat history to LAAS Core API.

    Args:
        chat_history: ChatHistory object containing messages to post
        to_claim_id: Claim ID to post messages to
    """
    try:
        to_claim = laas_client.get_claim(to_claim_id)

        # Update claim
        laas_client.update_claim_stage(claim_id=to_claim.id, stage=chat_history.claim.stage)
        laas_client.update_claim_requester(
            claim_id=to_claim.id,
            name=chat_history.claim.requester.name,
            marital_status=chat_history.claim.requester.marital_status,
            occupation=chat_history.claim.requester.occupation,
            cpf=chat_history.claim.requester.cpf,
            rg=chat_history.claim.requester.rg,
            email=chat_history.claim.requester.email,
            street_name=chat_history.claim.requester.street_name,
            house_number=chat_history.claim.requester.house_number,
            neighborhood=chat_history.claim.requester.neighborhood,
            zip_code=chat_history.claim.requester.zip_code,
            city=chat_history.claim.requester.city,
            state=chat_history.claim.requester.state,
        )

        # Post messages to LAAS
        for message in chat_history.laas_messages:
            if message.type not in [MessageType.TEXT]:
                continue
            # Post message based on sender type
            if message.sender.value == "APPLICANT":
                # Simulate requester message
                laas_client.simulate_requester_message(
                    claim_id=to_claim.id,
                    body=message.body or "",
                    type=message.type,
                    is_forwarded=message.is_forwarded,
                    reply_to_message_id=message.reply_to_message_id,
                )
                logger.info(f"Posted user message to LAAS: {(message.body or '')[:50]}...")
            elif message.sender.value in ["USER", "AI"]:
                send_laas_message_with_audio_support(
                    claim_id=to_claim.id,
                    message_str=message.body or "",
                    agent_name=message.agent_name or "Template Test Agent",
                    message_type=message.type,
                )
                logger.info(f"Posted assistant message to LAAS: {(message.body or '')[:50]}...")

        # Update claim config
        update_claim_config(
            table=assistant_table,
            partner_id=to_claim.partner_id,
            claim_id=to_claim.id,
            update_data=chat_history.claim_config.model_dump(
                exclude_none=True,
                exclude={"partner_id", "claim_id", *DynamoItem.model_fields.keys()},
            ),
        )

        logger.info(f"Successfully posted {len(chat_history.laas_messages)} messages to LAAS")

    except Exception as e:
        logger.error(f"Error posting chat history to LAAS: {e}")
        raise


def create_chat_history_from_claim(claim_id: str) -> ChatHistory:
    """Create a ChatHistory object from a claim ID by fetching data from LAAS.

    Args:
        claim_id: Claim ID to fetch data for

    Returns:
        ChatHistory object with current claim data
    """
    try:
        # Import here to avoid circular imports
        from lexter_copilot.services.claim_configs.crud import get_or_create_claim_config

        # Fetch claim data
        claim = laas_client.get_claim(claim_id)

        # Fetch all messages
        laas_messages = laas_client.get_all_messages(claim_id)

        # Get or create claim config
        claim_config = get_or_create_claim_config(
            table=assistant_table,
            partner_id=claim.partner_id,
            claim_id=claim_id,
        )

        # Create ChatHistory object
        chat_history = ChatHistory(
            claim_id=claim_id,
            claim=claim,
            laas_messages=laas_messages,
            claim_config=claim_config,
        )

        logger.info(f"Created chat history for claim {claim_id} with {len(laas_messages)} messages")
        return chat_history

    except Exception as e:
        logger.error(f"Error creating chat history from claim {claim_id}: {e}")
        raise


if __name__ == "__main__":
    # Example 1: Create chat history from a claim
    from_claim_id = "685af61b9964f18b94a7248f"  # Example claim ID
    to_claim_id = "684307550dfad8c3d22f4414"  # Example claim ID

    # Create chat history from claim
    chat_history = create_chat_history_from_claim(from_claim_id)
    print(f"Created chat history with {len(chat_history.laas_messages)} messages")

    # Save chat history to file
    file_path = save_chat_history_to_file(chat_history, from_claim_id)
    print(f"Saved chat history to: {file_path}")

    # Load chat history from file
    loaded_history = load_chat_history_from_file(file_path)
    if loaded_history:
        print(f"Loaded chat history with {len(loaded_history.laas_messages)} messages")

    # Example: Post chat history to LAAS
    laas_client.reset_claim(to_claim_id)
    reset_claim(chat_history.claim.partner_id, to_claim_id)
    post_chat_history_to_laas(chat_history, to_claim_id)
