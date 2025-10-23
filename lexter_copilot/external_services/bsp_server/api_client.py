import json
from typing import Any, Dict, List, Optional, Tuple, Union

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.base import BaseApi
from lexter_copilot.external_services.bsp_server.schemas import chat as chat_schemas
from lexter_copilot.external_services.bsp_server.schemas import message as bsp_msg_schemas


class BSPServerApi(BaseApi):
    def __init__(
        self,
        api_url: str,
        auth_token: str,
        **kwargs,
    ):
        super().__init__(api_url, auth_token, **kwargs)

    def get_company_chats(self, company_id: str) -> List[chat_schemas.Chat]:
        """Get all chats for a specific company."""
        params = {"companyId": company_id}
        response = self.request("get", "chats", params=params)
        return [chat_schemas.Chat(**chat) for chat in response]

    def get_company_chats_with_filters(
        self,
        company_id: str,
        limit: Optional[int] = None,
        last_evaluated_key: Optional[Dict[str, Any]] = None,
        with_media_signed_url: Optional[bool] = None,
        assigned_user_ids: Optional[List[str]] = None,
        exclude_assigned_user_ids: Optional[List[str]] = None,
        lead_stages: Optional[List[str]] = None,
        chat_modes: Optional[List[chat_schemas.ChatMode]] = None,
        statuses: Optional[List[chat_schemas.ChatStatus]] = None,
        tag_ids: Optional[List[str]] = None,
        ignore_hidden: Optional[bool] = None,
    ) -> chat_schemas.GetCompanyChatsResponse:
        """Get chats for a company with advanced filtering and pagination support."""

        params_data = chat_schemas.GetCompanyChatsParams(
            companyId=company_id,
            limit=limit,
            lastEvaluatedKey=last_evaluated_key,
            withMediaSignedUrl=with_media_signed_url,
            assignedUserIds=assigned_user_ids,
            excludeAssignedUserIds=exclude_assigned_user_ids,
            leadStages=lead_stages,
            chatModes=chat_modes,
            statuses=statuses,
            tagIds=tag_ids,
            ignoreHidden=ignore_hidden,
        )

        # Remove None values and convert to dict with proper aliases
        params = params_data.model_dump(by_alias=True, exclude_none=True)

        params["lastEvaluatedKey"] = json.dumps(params["lastEvaluatedKey"]) if params.get("lastEvaluatedKey") else None
        print(params)
        response = self.request("get", "chats/with-params", params=params)
        return chat_schemas.GetCompanyChatsResponse(**response)

    def get_all_company_chats_with_filters(
        self,
        company_id: str,
        batch_size: int = 50,
        with_media_signed_url: Optional[bool] = None,
        assigned_user_ids: Optional[List[str]] = None,
        exclude_assigned_user_ids: Optional[List[str]] = None,
        lead_stages: Optional[List[str]] = None,
        chat_modes: Optional[List[chat_schemas.ChatMode]] = None,
        statuses: Optional[List[chat_schemas.ChatStatus]] = None,
        tag_ids: Optional[List[str]] = None,
        ignore_hidden: Optional[bool] = None,
    ) -> List[chat_schemas.Chat]:
        """Get all chats for a company with filters, handling pagination automatically."""

        all_chats = []
        last_evaluated_key = None

        while True:
            response = self.get_company_chats_with_filters(
                company_id=company_id,
                limit=batch_size,
                last_evaluated_key=last_evaluated_key,
                with_media_signed_url=with_media_signed_url,
                assigned_user_ids=assigned_user_ids,
                exclude_assigned_user_ids=exclude_assigned_user_ids,
                lead_stages=lead_stages,
                chat_modes=chat_modes,
                statuses=statuses,
                tag_ids=tag_ids,
                ignore_hidden=ignore_hidden,
            )

            all_chats.extend(response.chats)

            # Check if there are more pages
            if not response.last_evaluated_key:
                break

            last_evaluated_key = response.last_evaluated_key

        return all_chats

    def get_chat(self, company_id: str, phone_number: str) -> chat_schemas.Chat:
        """Get a specific chat by company ID and applicant phone number."""
        params = {"companyId": company_id}
        response = self.request("get", f"chats/byEndClientNumber/{phone_number}", params=params)
        return chat_schemas.Chat(**response["chat"])

    def get_chat_with_legal_matter_type(self, company_id: str, phone_number: str) -> chat_schemas.Chat:
        """Get a specific chat by company ID and applicant phone number."""
        chat = self.get_chat(company_id, phone_number)
        if not chat.legal_matter_type:
            predicted_legal_matter_type = "BPC Loas"
            update_fields = chat_schemas.UpdateChatFields(legal_matter_type=predicted_legal_matter_type)
            self.update_chat(company_id, phone_number, update_fields)
            chat.legal_matter_type = predicted_legal_matter_type
        return chat

    def update_chat(
        self,
        company_id: str,
        phone_number: str,
        update_fields: chat_schemas.UpdateChatFields,
        options: Optional[chat_schemas.UpdateChatOptions] = None,
    ) -> chat_schemas.Chat:
        """Update a chat with the provided data."""
        update_chat_data = chat_schemas.UpdateChat(
            companyId=company_id,
            applicantPhoneNumber=phone_number,
            updateFields=update_fields,
            options=options,
        )
        data = update_chat_data.model_dump_json(by_alias=True, exclude_none=True)
        return self.request("patch", "chats/update", data=data)

    def get_messages(
        self,
        company_id: str,
        phone_number: str,
        limit: Optional[int] = None,
        min_timestamp: Optional[Union[int, float]] = None,
        max_timestamp: Optional[Union[int, float]] = None,
        with_media_signed_url: Optional[bool] = False,
        page_token: Optional[str] = None,
        remove_snippets: bool = True,
    ) -> bsp_msg_schemas.GetMessagesResponse:
        """Get messages for a specific chat by company ID and applicant phone number.

        Messages are returned in reverse chronological order, with the most recent messages first
        and older messages later.
        """
        # Convert float timestamps to int using floor for min and ceil for max
        if isinstance(min_timestamp, float):
            min_timestamp = int(min_timestamp * 1000)
        if isinstance(max_timestamp, float):
            max_timestamp = int(max_timestamp * 1000)

        params = bsp_msg_schemas.GetMessagesParams(
            companyId=company_id,
            applicantPhoneNumber=phone_number,
            limit=limit,
            minTimestamp=min_timestamp,
            maxTimestamp=max_timestamp,
            withMediaSignedUrl=with_media_signed_url,
            pageToken=page_token,
        )

        query_params = params.model_dump(by_alias=True, exclude_none=True)
        response = self.request("get", "chats/messages", params=query_params)
        result = bsp_msg_schemas.GetMessagesResponse(**response)

        if result.messages:
            if remove_snippets:
                result.messages = [m for m in result.messages if m.type != "snippet"]
            result.messages = sorted(result.messages, key=lambda m: m.timestamp)

        return result

    def get_all_messages(
        self,
        company_id: str,
        phone_number: str,
        limit: int = 50,
        min_timestamp: Optional[Union[int, float]] = None,
        max_timestamp: Optional[Union[int, float]] = None,
        with_media_signed_url: Optional[bool] = False,
        remove_snippets: bool = True,
    ) -> List[bsp_msg_schemas.Message]:
        """Get all messages for a specific chat by company ID and applicant phone number.

        This method handles pagination automatically and returns all messages in a single list.
        Messages are returned in reverse chronological order, with the most recent messages first
        and older messages later.
        """
        all_messages = []
        page_token = None

        while True:
            messages_response = self.get_messages(
                company_id=company_id,
                phone_number=phone_number,
                limit=limit,
                min_timestamp=min_timestamp,
                max_timestamp=max_timestamp,
                with_media_signed_url=with_media_signed_url,
                page_token=page_token,
                remove_snippets=remove_snippets,
            )

            if messages_response.messages:
                # Since each batch is newest-first, we need to add them to the beginning
                # to maintain the overall newest-first order
                all_messages = messages_response.messages + all_messages

                all_messages, found_reset = filter_messages_after_reset(all_messages)
                if found_reset:
                    logger.debug("Reset sequence found. Returning all messages after reset.")
                    break

                if messages_response.page_token:
                    page_token = messages_response.page_token
                else:
                    break
            else:
                break

        return all_messages

    def get_all_messages_v2(
        self,
        company_id: str,
        phone_number: str,
        limit: int = 50,
        min_timestamp: Optional[Union[int, float]] = None,
        max_timestamp: Optional[Union[int, float]] = None,
        with_media_signed_url: Optional[bool] = False,
        remove_snippets: bool = True,
    ) -> Tuple[List[bsp_msg_schemas.Message], bool]:
        """Get all messages for a chat and check if it was reset with no staff messages.

        Returns a tuple containing:
        - List of messages in chronological order (oldest first)
        - Boolean indicating if the chat was recently reset with no staff messages
        """
        all_messages = []
        page_token = None
        found_reset = False

        while True:
            messages_response = self.get_messages(
                company_id=company_id,
                phone_number=phone_number,
                limit=limit,
                min_timestamp=min_timestamp,
                max_timestamp=max_timestamp,
                with_media_signed_url=with_media_signed_url,
                page_token=page_token,
                remove_snippets=remove_snippets,
            )

            if not messages_response.messages:
                break

            # Add newest messages first to maintain chronological order
            all_messages = messages_response.messages + all_messages

            all_messages, reset_found = filter_messages_after_reset(all_messages)
            found_reset = found_reset or reset_found

            if reset_found:
                logger.debug("Reset sequence found. Returning all messages after reset.")
                break

            if not messages_response.page_token:
                break

            page_token = messages_response.page_token

        # Check if the chat has any lawyer or assistant messages
        has_staff_messages = any(msg.role in ["lawyer", "assistant"] for msg in all_messages)
        recently_reset = found_reset and not has_staff_messages
        if recently_reset:
            logger.info(f"Chat was reset with no lawyer/assistant messages for {phone_number}")

        return all_messages, recently_reset

    def update_case_summary(
        self,
        case_id: str,
        company_id: str,
        applicant_phone_number: str,
        ticket_id: str,
        party_identification: str,
        legal_area: str,
        facts: str,
        documentation_and_evidence: str,
        legal_questions: str,
        recommendations: str,
        conclusion: str,
    ) -> dict:
        """Update the summary of a case."""
        data = {
            "companyId": company_id,
            "applicantPhoneNumber": applicant_phone_number,
            "ticketId": ticket_id,
            "partyIdentification": party_identification,
            "legalArea": legal_area,
            "facts": facts,
            "documentationAndEvidence": documentation_and_evidence,
            "legalQuestions": legal_questions,
            "recommendations": recommendations,
            "conclusion": conclusion,
        }

        return self.request("put", f"cases/{case_id}", data=data)

    def update_chat_lead_stage(
        self,
        company_id: str,
        phone_number: str,
        lead_stage: chat_schemas.LeadStage,
        options: chat_schemas.UpdateChatOptions = chat_schemas.UpdateChatOptions(),
    ):
        """Update the lead stage of a chat."""
        update_lead_stage_data = chat_schemas.UpdateLeadStage(
            companyId=company_id,
            applicantPhoneNumber=phone_number,
            leadStage=lead_stage,
            options=options,
        )
        data_dict = update_lead_stage_data.model_dump(by_alias=True, exclude_none=True)
        data = json.dumps(data_dict, ensure_ascii=True)
        response = self.request("patch", "chats/lead-stage", data=data)
        return response

    def post_message(
        self,
        company_id: str,
        user_id: str,
        phone_number: str,
        text: str = "",
        media_type: Optional[bsp_msg_schemas.MediaType] = None,
        media_location: Optional[Union[bsp_msg_schemas.MediaLocation, bsp_msg_schemas.MediaDocument]] = None,
        reply_to_message_id: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Send a WhatsApp message (text or media).

        Args:
            company_id: ID of the company
            user_id: ID of the user sending the message
            phone_number: Phone number of the recipient
            text: Text message to send
            media_type: Optional type of media (image, audio, video, document)
            media_location: Optional location or document ID of the media
            reply_to_message_id: Optional ID of the message to reply to
            request_id: Optional request identifier

        Returns:
            API response containing the sent message details
        """
        if media_type and media_location:
            # Media message
            message_content = bsp_msg_schemas.MediaMessageContent(
                type=media_type, body=text, media=media_location, reply_to_message_id=reply_to_message_id
            )
        else:
            # Text-only message
            message_content = bsp_msg_schemas.TextMessageContent(type="text", body=text, reply_to_message_id=reply_to_message_id)

        message_data = bsp_msg_schemas.PostMessage(
            company_id=company_id, user_id=user_id, applicant_phone_number=phone_number, message=message_content, request_id=request_id
        )

        data = message_data.model_dump(by_alias=True, exclude_none=True)
        response = self.request("post", "chats/messages", data=json.dumps(data))

        message_type = "media" if media_type else "text"
        logger.info(f"Sent {message_type} message to {phone_number}")
        return response

    def simulate_requester_message(
        self,
        company_id: str,
        phone_number: str,
        text: str = "",
        media_type: Optional[bsp_msg_schemas.MediaType] = None,
        media_document_id: Optional[str] = None,
        reply_to_message_id: Optional[str] = None,
        is_forwarded: Optional[bool] = None,
        start_ai: Optional[bool] = False,
    ) -> Dict[str, Any]:
        """Simulate a requester (user) message in WhatsApp.

        Args:
            company_id: ID of the company
            phone_number: Phone number of the requester
            text: Text message content
            media_type: Optional type of media (image, audio, video, document)
            media_document_id: Optional document ID for media
            reply_to_message_id: Optional ID of the message to reply to
            is_forwarded: Whether the message is forwarded
            start_ai: Whether to start AI conversation after message (default: False)

        Returns:
            API response containing the sent message details
        """
        if media_type and media_document_id:
            # Media message
            message_content = bsp_msg_schemas.SimulateRequesterMediaMessage(
                type=media_type,
                body=text if text else None,
                is_forwarded=is_forwarded,
                reply_to_message_id=reply_to_message_id,
                media=bsp_msg_schemas.MediaDocument(document_id=media_document_id),
            )
        else:
            # Text-only message
            message_content = bsp_msg_schemas.SimulateRequesterTextMessage(
                type="text", body=text, is_forwarded=is_forwarded, reply_to_message_id=reply_to_message_id
            )

        message_data = bsp_msg_schemas.SimulateRequesterMessage(
            company_id=company_id,
            applicant_phone_number=phone_number,
            message=message_content,
            start_ai=start_ai,
        )

        data = message_data.model_dump(by_alias=True, exclude_none=True)
        response = self.request("post", "chats/simulate-requester-message", data=json.dumps(data))

        message_type = "media" if media_type else "text"
        logger.info(f"Simulated {message_type} requester message from {phone_number} (start_ai={start_ai})")
        return response


def filter_messages_after_reset(all_messages: List[bsp_msg_schemas.Message]) -> Tuple[List[bsp_msg_schemas.Message], bool]:
    """Filter messages after the latest 'reset'/'Chat resetado' sequence."""
    for i in range(len(all_messages) - 2, -1, -1):
        current_message = all_messages[i]
        next_message = all_messages[i + 1] if i + 1 < len(all_messages) else None

        is_reset_sequence = next_message is not None and current_message.body.lower() == "reset" and "chat resetado" in next_message.body.lower()

        if is_reset_sequence:
            reset_index = i + 1
            filtered_messages = all_messages[reset_index + 1 :]
            logger.debug(f"Reset sequence found. Filtered out {reset_index + 1} messages, returning {len(filtered_messages)} messages after reset.")
            return filtered_messages, True

    logger.info("No reset sequence found. Returning all messages.")
    return all_messages, False
