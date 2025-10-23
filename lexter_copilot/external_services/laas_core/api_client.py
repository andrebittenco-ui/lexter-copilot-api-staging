import json
from datetime import datetime
from typing import List, Optional, Tuple

import requests

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.task_utils import enhance_task_creation_data
from lexter_copilot.external_services.base import BaseApi
from lexter_copilot.external_services.laas_core.schemas import claim_documents as cd_schemas
from lexter_copilot.external_services.laas_core.schemas import claim_notes as notes_schemas
from lexter_copilot.external_services.laas_core.schemas import claims as claim_schemas
from lexter_copilot.external_services.laas_core.schemas import conversations as conv_schemas
from lexter_copilot.external_services.laas_core.schemas import partners as partner_schemas
from lexter_copilot.external_services.laas_core.schemas import required_documents as rd_schemas
from lexter_copilot.external_services.laas_core.schemas import tasks as task_schemas
from lexter_copilot.external_services.laas_core.schemas import templates as templates_schemas
from lexter_copilot.external_services.laas_core.schemas import users as user_schemas


class LaasCoreApi(BaseApi):
    def __init__(
        self,
        api_url: str,
        auth_token: str,
        **kwargs,
    ):
        super().__init__(api_url, auth_token, **kwargs)

    def _create_claim_with_last_message(self, response_dict: dict) -> claim_schemas.Claim:
        """Helper to create Claim object with lastMessage populated.

        Args:
            response_dict: API response dictionary

        Returns:
            Claim object with last_message populated
        """
        if "lastMessage" in response_dict:
            del response_dict["lastMessage"]

        # Handle missing assignee field by setting to None
        if "assignee" not in response_dict:
            response_dict["assignee"] = None

        claim = claim_schemas.Claim(**response_dict)

        # Get the last message for this claim
        # TODO: Ajuste temporário enquanto não recebemos o claim.last_message
        try:
            messages_response = self.get_messages(claim_id=claim.id, limit="1")
            if messages_response.messages:
                claim.last_message = messages_response.messages[0]
        except Exception as e:
            logger.error(f"Error getting last message for claim {claim.id}: {e}")

        return claim

    #
    # Conversations Endpoints
    #

    def get_all_messages(
        self,
        claim_id: str,
        limit: str = "20",
        message_id: Optional[str] = None,
        direction: conv_schemas.PaginationDirection = conv_schemas.PaginationDirection.BACKWARD,
    ) -> list:
        """Get all messages for a specific claim by handling pagination automatically.

        Args:
            claim_id: ID of the claim to filter messages
            limit: Maximum number of messages per page
            message_id: Initial reference message ID for pagination
            direction: Initial pagination direction

        Returns:
            List of all messages in chronological order
        """
        all_messages = []
        next_message_id = message_id

        while True:
            messages_response = self.get_messages(
                claim_id=claim_id,
                message_id=next_message_id,
                direction=direction,
                limit=limit,
            )

            if not messages_response.messages:
                break

            if direction == conv_schemas.PaginationDirection.BACKWARD:
                all_messages = messages_response.messages + all_messages
            else:
                all_messages.extend(messages_response.messages)

            if not messages_response.next_message_id:
                break

            next_message_id = messages_response.next_message_id

        return all_messages

    def get_messages(
        self,
        claim_id: str,
        message_id: Optional[str] = None,
        direction: conv_schemas.PaginationDirection = conv_schemas.PaginationDirection.BACKWARD,
        limit: str = "20",
    ) -> conv_schemas.GetMessagesResponse:
        """Get messages from a specific claim with pagination.

        Args:
            claim_id: ID of the claim to filter messages
            message_id: Reference message ID for pagination
            direction: Pagination direction ('forward' or 'backward')
            limit: Maximum number of messages per page

        Returns:
            GetMessagesResponse object containing messages and next message ID
        """
        params = conv_schemas.GetMessagesParams.model_validate(
            {
                "claimId": claim_id,
                "messageId": message_id,
                "direction": direction,
                "limit": limit,
            }
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("get", "conversations/messages", params=query_params)
        response = conv_schemas.GetMessagesResponse.model_validate(response_dict)
        return response

    def get_all_messages_v2(
        self,
        claim_id: str,
        limit: str = "20",
        message_id: Optional[str] = None,
        direction: conv_schemas.PaginationDirection = conv_schemas.PaginationDirection.BACKWARD,
        max_timestamp: Optional[int] = None,
    ) -> Tuple[List[conv_schemas.Message], bool]:
        """Get all messages for a claim and check if it was reset with no staff messages.

        Args:
            partner_id: ID of the partner (not used in filtering but kept for compatibility)
            claim_id: ID of the claim to filter messages
            limit: Maximum number of messages per page
            message_id: Initial reference message ID for pagination
            direction: Initial pagination direction
            max_timestamp: Maximum timestamp to filter messages (in milliseconds)

        Returns:
            Tuple containing:
            - List of messages in chronological order (oldest first)
            - Boolean indicating if the chat was recently reset with no staff messages
        """
        all_messages = []
        next_message_id = message_id
        found_reset = False

        while True:
            messages_response = self.get_messages(
                claim_id=claim_id,
                message_id=next_message_id,
                direction=direction,
                limit=limit,
            )

            if not messages_response.messages:
                break

            # Filter by max_timestamp if provided
            messages = messages_response.messages
            if max_timestamp:
                messages = [msg for msg in messages if msg.timestamp <= max_timestamp * 1000]

            if direction == conv_schemas.PaginationDirection.BACKWARD:
                all_messages = messages + all_messages
            else:
                all_messages.extend(messages)

            # Check for reset sequence after adding messages
            all_messages, reset_found = filter_laas_messages_after_reset(all_messages)
            found_reset = found_reset or reset_found

            if reset_found:
                logger.debug("Reset sequence found. Returning all messages after reset.")
                break

            if not messages_response.next_message_id:
                break

            next_message_id = messages_response.next_message_id

        # Check if the chat has any lawyer or assistant messages
        has_staff_messages = any(msg.role in ["lawyer", "assistant"] for msg in all_messages)
        recently_reset = found_reset and not has_staff_messages
        if recently_reset:
            logger.info(f"Chat was reset with no lawyer/assistant messages for claim {claim_id}")

        return all_messages, recently_reset

    def simulate_requester_message(
        self,
        claim_id: str,
        body: str,
        reply_to_message_id: Optional[str] = None,
        is_forwarded: Optional[bool] = None,
        skip_ai_trigger: Optional[bool] = True,
        type: conv_schemas.MessageType = conv_schemas.MessageType.TEXT,
    ) -> conv_schemas.Message:
        """Simulate a requester message.

        Args:
            claim_id: ID of the claim
            body: Message body
            reply_to_message_id: ID of the message being replied to
            is_forwarded: Whether the message was forwarded
            skip_ai_trigger: Whether to skip AI trigger
            type: Message type

        Returns:
            Created Message object
        """
        request_data = conv_schemas.SimulateRequesterMessageRequest.model_validate(
            {
                "claimId": claim_id,
                "body": body,
                "replyToMessageId": reply_to_message_id,
                "isForwarded": is_forwarded,
                "skipAiTrigger": skip_ai_trigger,
                "type": type,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "conversations/simulate-requester-message", data=data)
        return conv_schemas.Message.model_validate(response_dict)

    def send_message(
        self,
        claim_id: str,
        type: conv_schemas.MessageType,
        body: Optional[str] = None,
        document_id: Optional[str] = None,
        reply_to_message_id: Optional[str] = None,
        source_type: Optional[conv_schemas.SourceType] = None,
        source_entity_id: Optional[str] = None,
        agent_name: Optional[str] = None,
        template: Optional[conv_schemas.MessageTemplate] = None,
        skip_ai_trigger: Optional[bool] = None,
        skip_external_send: Optional[bool] = None,
        sender: Optional[conv_schemas.RequestSenderType] = conv_schemas.RequestSenderType.AI,
        langfuse_trace_id: Optional[str] = None,
    ) -> conv_schemas.Message:
        """Send a message with support for text and files.

        Args:
            claim_id: ID of the claim
            type: Message type (TEXT, IMAGE, DOCUMENT, AUDIO, VIDEO)
            body: Message body (required for TEXT messages)
            document_id: Document ID (required for media messages)
            reply_to_message_id: ID of the message being replied to
            source_type: Source type of the message (default: partner_channel)
            source_entity_id: ID of the source entity (required when source_type is not partner_channel)
            agent_name: Name of the AI agent sending the message
            template: Message template with key and params
            skip_ai_trigger: Whether to skip AI trigger
            skip_external_send: Whether to skip external send (default: false)
            sender: Message sender type (USER or AI, defaults to USER)
            langfuse_trace_id: Trace ID for Langfuse tracking

        Returns:
            Created Message object
        """
        request_data = conv_schemas.SendMessageRequest.model_validate(
            {
                "claimId": claim_id,
                "type": type,
                "body": body,
                "documentId": document_id,
                "replyToMessageId": reply_to_message_id,
                "sourceType": source_type,
                "sourceEntityId": source_entity_id,
                "agentName": agent_name,
                "template": template,
                "skipAiTrigger": skip_ai_trigger,
                "skipExternalSend": skip_external_send,
                "sender": sender,
                "langfuseTraceId": langfuse_trace_id,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "conversations/send-message", data=data)
        return conv_schemas.Message.model_validate(response_dict)

    def send_template_message(
        self,
        claim_id: str,
        message: str,
        template_key: templates_schemas.TemplateKey = templates_schemas.TemplateKey.REACTIVATE_CHAT,
        reply_to_message_id: Optional[str] = None,
        agent_name: Optional[str] = None,
        skip_ai_trigger: Optional[bool] = None,
        sender: Optional[conv_schemas.RequestSenderType] = conv_schemas.RequestSenderType.AI,
        langfuse_trace_id: Optional[str] = None,
    ) -> conv_schemas.Message:
        """Send a template message with validation for WhatsApp template limitations.

        Args:
            claim_id: ID of the claim
            template_key: Template key/identifier
            message: Template message
            reply_to_message_id: ID of the message being replied to
            agent_name: Name of the AI agent sending the message
            skip_ai_trigger: Whether to skip AI trigger
            sender: Message sender type (USER or AI, defaults to AI)
            langfuse_trace_id: Trace ID for Langfuse tracking

        Returns:
            Created Message object

        Raises:
            ValueError: If template violates WhatsApp limitations
        """
        template = templates_schemas.TEMPLATES_MAP[template_key].prepare_message_template(message)

        return self.send_message(
            claim_id=claim_id,
            type=conv_schemas.MessageType.TEXT,
            template=template,
            reply_to_message_id=reply_to_message_id,
            agent_name=agent_name,
            skip_ai_trigger=skip_ai_trigger,
            sender=sender,
            langfuse_trace_id=langfuse_trace_id,
        )

    def reset_claim(
        self,
        claim_id: str,
    ) -> dict:
        """Reset a claim (available only in staging).

        Args:
            claim_id: ID of the claim

        Returns:
            Response dict with success message
        """
        request_data = conv_schemas.ResetClaimRequest.model_validate(
            {
                "claimId": claim_id,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "conversations/reset-claim", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return response_dict

    def create_signable_document(
        self,
        claim_id: str,
        name: str,
        external_id: str,
        signature_external_id: str,
        signature_created_at: str,
        type: claim_schemas.ClaimSignableDocumentType,
    ) -> claim_schemas.SignableDocument:
        """
        Create a signable document for a claim.

        Args:
            claim_id: ID of the claim
            name: Name of the document
            external_id: External ID of the document
            signature_external_id: Public ID of the signature
            signature_created_at: Creation date of the signature (ISO format)
            type: Type of the signable document (CONTRACT or PROXY)

        Returns:
            SignableDocument object from the API
        """
        request_data = claim_schemas.SignableDocument.model_validate(
            {
                "name": name,
                "externalId": external_id,
                "signature": claim_schemas.SignableDocumentSignature.model_validate(
                    {
                        "externalId": signature_external_id,
                        "createdAt": signature_created_at,
                    }
                ),
                "type": type,
            }
        )
        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request(
            "post",
            f"claims/{claim_id}/signable-documents",
            data=json.dumps(json_data),
        )

        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()

        return claim_schemas.SignableDocument.model_validate(response_dict)

    def update_signable_document_name(
        self,
        claim_id: str,
        document_id: str,
        name: str,
    ) -> claim_schemas.SignableDocument:
        """
        Update the name of a signable document.

        Args:
            claim_id: ID of the claim
            document_id: ID of the signable document
            name: New name for the document

        Returns:
            Updated SignableDocument object from the API
        """
        request_data = claim_schemas.UpdateSignableDocumentNameRequest(name=name)
        data = request_data.to_api_json()
        response_dict = self.request(
            "patch",
            f"claims/{claim_id}/signable-documents/{document_id}/name",
            data=data,
        )

        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()

        return claim_schemas.SignableDocument.model_validate(response_dict)

    #
    # Partners Endpoints
    #

    # TODO: Not implemented yet
    def get_partners(self) -> List[partner_schemas.Partner]:
        """Get all partners.

        Returns:
            List of Partner objects
        """
        response_dict = self.request("get", "partners")
        return [partner_schemas.Partner.model_validate(partner) for partner in response_dict]

    def get_partner(self, partner_id: str) -> partner_schemas.Partner:
        """Get partner by ID.

        Args:
            partner_id: ID of the partner

        Returns:
            Partner object
        """
        response_dict = self.request("get", f"partners/{partner_id}")
        return partner_schemas.Partner.model_validate(response_dict)

    def try_get_partner_name(self, partner_id: Optional[str]) -> str:
        """Get partner name, returning 'Unknown' if not found."""
        if not partner_id:
            return "Unknown"
        try:
            partner_data = self.request("get", f"partners/{partner_id}")
            if isinstance(partner_data, requests.Response):
                partner_data = partner_data.json()
            return partner_data["name"]
        except Exception as e:
            logger.error(f"Error trying to get partner name: {e}")
            return "Unknown"

    def get_partner_id_by_email(self, email: str) -> str:
        """Get partner ID by email.

        Args:
            email: Email of the partner

        Returns:
            Partner ID
        """
        # TODO: Rota inventada. A ver como fazer quando formos integrar com o front via `LaasUserAuthMiddleware`
        response_dict = self.request("get", f"partners/email/{email}")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return response_dict["partnerId"]

    #
    # Users Endpoints
    #

    def create_user(
        self,
        name: str,
        email: str,
        role: user_schemas.UserRole,
        partner_id: Optional[str] = None,
        slack_id: Optional[str] = None,
    ) -> user_schemas.User:
        """Create a new user.

        Args:
            name: User's name
            email: User's email
            role: User's role (lexter_user or partner_user)
            partner_id: Partner ID (optional)
            slack_id: Slack user ID (optional)

        Returns:
            Created User object
        """
        request_data = user_schemas.CreateUserRequest.model_validate(
            {
                "name": name,
                "email": email,
                "role": role,
                "partnerId": partner_id,
                "slackId": slack_id,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "users", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return user_schemas.User.model_validate(response_dict)

    def list_users(
        self,
        page: Optional[str] = None,
        limit: Optional[str] = None,
        sort: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        role: Optional[str] = None,
        partner_id: Optional[str] = None,
    ) -> user_schemas.UsersListResponse:
        """List users with pagination and filters.

        Args:
            page: Page number
            limit: Items per page
            sort: Sort criteria (e.g., "name:asc", "createdAt:desc")
            status: Filter by status (active/inactive)
            search: Search term (name or email)
            role: Filter by role (lexter_user/partner_user)
            partner_id: Filter by partner ID

        Returns:
            UsersListResponse with users and pagination info
        """
        params = user_schemas.GetUsersParams.model_validate(
            {
                "page": page,
                "limit": limit,
                "sort": sort,
                "status": status,
                "search": search,
                "role": role,
                "partnerId": partner_id,
            }
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("get", "users", params=query_params)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return user_schemas.UsersListResponse.model_validate(response_dict)

    def get_current_user(self) -> user_schemas.User:
        """Get current user information.

        Returns:
            Current User object
        """
        response_dict = self.request("get", "users/me")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return user_schemas.User.model_validate(response_dict)

    def update_user(
        self,
        user_id: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        status: Optional[user_schemas.UserStatus] = None,
        role: Optional[user_schemas.UserRole] = None,
        partner_id: Optional[str] = None,
        slack_id: Optional[str] = None,
    ) -> user_schemas.User:
        """Update an existing user.

        Args:
            user_id: ID of the user to update
            name: User's name (optional)
            email: User's email (optional)
            status: User's status (optional)
            role: User's role (optional)
            partner_id: Partner ID (optional)
            slack_id: Slack user ID (optional)

        Returns:
            Updated User object
        """
        request_data = user_schemas.UpdateUserRequest.model_validate(
            {
                "name": name,
                "email": email,
                "status": status,
                "role": role,
                "partnerId": partner_id,
                "slackId": slack_id,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("put", f"users/{user_id}", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return user_schemas.User.model_validate(response_dict)

    def get_users(self, user_ids: List[str]) -> List[user_schemas.User]:
        """Get multiple users by their IDs.

        Note: This method is kept for backward compatibility.
        Consider using list_users() for more advanced filtering and pagination.

        Args:
            user_ids: List of user IDs to fetch

        Returns:
            List of User objects
        """
        users = []
        for user_id in user_ids:
            user_data = self.request("get", f"users/{user_id}")
            if isinstance(user_data, requests.Response):
                user_data = user_data.json()
            users.append(user_schemas.User.model_validate(user_data))
        return users

    def get_user(self, user_id: str) -> user_schemas.User:
        """Get user by ID.

        Args:
            user_id: ID of the user

        Returns:
            User object
        """
        response_dict = self.request("get", f"users/{user_id}")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return user_schemas.User.model_validate(response_dict)

    def try_get_user_email(self, user_id: Optional[str]) -> str:
        """Get user email, returning 'Unknown' if not found."""
        if not user_id:
            return "Unknown"
        try:
            user_data = self.request("get", f"users/{user_id}")
            if isinstance(user_data, requests.Response):
                user_data = user_data.json()
            return user_data["email"]
        except Exception as e:
            logger.error(f"Error trying to get user email: {e}")
            return "Unknown"

    #
    # Claim Documents Endpoints
    #

    def get_claim_files(
        self,
        claim_id: str,
        page: Optional[str] = None,
        limit: Optional[str] = None,
    ) -> cd_schemas.ClaimFilesListResponse:
        """Get files for a specific claim with pagination.

        Args:
            claim_id: ID of the claim
            page: Page number
            limit: Items per page

        Returns:
            ClaimFilesListResponse with documents and pagination info
        """
        params = cd_schemas.GetClaimFilesParams(
            page=page,
            limit=limit,
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("get", f"claims/{claim_id}/files", params=query_params)
        return cd_schemas.ClaimFilesListResponse.model_validate(response_dict)

    def get_all_claim_files(self, claim_id: str, limit: str = "50") -> List[cd_schemas.ClaimFile]:
        """Get all files for a specific claim by handling pagination automatically.

        Args:
            claim_id: ID of the claim to filter files for.
            limit: Maximum number of files per page.

        Returns:
            List of all ClaimFile objects.
        """
        all_files = []
        current_page = 0
        while True:
            response = self.get_claim_files(claim_id=claim_id, page=str(current_page), limit=limit)
            if not response.data:
                break
            all_files.extend(response.data)
            if response.pagination.page >= response.pagination.total_pages - 1:
                break
            current_page += 1
        return all_files

    #
    # Claim Notes Endpoints
    #

    def get_claim_notes(
        self,
        claim_id: str,
        author_id: Optional[str] = None,
        status: Optional[str] = None,
        in_summary: Optional[bool] = None,
        search: Optional[str] = None,
        page: Optional[str] = "1",
        limit: Optional[str] = "100",
    ) -> notes_schemas.ClaimNotesListResponse:
        """Get notes for a specific claim with filters and pagination."""

        # Convert status string to enum if provided
        status_enum = None
        if status:
            try:
                status_enum = notes_schemas.ClaimNoteStatus(status)
            except ValueError:
                logger.warning(f"Invalid status value: {status}. Valid values are: {[s.value for s in notes_schemas.ClaimNoteStatus]}")

        # Only include parameters that are not None
        params_dict = {}
        if author_id is not None:
            params_dict["authorId"] = author_id
        if status_enum is not None:
            params_dict["status"] = status_enum
        if in_summary is not None:
            params_dict["inSummary"] = in_summary
        if search is not None:
            params_dict["search"] = search
        if page is not None:
            params_dict["page"] = page
        if limit is not None:
            params_dict["limit"] = limit

        params = notes_schemas.GetClaimNotesParams.model_validate(params_dict)
        logger.info(f"Params: {params}")
        query_params = params.model_dump(by_alias=True, exclude_none=True)

        # Debug: log the parameters being sent
        logger.info(f"Making request to claims/{claim_id}/notes with params: {query_params}")

        response_dict = self.request("get", f"claims/{claim_id}/notes", params=query_params)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return notes_schemas.ClaimNotesListResponse.model_validate(response_dict)

    # TODO: Not implemented yet
    def create_claim_note(
        self,
        claim_id: str,
        content: str,
        author_id: str,
        author_name: str,
    ) -> notes_schemas.ClaimNote:
        """Create a new note for a specific claim.

        Args:
            claim_id: ID of the claim
            content: Note content
            author_id: ID of the note author
            author_name: Name of the note author

        Returns:
            Created ClaimNote object
        """
        request_data = notes_schemas.CreateClaimNoteRequest(
            content=content,
            author=notes_schemas.Author(
                id=author_id,
                name=author_name,
            ),
        )

        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("post", f"claims/{claim_id}/notes", data=json.dumps(json_data))
        return notes_schemas.ClaimNote.model_validate(response_dict)

    # TODO: Not implemented yet
    def update_claim_note_content(
        self,
        claim_id: str,
        note_id: str,
        content: str,
    ) -> notes_schemas.ClaimNote:
        """Update the content of a specific note.

        Args:
            claim_id: ID of the claim
            note_id: ID of the note
            content: New content for the note

        Returns:
            Updated ClaimNote object
        """
        request_data = notes_schemas.UpdateClaimNoteContentRequest(content=content)
        json_data = request_data.model_dump(exclude_none=True, by_alias=True)
        response_dict = self.request("patch", f"claims/{claim_id}/notes/{note_id}/content", data=json.dumps(json_data))
        return notes_schemas.ClaimNote.model_validate(response_dict)

    # TODO: Not implemented yet
    def add_claim_note_to_summary(
        self,
        claim_id: str,
        note_id: str,
    ) -> notes_schemas.ClaimNote:
        """Add a note to the claim summary.

        Args:
            claim_id: ID of the claim
            note_id: ID of the note

        Returns:
            Updated ClaimNote object
        """
        response_dict = self.request("patch", f"claims/{claim_id}/notes/{note_id}/summary/add")
        return notes_schemas.ClaimNote.model_validate(response_dict)

    def remove_claim_note_from_summary(
        self,
        claim_id: str,
        note_id: str,
    ) -> notes_schemas.ClaimNote:
        """Remove a note from the claim summary.

        Args:
            claim_id: ID of the claim
            note_id: ID of the note

        Returns:
            Updated ClaimNote object
        """
        response_dict = self.request("patch", f"claims/{claim_id}/notes/{note_id}/summary/remove")
        return notes_schemas.ClaimNote.model_validate(response_dict)

    # TODO: Not implemented yet
    def archive_claim_note(
        self,
        claim_id: str,
        note_id: str,
    ) -> notes_schemas.ClaimNote:
        """Archive a claim note.

        Args:
            claim_id: ID of the claim
            note_id: ID of the note

        Returns:
            Updated ClaimNote object
        """
        response_dict = self.request("patch", f"claims/{claim_id}/notes/{note_id}/archive")
        return notes_schemas.ClaimNote.model_validate(response_dict)

    # TODO: Not implemented yet
    def restore_claim_note(
        self,
        claim_id: str,
        note_id: str,
    ) -> notes_schemas.ClaimNote:
        """Restore an archived claim note.

        Args:
            claim_id: ID of the claim
            note_id: ID of the note

        Returns:
            Updated ClaimNote object
        """
        response_dict = self.request("patch", f"claims/{claim_id}/notes/{note_id}/restore")
        return notes_schemas.ClaimNote.model_validate(response_dict)

    #
    # Claims Endpoints
    #

    def create_claim(
        self,
        partner_id: str,
        requester_external_id: str,
        requester_name: str,
        requester_phone: Optional[str] = None,
        requester_marital_status: Optional[str] = None,
        requester_occupation: Optional[str] = None,
        requester_cpf: Optional[str] = None,
        requester_rg: Optional[str] = None,
        requester_email: Optional[str] = None,
        requester_street_name: Optional[str] = None,
        requester_house_number: Optional[str] = None,
        requester_neighborhood: Optional[str] = None,
        requester_zip_code: Optional[str] = None,
        requester_city: Optional[str] = None,
        requester_state: Optional[str] = None,
        claim_type: Optional[claim_schemas.ClaimType] = None,
        benefit: Optional[claim_schemas.BenefitType] = None,
        lead_source: Optional[claim_schemas.LeadSource] = None,
        partner_channel_id: Optional[str] = None,
        created_at: Optional[str] = None,
        assignees: Optional[List[claim_schemas.Assignee]] = None,
    ) -> claim_schemas.Claim:
        """Create a new claim.

        Args:
            partner_id: ID of the partner
            requester_external_id: External ID of the requester (required)
            requester_name: Name of the requester (required)
            requester_phone: Requester's phone number
            requester_marital_status: Requester's marital status
            requester_occupation: Requester's occupation
            requester_cpf: Requester's CPF document
            requester_rg: Requester's RG document
            requester_email: Requester's email
            requester_street_name: Street name of requester's address
            requester_house_number: House number of requester's address
            requester_neighborhood: Neighborhood of requester's address
            requester_zip_code: Zip code of requester's address
            requester_city: City of requester's address
            requester_state: State of requester's address
            claim_type: Type of claim (ELDERLY, PCD, OTHER)
            benefit: Type of benefit
            lead_source: Lead source information
            partner_channel_id: Partner channel ID
            created_at: Creation timestamp (ISO string)
            assignees: List of initial assignees

        Returns:
            Created Claim object with last_message populated
        """
        requester = claim_schemas.CreateClaimRequester.model_validate(
            {
                "externalId": requester_external_id,
                "name": requester_name,
                "phoneNumber": requester_phone,
                "maritalStatus": requester_marital_status,
                "occupation": requester_occupation,
                "cpf": requester_cpf,
                "rg": requester_rg,
                "email": requester_email,
                "streetName": requester_street_name,
                "houseNumber": requester_house_number,
                "neighborhood": requester_neighborhood,
                "zipCode": requester_zip_code,
                "city": requester_city,
                "state": requester_state,
            }
        )

        request_data = claim_schemas.CreateClaimRequest.model_validate(
            {
                "partnerId": partner_id,
                "requester": requester,
                "type": claim_type,
                "benefit": benefit,
                "leadSource": lead_source,
                "partnerChannelId": partner_channel_id,
                "createdAt": created_at,
                "assignees": assignees,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "claims", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    def get_claims(
        self,
        page: Optional[str] = None,
        limit: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: Optional[str] = None,
        status: Optional[str] = None,
        stage: Optional[str] = None,
        type: Optional[str] = None,
        benefit: Optional[str] = None,
        assignee_id: Optional[str] = None,
        partner_id: Optional[str] = None,
        tags: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        last_contact_start: Optional[str] = None,
        last_contact_end: Optional[str] = None,
        unresponded_messages: Optional[str] = None,
        ai_enabled: Optional[str] = None,
        search_term: Optional[str] = None,
    ) -> claim_schemas.ClaimsListResponse:
        """Get claims with pagination and filters.

        Args:
            page: Page number
            limit: Items per page
            sort_by: Field for sorting
            sort_order: Direction of sorting ('asc' or 'desc')
            status: Filter by status (array or comma-separated)
            stage: Filter by funnel stage (array or comma-separated)
            type: Filter by requester type (array or comma-separated)
            benefit: Filter by benefit type (array or comma-separated)
            assignee_id: Filter by one or more assignee IDs (array or comma-separated)
            partner_id: Filter by partner ID
            tags: Filter by multiple tags (comma-separated slugs)
            created_at_start: Start date for creation (ISO 8601)
            created_at_end: End date for creation (ISO 8601)
            last_contact_start: Start date for last contact (ISO 8601)
            last_contact_end: End date for last contact (ISO 8601)
            unresponded_messages: Filter by claims with unresponded messages (string enum: 'true'/'false')
            ai_enabled: Filter by claims with AI enabled (string enum: 'true'/'false')
            search_term: Search term (name, phone, or tags)

        Returns:
            ClaimsListResponse with claims and pagination info, with last_message populated for each claim
        """
        params = claim_schemas.GetClaimsParams.model_validate(
            {
                "page": page,
                "limit": limit,
                "sortBy": sort_by,
                "sortOrder": sort_order,
                "status": status,
                "stage": stage,
                "type": type,
                "benefit": benefit,
                "assigneeId": assignee_id,
                "partnerId": partner_id,
                "tags": tags,
                "createdAtStart": created_at_start,
                "createdAtEnd": created_at_end,
                "lastContactStart": last_contact_start,
                "lastContactEnd": last_contact_end,
                "unrespondedMessages": unresponded_messages,
                "aiEnabled": ai_enabled,
                "searchTerm": search_term,
            }
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("get", "claims", params=query_params)

        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()

        # Remove temporary workaround - ai_enabled is now properly handled in query params
        for item in response_dict.get("data", []):
            if "lastMessage" in item:
                del item["lastMessage"]

        claims_response = claim_schemas.ClaimsListResponse(**response_dict)

        # Get the last message for each claim
        # TODO: Ajuste temporário enquanto não recebemos o claim.last_message
        for claim in claims_response.data:
            try:
                messages_response = self.get_messages(claim_id=claim.id, limit="1")
                if messages_response.messages:
                    claim.last_message = messages_response.messages[0]
            except Exception as e:
                logger.error(f"Error getting last message for claim {claim.id}: {e}")

        return claims_response

    def get_claim(self, claim_id: str) -> claim_schemas.Claim:
        """Get claim by ID.

        Args:
            claim_id: ID of the claim

        Returns:
            Claim object with last_message populated
        """
        response_dict = self.request("get", f"claims/{claim_id}")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    def update_claim_requester(
        self,
        claim_id: str,
        name: Optional[str] = None,
        phone_number: Optional[str] = None,
        marital_status: Optional[str] = None,
        occupation: Optional[str] = None,
        cpf: Optional[str] = None,
        rg: Optional[str] = None,
        email: Optional[str] = None,
        street_name: Optional[str] = None,
        house_number: Optional[str] = None,
        neighborhood: Optional[str] = None,
        zip_code: Optional[str] = None,
        city: Optional[str] = None,
        state: Optional[str] = None,
        overwrite: Optional[bool] = None,
    ) -> claim_schemas.Claim:
        """Update requester information for a claim.

        Args:
            claim_id: ID of the claim
            name: Requester's name
            phone_number: Requester's phone number
            marital_status: Requester's marital status
            occupation: Requester's occupation
            cpf: Requester's CPF document
            rg: Requester's RG document
            email: Requester's email
            street_name: Street name of requester's address
            house_number: House number of requester's address
            neighborhood: Neighborhood of requester's address
            zip_code: Zip code of requester's address
            city: City of requester's address
            state: State of requester's address
            overwrite: Whether to overwrite all fields or just update provided ones

        Returns:
            Updated Claim object
        """
        request_data = claim_schemas.UpdateRequesterRequest.model_validate(
            {
                "name": name,
                "phoneNumber": phone_number,
                "maritalStatus": marital_status,
                "occupation": occupation,
                "cpf": cpf,
                "rg": rg,
                "email": email,
                "streetName": street_name,
                "houseNumber": house_number,
                "neighborhood": neighborhood,
                "zipCode": zip_code,
                "city": city,
                "state": state,
                "overwrite": overwrite,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("patch", f"claims/{claim_id}/requester", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    def update_claim_stage(
        self,
        claim_id: str,
        stage: claim_schemas.ClaimStage,
    ) -> claim_schemas.Claim:
        """Update stage for a claim.

        Args:
            claim_id: ID of the claim
            stage: New stage for the claim

        Returns:
            Updated Claim object
        """
        request_data = claim_schemas.UpdateClaimStageRequest(stage=stage)
        data = request_data.to_api_json()
        response_dict = self.request("patch", f"claims/{claim_id}/stage", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    def enable_claim_ai(self, claim_id: str) -> claim_schemas.Claim:
        """Enable AI for a specific claim.

        Args:
            claim_id: ID of the claim

        Returns:
            Updated Claim object with AI enabled
        """
        response_dict = self.request("post", f"claims/{claim_id}/enable-ai")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    def disable_claim_ai(self, claim_id: str) -> claim_schemas.Claim:
        """Disable AI for a specific claim.

        Args:
            claim_id: ID of the claim

        Returns:
            Updated Claim object with AI disabled
        """
        response_dict = self.request("post", f"claims/{claim_id}/disable-ai")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    def abandon_claim(self, claim_id: str, reason: str) -> claim_schemas.Claim:
        """Abandon a claim with justification.

        Args:
            claim_id: ID of the claim to abandon
            reason: Reason for abandonment

        Returns:
            Updated Claim object with abandonment information
        """
        request_data = claim_schemas.AbandonClaimRequest(reason=reason)
        data = request_data.to_api_json()
        response_dict = self.request("patch", f"claims/{claim_id}/abandon", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return self._create_claim_with_last_message(response_dict)

    #
    # Tasks Endpoints
    #

    def create_task(
        self,
        claim_id: str,
        partner_id: str,
        title: str,
        description: Optional[str] = None,
        stage: str = "A fazer",
        priority: task_schemas.TaskPriority = task_schemas.TaskPriority.MEDIUM,
        ai_agent_flag: Optional[str] = None,
        assignee_id: Optional[str] = None,
        assignee_name: Optional[str] = None,
        tags: Optional[List[dict]] = None,
        due_date: Optional[datetime] = None,
        claim_requester_name: Optional[str] = None,
        claim_requester_phone_number: Optional[str] = None,
    ) -> task_schemas.Task:
        """Create a new task with AI enhancements.

        This method automatically:
        - Adds "AI Created" tag to all tasks
        - Rounds due date minutes to 0, 15, 30, or 45 (preferring 0)
        - Determines appropriate tags based on task content

        Args:
            claim_id: ID of the claim
            partner_id: ID of the partner
            title: Task title (1-255 characters)
            description: Task description (optional)
            stage: Task stage (default: "A fazer")
            priority: Task priority (default: MEDIUM)
            ai_agent_flag: AI agent flag (default: NONE)
            assignee_id: ID of the assignee (optional)
            assignee_name: Name of the assignee (optional)
            tags: List of custom tags (optional) - will be added to AI-determined tags
            due_date: Due date as datetime object (optional) - minutes will be rounded
            claim_requester_name: Name of the claim requester (optional)
            claim_requester_phone_number: Phone number of the claim requester (optional)

        Returns:
            Created Task object
        """
        # Extract tag names from existing tags dict format for compatibility
        custom_tag_names = None
        if tags:
            custom_tag_names = []
            for tag in tags:
                name = tag.get("name")
                if name and isinstance(name, str):
                    custom_tag_names.append(name)

        # Enhance task data with AI improvements
        enhanced_data = enhance_task_creation_data(
            title=title,
            description=description,
            due_date=due_date,
            tags=custom_tag_names,
            stage=stage,
            priority=priority,
            assignee_id=assignee_id,
            assignee_name=assignee_name,
            ai_agent_flag=ai_agent_flag,
        )

        # Log the enhancements applied
        if enhanced_data["due_date"] != due_date:
            logger.info(f"Task '{title}': Due date rounded from {due_date} to {enhanced_data['due_date']}")

        tag_names = [tag["name"] for tag in enhanced_data["tags"]]
        logger.info(f"Task '{title}': Applied tags: {tag_names}")

        request_data = task_schemas.CreateTaskRequest.model_validate(
            {
                "claimId": claim_id,
                "partnerId": partner_id,
                "title": enhanced_data["title"],
                "description": enhanced_data["description"],
                "stage": enhanced_data["stage"],
                "priority": enhanced_data["priority"],
                "aiAgentFlag": enhanced_data["ai_agent_flag"],
                "assigneeId": enhanced_data["assignee_id"],
                "assigneeName": enhanced_data["assignee_name"],
                "tags": enhanced_data["tags"],  # Now includes AI-determined tags
                "dueDate": enhanced_data["due_date"],  # Now has rounded minutes
                "claimRequesterName": claim_requester_name,
                "claimRequesterPhoneNumber": claim_requester_phone_number,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "tasks", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def get_tasks(
        self,
        partner_id: Optional[str] = None,
        claim_id: Optional[str] = None,
        status: Optional[str] = None,
        stage: Optional[str] = None,
        priority: Optional[str] = None,
        ai_agent_flag: Optional[str] = None,
        assignee_id: Optional[str] = None,
        tags: Optional[str] = None,
        due_date_start: Optional[str] = None,
        due_date_end: Optional[str] = None,
        created_at_start: Optional[str] = None,
        created_at_end: Optional[str] = None,
        is_partner_user_assigned: Optional[str] = None,
        page: Optional[str] = "0",
        limit: Optional[str] = "15",
        sort: Optional[str] = None,
    ) -> task_schemas.TasksListResponse:
        """Get list of tasks with filtering and pagination.

        Args:
            partner_id: Filter by partner ID
            claim_id: Filter by claim ID
            status: Filter by status
            stage: Filter by stage
            priority: Filter by priority
            ai_agent_flag: Filter by AI agent flag
            assignee_id: Filter by assignee ID
            tags: Filter by tags
            due_date_start: Filter by due date start
            due_date_end: Filter by due date end
            created_at_start: Filter by created at start
            created_at_end: Filter by created at end
            is_partner_user_assigned: Filter by partner user assigned
            page: Page number (default: 1)
            limit: Items per page (default: 15)
            sort: Sort criteria

        Returns:
            TasksListResponse object containing tasks and pagination info
        """
        params = task_schemas.TasksListParams.model_validate(
            {
                "partnerId": partner_id,
                "claimId": claim_id,
                "status": status,
                "stage": stage,
                "priority": priority,
                "aiAgentFlag": ai_agent_flag,
                "assigneeId": assignee_id,
                "tags": tags,
                "dueDateStart": due_date_start,
                "dueDateEnd": due_date_end,
                "createdAtStart": created_at_start,
                "createdAtEnd": created_at_end,
                "isPartnerUserAssigned": is_partner_user_assigned,
                "page": page,
                "limit": limit,
                "sort": sort,
            }
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("get", "tasks", params=query_params)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.TasksListResponse.model_validate(response_dict)

    def get_task(self, task_id: str) -> task_schemas.Task:
        """Get a specific task by ID.

        Args:
            task_id: ID of the task

        Returns:
            Task object
        """
        response_dict = self.request("get", f"tasks/{task_id}")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_title(self, task_id: str, title: str) -> task_schemas.Task:
        """Update task title.

        Args:
            task_id: ID of the task
            title: New title (1-200 characters)

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskTitleRequest(title=title)
        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("patch", f"tasks/{task_id}/title", data=json.dumps(json_data))
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_description(self, task_id: str, description: str) -> task_schemas.Task:
        """Update task description.

        Args:
            task_id: ID of the task
            description: New description

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskDescriptionRequest(description=description)
        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("patch", f"tasks/{task_id}/description", data=json.dumps(json_data))
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_stage(self, task_id: str, stage: str) -> task_schemas.Task:
        """Update task stage.

        Args:
            task_id: ID of the task
            stage: New stage

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskStageRequest(stage=stage)
        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("patch", f"tasks/{task_id}/stage", data=json.dumps(json_data))
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_priority(self, task_id: str, priority: task_schemas.TaskPriority) -> task_schemas.Task:
        """Update task priority.

        Args:
            task_id: ID of the task
            priority: New priority

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskPriorityRequest(priority=priority)
        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("patch", f"tasks/{task_id}/priority", data=json.dumps(json_data))
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_assignee(self, task_id: str, assignee_id: str) -> task_schemas.Task:
        """Update task assignee.

        Args:
            task_id: ID of the task
            assignee_id: ID of the new assignee

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskAssigneeRequest(assigneeId=assignee_id)
        json_data = request_data.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("patch", f"tasks/{task_id}/assignee", data=json.dumps(json_data))
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_due_date(self, task_id: str, due_date: Optional[datetime] = None) -> task_schemas.Task:
        """Update task due date.

        Args:
            task_id: ID of the task
            due_date: New due date in ISO 8601 format (None to remove)

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskDueDateRequest(dueDate=due_date)
        data = request_data.to_api_json()
        response_dict = self.request("patch", f"tasks/{task_id}/due-date", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def archive_task(self, task_id: str) -> task_schemas.Task:
        """Archive a task.

        Args:
            task_id: ID of the task

        Returns:
            Updated Task object
        """
        response_dict = self.request("patch", f"tasks/{task_id}/archive")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def update_task_ai_agent_flag(self, task_id: str, ai_agent_flag: str) -> task_schemas.Task:
        """Update task AI agent flag.

        Args:
            task_id: ID of the task
            ai_agent_flag: New AI agent flag

        Returns:
            Updated Task object
        """
        request_data = task_schemas.UpdateTaskAiAgentFlagRequest(aiAgentFlag=ai_agent_flag)
        data = request_data.to_api_json()
        response_dict = self.request("patch", f"tasks/{task_id}/ai-agent-flag", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    def restore_task(self, task_id: str) -> task_schemas.Task:
        """Restore an archived task.

        Args:
            task_id: ID of the task

        Returns:
            Updated Task object
        """
        response_dict = self.request("patch", f"tasks/{task_id}/restore")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return task_schemas.Task.model_validate(response_dict)

    #
    # Required Documents Endpoints
    #

    def create_required_document(
        self,
        claim_id: str,
        name: str,
        document_type: rd_schemas.DocumentType,
        is_mandatory: bool = True,
        description: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> rd_schemas.RequiredDocument:
        """Create a new required document for a claim.

        Args:
            claim_id: ID of the claim
            name: Name of the required document
            document_type: Type of the document
            is_mandatory: Whether the document is mandatory (default: True)
            description: Description of the required document
            notes: Additional notes about the document

        Returns:
            Created RequiredDocument object
        """
        request_data = rd_schemas.CreateRequiredDocumentRequest.model_validate(
            {
                "claimId": claim_id,
                "name": name,
                "documentType": document_type,
                "isMandatory": is_mandatory,
                "description": description,
                "notes": notes,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", "required-documents", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return rd_schemas.RequiredDocument.model_validate(response_dict)

    def get_required_document(self, required_document_id: str) -> Optional[rd_schemas.RequiredDocument]:
        """Get a required document by ID.

        Args:
            required_document_id: ID of the required document

        Returns:
            RequiredDocument object or None if not found
        """
        response_dict = self.request("get", f"required-documents/{required_document_id}")
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()

        if response_dict is None:
            return None

        return rd_schemas.RequiredDocument.model_validate(response_dict)

    def list_required_documents_by_claim(
        self,
        claim_id: str,
        status: Optional[rd_schemas.RequiredDocumentStatus] = None,
        document_type: Optional[rd_schemas.DocumentType] = None,
        is_mandatory: Optional[bool] = None,
        page: Optional[str] = "1",
        limit: Optional[str] = "50",
    ) -> rd_schemas.RequiredDocumentsListResponse:
        """List required documents for a claim with optional filters.

        Args:
            claim_id: ID of the claim
            status: Filter by document status
            document_type: Filter by document type
            is_mandatory: Filter by mandatory/optional documents
            page: Page number for pagination
            limit: Items per page

        Returns:
            RequiredDocumentsListResponse with documents and pagination info
        """
        params = rd_schemas.GetRequiredDocumentsParams.model_validate(
            {
                "status": status.value if status else None,
                "documentType": document_type.value if document_type else None,
                "isMandatory": is_mandatory,
                "page": page,
                "limit": limit,
            }
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response_dict = self.request("get", f"required-documents/claim/{claim_id}", params=query_params)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return rd_schemas.RequiredDocumentsListResponse.model_validate(response_dict)

    def update_required_document_notes(
        self,
        required_document_id: str,
        notes: Optional[str] = None,
    ) -> rd_schemas.RequiredDocument:
        """Update notes for a required document.

        Args:
            required_document_id: ID of the required document
            notes: New notes (None to clear notes)

        Returns:
            Updated RequiredDocument object
        """
        request_data = rd_schemas.UpdateNotesRequest.model_validate(
            {
                "notes": notes,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("put", f"required-documents/{required_document_id}/notes", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return rd_schemas.RequiredDocument.model_validate(response_dict)

    def create_document_entry(
        self,
        required_document_id: str,
        document_id: str,
        notes: Optional[str] = None,
    ) -> rd_schemas.DocumentEntry:
        """Create a new document entry for a required document.

        Args:
            required_document_id: ID of the required document
            document_id: ID of the document (reference to Files module)
            notes: Optional notes about the document entry

        Returns:
            Created DocumentEntry object
        """
        request_data = rd_schemas.CreateDocumentEntryRequest.model_validate(
            {
                "documentId": document_id,
                "notes": notes,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request("post", f"required-documents/{required_document_id}/entries", data=data)
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return rd_schemas.DocumentEntry.model_validate(response_dict)

    def validate_document_entry(
        self,
        required_document_id: str,
        document_entry_id: str,
        notes: Optional[str] = None,
    ) -> rd_schemas.DocumentEntry:
        """Approve/validate a document entry.

        Args:
            required_document_id: ID of the required document
            document_entry_id: ID of the document entry
            notes: Optional validation notes

        Returns:
            Updated DocumentEntry object
        """
        request_data = rd_schemas.ValidateDocumentEntryRequest.model_validate(
            {
                "notes": notes,
            }
        )

        data = request_data.to_api_json()
        response_dict = self.request(
            "put",
            f"required-documents/{required_document_id}/entries/{document_entry_id}/validate",
            data=data,
        )
        if isinstance(response_dict, requests.Response):
            response_dict = response_dict.json()
        return rd_schemas.DocumentEntry.model_validate(response_dict)


def filter_laas_messages_after_reset(all_messages: List[conv_schemas.Message]) -> Tuple[List[conv_schemas.Message], bool]:
    """Filter LAAS messages after the latest 'reset'/'Chat resetado' sequence."""
    for i in range(len(all_messages) - 2, -1, -1):
        current_message = all_messages[i]
        next_message = all_messages[i + 1] if i + 1 < len(all_messages) else None

        current_body = (current_message.body or "").lower()
        next_body = (next_message.body or "").lower() if next_message else ""

        is_reset_sequence = next_message is not None and current_body == "reset" and "chat resetado" in next_body

        if is_reset_sequence:
            reset_index = i + 1
            filtered_messages = all_messages[reset_index + 1 :]
            logger.debug(f"Reset sequence found. Filtered out {reset_index + 1} messages, returning {len(filtered_messages)} messages after reset.")
            return filtered_messages, True

    logger.info("No reset sequence found. Returning all messages.")
    return all_messages, False


if __name__ == "__main__":
    from lexter_copilot.external_services.clients import laas_client
    from lexter_copilot.external_services.laas_core.schemas import required_documents as rd_schemas

    claim_id = "684ae33f838c2d98373df75b"
    claim = laas_client.get_claim(claim_id)

    # 1. Criar required document
    created_required_doc = laas_client.create_required_document(
        claim_id,
        "Documento de Identidade",
        rd_schemas.DocumentType.IDENTIFICATION,
        is_mandatory=True,
        description="Documento oficial de identificação",
        notes="Documento obrigatório para o processo",
    )
    print("1. Required document criado:", created_required_doc)

    # 2. Listar required documents do claim
    req_docs_resp = laas_client.list_required_documents_by_claim(claim_id)
    print("2. Lista de required documents do claim:")
    for req_doc in req_docs_resp.items:
        print(f"   - {req_doc.required_document_id}: {req_doc.name} ({req_doc.document_type})")

    # 3. Obter required document específico
    specific_doc = laas_client.get_required_document(created_required_doc.required_document_id)
    print("3. Required document específico:", specific_doc)

    # 4. Atualizar notas do required document
    updated_doc = laas_client.update_required_document_notes(created_required_doc.required_document_id, notes="Notas atualizadas para teste")
    print("4. Required document com notas atualizadas:", updated_doc)

    # 5. Criar document entry
    document_entry = laas_client.create_document_entry(
        created_required_doc.required_document_id, "test_document_id_123", notes="Documento enviado pelo usuário"
    )
    print("5. Document entry criado:", document_entry)

    # 6. Validar document entry
    validated_entry = laas_client.validate_document_entry(
        created_required_doc.required_document_id, document_entry.document_entry_id, notes="Documento validado com sucesso"
    )
    print("6. Document entry validado:", validated_entry)
