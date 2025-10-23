import re
from datetime import datetime, timedelta
from textwrap import dedent
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from lexter_copilot.agents.communication.laas_whatsapp_internal.reset_claim import reset_claim
from lexter_copilot.external_services.clients import laas_client, laas_documents_pipeline_client
from lexter_copilot.external_services.laas_core.schemas.conversations import MediaMessage
from lexter_copilot.external_services.laas_core.schemas.conversations import Message as LaasMessage
from lexter_copilot.external_services.laas_core.schemas.conversations import MessageType, SenderType
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class MessageFormatConfig(BaseModel):
    """Configuration for message formatting options"""

    include_conversation_insights: bool = False  # Include AI-generated conversation insights
    include_time_dividers: bool = True  # Add visual dividers between messages with large time gaps
    time_divider_threshold_seconds: int = 3 * 3600  # Minimum time gap (seconds) to show divider (default: 3 hours)
    include_timestamps: bool = True  # Show message timestamps
    include_full_document_content: bool = True  # Include complete document content in messages
    include_message_types: bool = True  # Include message types in messages


class MessageGroupDetail(BaseModel):
    """Details for a single message group in consecutive message analysis"""

    message_count: int
    start_time: datetime
    end_time: datetime
    duration_minutes: float


class ConsecutiveMessageGroupsAnalysis(BaseModel):
    """Analysis result for consecutive message groups"""

    side: str = "unknown"  # "user", "office", or "unknown"
    total_messages: int = 0
    total_groups: int = 0
    groups: List[MessageGroupDetail] = []
    first_message_time: Optional[datetime] = None
    last_message_time: Optional[datetime] = None
    total_duration_minutes: float = 0.0
    message_density: float = 0.0
    is_high_frequency: bool = False
    severity_score: float = 0.0


class LaasMessagesMemoryPiece(BaseMemoryPiece):
    key: MemoryKey = MemoryKey.LAAS_MESSAGES
    partner_id: str
    claim_id: str
    _laas_messages: Optional[List[LaasMessage]] = None
    _last_user_msg_id: Optional[str] = None
    _media_docs_texts_map: Optional[Dict[str, str]] = None
    _doc_id_map: Optional[Dict[str, str]] = None
    _format_config: MessageFormatConfig = MessageFormatConfig()

    def update_format_config(self, **kwargs) -> None:
        """Update format configuration with new values"""
        self._format_config = self._format_config.model_copy(update=kwargs)

    @property
    def laas_messages(self) -> List[LaasMessage]:
        """Get laas messages, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._laas_messages if self._laas_messages is not None else []

    @property
    def assistant_messages(self) -> List[LaasMessage]:
        """Get assistant messages from laas messages"""
        if not self._is_loaded:
            self.load()
        return [msg for msg in self.laas_messages if msg.role == "assistant"]

    @property
    def last_user_msg_id(self) -> Optional[str]:
        """Get last user message ID, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._last_user_msg_id

    @property
    def media_docs_texts_map(self) -> Dict[str, str]:
        """Get media documents texts map, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._media_docs_texts_map if self._media_docs_texts_map is not None else {}

    @property
    def doc_id_map(self) -> Dict[str, str]:
        """Get document ID map, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._doc_id_map if self._doc_id_map is not None else {}

    @property
    def last_user_message(self) -> Optional[LaasMessage]:
        """Get the last user message from claim history"""
        if not self._is_loaded:
            self.load()
        return next((msg for msg in reversed(self.laas_messages) if msg.role == "user"), None)

    @property
    def last_message(self) -> Optional[LaasMessage]:
        """Get the last message from claim history"""
        if not self._is_loaded:
            self.load()
        return self.laas_messages[-1] if self.laas_messages else None

    @property
    def last_message_role(self) -> Optional[str]:
        """Get the role of the last message sender"""
        last_msg = self.last_message
        return last_msg.role if last_msg else None

    @property
    def is_reinforcement_message(self) -> bool:
        """Check if we're about to send a reinforcement message (last message wasn't from user)"""
        last_role = self.last_message_role
        return last_role in ["assistant", "lawyer"] if last_role else False

    @property
    def time_since_last_message(self) -> Optional[timedelta]:
        """Get time elapsed since the last message"""
        last_msg = self.last_message
        if not last_msg:
            return None

        current_time = datetime.now(last_msg.datetime_obj.tzinfo)
        return current_time - last_msg.datetime_obj

    @property
    def time_since_last_user_message(self) -> Optional[timedelta]:
        """Get time elapsed since the last user message"""
        if not self._is_loaded:
            self.load()

        last_user_msg = next((msg for msg in reversed(self.laas_messages) if msg.role == "user"), None)
        if not last_user_msg:
            return None

        current_time = datetime.now(last_user_msg.datetime_obj.tzinfo)
        return current_time - last_user_msg.datetime_obj

    @property
    def conversation_summary(self) -> Dict[str, Any]:
        """Get structured summary of conversation state"""
        if not self._is_loaded:
            self.load()

        total_messages = len(self.laas_messages)
        user_messages = len([msg for msg in self.laas_messages if msg.role == "user"])
        assistant_messages = len([msg for msg in self.laas_messages if msg.role == "assistant"])
        lawyer_messages = len([msg for msg in self.laas_messages if msg.role == "lawyer"])

        time_since_last = self.time_since_last_message
        time_since_last_user = self.time_since_last_user_message

        return {
            "total_messages": total_messages,
            "user_messages": user_messages,
            "assistant_messages": assistant_messages,
            "lawyer_messages": lawyer_messages,
            "last_message_role": self.last_message_role,
            "is_reinforcement": self.is_reinforcement_message,
            "time_since_last_message_minutes": int(time_since_last.total_seconds() / 60) if time_since_last else None,
            "time_since_last_user_message_minutes": int(time_since_last_user.total_seconds() / 60) if time_since_last_user else None,
            "last_message_timestamp": self.last_message.timestamp_str if self.last_message else None,
            "last_consecutive_message_side": self.last_consecutive_message_side,
            "last_consecutive_message_count": self.last_consecutive_message_count,
        }

    @property
    def last_user_messages(self) -> List[LaasMessage]:
        """
        Get all consecutive last messages from USER before a message from another role.
        Returns a list of messages in chronological order.
        """
        if not self._is_loaded:
            self.load()
        last_user_messages_ = []
        found_first_user = False
        for msg in reversed(self.laas_messages):
            if msg.role == "user":
                last_user_messages_.append(msg)
                found_first_user = True
            elif found_first_user:
                break
            else:
                continue
        return list(reversed(last_user_messages_))

    @property
    def last_consecutive_messages_by_side(self) -> List[LaasMessage]:
        """
        Get all consecutive last messages from the same "side" (user vs office).
        Office aggregates both "assistant" and "lawyer" roles.
        Returns a list of messages in chronological order from whoever sent the last messages.

        Examples:
        - If last 3 messages were from user: returns those 3 user messages
        - If last 2 messages were from assistant: returns those 2 assistant messages
        - If last message was from lawyer and previous from assistant: returns both (office side)
        """
        if not self._is_loaded:
            self.load()

        if not self.laas_messages:
            return []

        def get_side(role: str) -> str:
            return "office" if role in {"assistant", "lawyer"} else "user"

        last_consecutive_msgs = []
        last_msg_side = None

        for msg in reversed(self.laas_messages):
            current_msg_side = get_side(msg.role)
            if last_msg_side is None:
                last_msg_side = current_msg_side
                last_consecutive_msgs.append(msg)
            elif current_msg_side == last_msg_side:
                last_consecutive_msgs.append(msg)
            else:
                break

        return list(reversed(last_consecutive_msgs))

    @property
    def last_consecutive_message_side(self) -> str:
        """
        Get the side ("user" or "office") that sent the last consecutive messages.
        Returns "user" if last messages were from user, "office" if from assistant/lawyer.
        """
        messages = self.last_consecutive_messages_by_side
        if not messages:
            return "unknown"

        return "user" if messages[0].role == "user" else "office"

    @property
    def last_consecutive_message_count(self) -> int:
        """
        Get the count of consecutive messages from the last sender side.
        """
        return len(self.last_consecutive_messages_by_side)

    def _calculate_severity_score(self, side: str, total_messages: int, groups: List[MessageGroupDetail], message_density: float) -> float:
        """
        Calculate severity score for consecutive message analysis.

        Severity calculation logic:
        1. If last message was from user -> severity = 0
        2. If last message was from office -> apply penalties:
           - Message groups penalty (max 70%): 15 points per group + density bonus
           - Old conversation penalty: +5 points per week if last user msg > 1 week old (max 15)
           - Excess messages penalty: +3 points per message beyond 3 messages
        Total cap: 100 points

        Args:
            side: Which side sent the messages ("user" or "office")
            total_messages: Total number of consecutive messages
            groups: List of message group details
            message_density: Messages per minute density

        Returns:
            Calculated severity score (0-100)
        """
        # Rule 1: If last message was from user, severity can be 0
        if side == "user":
            return 0.0

        # Last message was not from user (office side), apply penalties
        severity_score = 0.0
        max_severity = 100.0

        # Rule 2: Penalty for message groups (max 70% of total score)
        if total_messages >= 3:
            group_penalty_max = 70.0
            # Apply penalty for each group (burst behavior indicator)
            # More groups = worse (shows multiple separate bursts)
            groups_penalty = min(len(groups) * 15.0, group_penalty_max)
            severity_score += groups_penalty

            # Additional penalty for high message density within groups
            if message_density > 1.0:  # More than 1 message per minute
                density_penalty = min(message_density * 5.0, 20.0)
                severity_score += density_penalty

        # Rule 3: Penalty if last user message is more than 1 week old
        time_since_user = self.time_since_last_user_message
        if time_since_user and time_since_user.total_seconds() > (7 * 24 * 3600):  # 1 week
            weeks_old = time_since_user.total_seconds() / (7 * 24 * 3600)
            # Cap penalty at 15 points for very old conversations
            old_conversation_penalty = min(weeks_old * 5.0, 15.0)
            severity_score += old_conversation_penalty

        # Rule 4: Penalty if count of non-user messages exceeds 4 or more
        if total_messages >= 4:
            excess_messages = total_messages - 3  # Start penalty from 4th message
            message_count_penalty = excess_messages * 3.0  # 3 points per excess message
            severity_score += message_count_penalty

        # Cap total severity at maximum
        return round(min(severity_score, max_severity), 1)

    def get_consecutive_message_groups_analysis(self, group_threshold_minutes: int = 5) -> ConsecutiveMessageGroupsAnalysis:
        """
        Analyze consecutive messages by grouping them based on time intervals.

        This helps distinguish between:
        - High-frequency bursts (e.g., 6 messages in 2 minutes)
        - Normal conversation flow (e.g., 6 messages over 6 days)

        Args:
            group_threshold_minutes: Maximum time gap (minutes) between messages to be in same group

        Returns:
            ConsecutiveMessageGroupsAnalysis with analysis including:
            - side: which side sent the messages ("user" or "office")
            - total_messages: total consecutive messages
            - total_groups: number of distinct time-based groups
            - groups: list of group details (count, timespan, duration)
            - total_duration_minutes: time from first to last message
            - message_density: messages per minute over total duration
            - is_high_frequency: whether this represents rapid messaging (density > 1 msg/min)
            - severity_score: calculated severity (higher = more problematic)
        """
        consecutive_messages = self.last_consecutive_messages_by_side

        if not consecutive_messages:
            return ConsecutiveMessageGroupsAnalysis()

        # Basic info
        side = "user" if consecutive_messages[0].role == "user" else "office"
        total_messages = len(consecutive_messages)

        # Group messages by time proximity
        groups = []
        current_group = [consecutive_messages[0]]

        for msg in consecutive_messages[1:]:
            time_diff = msg.datetime_obj - current_group[-1].datetime_obj
            time_diff_minutes = time_diff.total_seconds() / 60

            if time_diff_minutes <= group_threshold_minutes:
                # Add to current group
                current_group.append(msg)
            else:
                # Start new group
                groups.append(current_group)
                current_group = [msg]

        # Add the last group
        if current_group:
            groups.append(current_group)

        # Analyze each group
        group_details = []
        for group in groups:
            start_time = group[0].datetime_obj
            end_time = group[-1].datetime_obj
            duration = (end_time - start_time).total_seconds() / 60

            group_details.append(
                MessageGroupDetail(
                    message_count=len(group),
                    start_time=start_time,
                    end_time=end_time,
                    duration_minutes=round(duration, 2),
                )
            )

        # Calculate overall metrics
        first_message_time = consecutive_messages[0].datetime_obj
        last_message_time = consecutive_messages[-1].datetime_obj
        total_duration_minutes = (last_message_time - first_message_time).total_seconds() / 60

        # Calculate message density (messages per minute)
        message_density = total_messages / max(total_duration_minutes, 1)  # Avoid division by zero

        # Determine if this is high-frequency messaging
        is_high_frequency = message_density > 1.0  # More than 1 message per minute

        # Calculate severity score
        severity_score = self._calculate_severity_score(side=side, total_messages=total_messages, groups=groups, message_density=message_density)

        return ConsecutiveMessageGroupsAnalysis(
            side=side,
            total_messages=total_messages,
            total_groups=len(groups),
            groups=group_details,
            first_message_time=first_message_time,
            last_message_time=last_message_time,
            total_duration_minutes=round(total_duration_minutes, 2),
            message_density=round(message_density, 3),
            is_high_frequency=is_high_frequency,
            severity_score=severity_score,
        )

    def get_consecutive_message_groups_summary(self, group_threshold_minutes: int = 5) -> str:
        """
        Get a formatted text summary of consecutive message groups analysis.
        Useful for logging or quick readability.

        Args:
            group_threshold_minutes: Maximum time gap (minutes) between messages to be in same group

        Returns:
            Formatted string with analysis summary
        """
        analysis = self.get_consecutive_message_groups_analysis(group_threshold_minutes)

        if analysis.total_messages == 0:
            return "Nenhuma mensagem consecutiva encontrada"

        # Format duration
        duration = analysis.total_duration_minutes
        if duration < 60:
            duration_str = f"{duration:.1f} minutos"
        elif duration < 1440:  # less than 24 hours
            hours = duration / 60
            duration_str = f"{hours:.1f} horas"
        else:
            days = duration / 1440
            duration_str = f"{days:.1f} dias"

        # Build summary
        side_emoji = "📱" if analysis.side == "user" else "🏢"
        side_name = "USUÁRIO" if analysis.side == "user" else "ESCRITÓRIO"

        summary = f"{side_emoji} {side_name}: {analysis.total_messages} mensagens em {analysis.total_groups} grupo(s) | "
        summary += f"Duração: {duration_str} | Densidade: {analysis.message_density:.1f} msgs/min"

        # Add frequency warning
        if analysis.is_high_frequency:
            summary += " | 🚨 ALTA FREQUÊNCIA"

        # Add severity level
        severity = analysis.severity_score
        if severity >= 30:
            summary += f" | 🔴 SEVERIDADE ALTA ({severity})"
        elif severity >= 15:
            summary += f" | 🟡 SEVERIDADE MODERADA ({severity})"
        elif severity >= 5:
            summary += f" | 🟢 SEVERIDADE BAIXA ({severity})"

        return summary

    @property
    def last_user_messages_with_media(self) -> List[MediaMessage]:
        """
        Get a list of image messages from the last consecutive user messages (most recent first).
        Returns list of messages with type IMAGE, or None if none found.
        """
        if not self._is_loaded:
            self.load()
        image_msgs = [msg for msg in self.last_user_messages if msg.type == MessageType.IMAGE]
        image_msgs = [MediaMessage.model_validate(msg.model_dump()) for msg in image_msgs]
        return image_msgs

    def _get_document_text_for_message(self, msg: LaasMessage) -> str:
        """Get document text from pipeline for a message if available"""
        if not msg.media or not msg.media.document_id:
            return ""

        doc_id = msg.media.document_id
        return self.media_docs_texts_map.get(doc_id, "")

    def _replace_doc_ids_with_readable_codes(self, text: str) -> str:
        """Replace document IDs with readable DDD codes in text"""
        if not self.doc_id_map:
            return text

        for doc_id, ddd_id in self.doc_id_map.items():
            text = text.replace(doc_id, ddd_id)
        return text

    def _get_message_content(
        self,
        msg: LaasMessage,
        include_full_document_content: bool = True,
    ) -> str:
        """Extracts content from a LaasMessage, handling various types and roles."""
        # Get content based on message type
        if msg.type.value == "AUDIO":
            content = self._format_audio_content(msg)
        elif msg.type.value == "IMAGE":
            content = self._format_image_content(msg)
        elif msg.type.value == "DOCUMENT":
            content = self._format_document_content(msg, include_full_document_content)
        else:
            content = msg.body or ""

        # Remove assistant name prefix if present
        if msg.role == "assistant" and isinstance(content, str):
            content = self._remove_assistant_message_prefix(content)

        # Replace document IDs with readable DDD codes
        content = self._replace_doc_ids_with_readable_codes(content)

        return content

    def get_formatted_chat_history(self, last_n_messages: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Format laas messages into chat history format compatible with the agent system.
        Returns a list of dicts with 'role', 'type', and 'content' keys.

        Args:
            last_n_messages: Limit to last N messages
        """
        if not self._is_loaded:
            self.load()

        if not self.laas_messages:
            return []

        # Get formatted messages using class configuration
        formatted_msgs = self.prepare_formatted_msgs(self.laas_messages, last_n_messages=last_n_messages)

        # Transform to LLM format
        msgs_dicts = []

        # Add conversation insights as first developer message if requested
        if self._format_config.include_conversation_insights:
            insights_content = self._format_conversation_insights()
            msgs_dicts.append({"role": "developer", "type": "conversation_insights", "content": insights_content})

        # Add formatted messages
        for msg_dict in formatted_msgs:
            msgs_dicts.append({"role": msg_dict["role"], "type": msg_dict["type"], "content": msg_dict["content"]})

        return msgs_dicts

    def prepare_formatted_msgs(
        self,
        laas_messages: List[LaasMessage],
        last_n_messages: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Prepare formatted messages with time dividers and content processing.
        Returns a list of dictionaries that can be used by both get_info and get_formatted_chat_history.

        Each dictionary contains:
        - role: LLM-compatible role ("developer" for time dividers, standard roles for actual messages)
        - type: message type
        - content: processed message content
        - timestamp_str: formatted timestamp (for actual messages, if include_timestamps=True)
        - original_msg: reference to original LaasMessage (for actual messages)

        Args:
            laas_messages: List of LaasMessage objects to format
            last_n_messages: Limit to last N messages
        """
        if not laas_messages:
            return []

        formatted_msgs = []
        prev_message = None
        messages = laas_messages[-last_n_messages:] if last_n_messages else laas_messages

        # Add indicator of previous messages if truncated
        if last_n_messages and len(laas_messages) > last_n_messages:
            skipped_count = len(laas_messages) - last_n_messages
            formatted_msgs.append({"role": "developer", "content": f"... {skipped_count} mensagens anteriores ...", "type": "history_truncation"})

        # assistant_messages_with_audio = [msg for msg in messages if msg.type == MessageType.AUDIO and msg.role == "assistant"]
        # msg = assistant_messages_with_audio[0]

        for msg in messages:
            # Insert time gap divider if needed and enabled
            if self._format_config.include_time_dividers and prev_message:
                time_diff = msg.datetime_obj - prev_message.datetime_obj
                time_divider = self._format_time_difference(time_diff)
                if time_divider:
                    formatted_msgs.append({"role": "developer", "content": time_divider, "type": "time_divider"})

            # Get content based on message type with document content control
            content = self._get_message_content(msg, include_full_document_content=self._format_config.include_full_document_content)

            # Add forwarded indicator if present
            if msg.is_forwarded:
                content += "\nA mensagem anterior foi encaminhada pelo cliente."

            # Map SenderType to LLM-compatible role
            llm_role = map_sender_type_to_llm_role(msg.sender)

            msg_dict = {
                "role": llm_role,
                "type": msg.type.value,
                "content": content,
                "original_msg": msg,  # Keep reference for any additional processing
            }

            # Add timestamp if requested
            if self._format_config.include_timestamps:
                msg_dict["timestamp_str"] = msg.timestamp_str

            formatted_msgs.append(msg_dict)
            prev_message = msg

        return formatted_msgs

    def get_info(self, last_n_messages: Optional[int] = 50) -> str:
        """
        Format claim history using pre-loaded data with class configuration.

        Args:
            last_n_messages: Limit to last N messages
        """
        if not self.laas_messages:
            self._log.warning("No claim history found")
            return "HISTÓRICO DA CONVERSA: Nenhuma mensagem"

        # Get formatted messages using class configuration
        formatted_msgs = self.prepare_formatted_msgs(laas_messages=self.laas_messages, last_n_messages=last_n_messages)

        # Transform to string format
        formatted_msgs_strs = []

        # Add conversation insights at the beginning if requested
        if self._format_config.include_conversation_insights:
            insights_str = self._format_conversation_insights()
            formatted_msgs_strs.append(insights_str)

        for msg_dict in formatted_msgs:
            if msg_dict["role"] == "developer":
                formatted_msgs_strs.append(msg_dict["content"])
            else:
                # Format message as string with optional timestamp, type and role
                timestamp_part = f"[{msg_dict['timestamp_str']}]" if self._format_config.include_timestamps and "timestamp_str" in msg_dict else ""
                type_part = f"[TYPE:{msg_dict['type'].upper()}]" if self._format_config.include_message_types and "type" in msg_dict else ""
                msg_str = f"> {timestamp_part} {type_part} {msg_dict['role'].upper()}: {self._flatten_multiline_text(msg_dict['content'])}"

                # Replace document IDs with readable codes
                if self.doc_id_map:
                    msg_str = self._replace_doc_ids_with_readable_codes(msg_str)

                formatted_msgs_strs.append(msg_str)

        formatted_msgs_str = "\n".join(formatted_msgs_strs)

        # Return formatted claim history
        info = dedent(
            f"""
HISTORICO DA CONVERSA:
```
{formatted_msgs_str}
```
"""
        ).strip()
        return info

    @staticmethod
    def _format_time_minutes(minutes: Optional[int]) -> str:
        """Format time in minutes into a human-readable string"""
        if minutes is None:
            return "desconhecido"
        elif minutes < 60:
            return f"{minutes} minutos"
        elif minutes < 1440:  # less than 24 hours
            hours = minutes // 60
            remaining_minutes = minutes % 60
            if remaining_minutes == 0:
                return f"{hours}h"
            else:
                return f"{hours}h{remaining_minutes}m"
        else:  # 24 hours or more
            days = minutes // 1440
            remaining_hours = (minutes % 1440) // 60
            if remaining_hours == 0:
                return f"{days} dia{'s' if days > 1 else ''}"
            else:
                return f"{days} dia{'s' if days > 1 else ''} e {remaining_hours}h"

    def _get_message_statistics_insights(self, summary: Dict[str, Any]) -> List[str]:
        """Generate insights about message statistics"""
        insights = []
        insights.append(f"Total de mensagens: {summary['total_messages']}")
        insights.append(f"Usuário: {summary['user_messages']}, Assistente: {summary['assistant_messages']}, Advogado: {summary['lawyer_messages']}")
        return insights

    def _get_last_message_insights(self, summary: Dict[str, Any]) -> List[str]:
        """Generate insights about the last message"""
        insights = []
        last_role = summary.get("last_message_role")

        if not last_role:
            return insights

        role_translation = {"user": "usuário", "assistant": "assistente", "lawyer": "advogado", "system": "sistema"}
        translated_role = role_translation.get(last_role, last_role)
        time_since_last = summary.get("time_since_last_message_minutes")

        insights.append(f"Última mensagem: {translated_role} (há {self._format_time_minutes(time_since_last)})")

        if summary.get("is_reinforcement"):
            insights.append("⚠️ MENSAGEM DE REFORÇO: Última mensagem não foi do usuário")

        return insights

    def _get_user_timing_insights(self, summary: Dict[str, Any]) -> List[str]:
        """Generate insights about user message timing and inconvenience level"""
        insights = []
        time_since_user = summary.get("time_since_last_user_message_minutes")
        last_role = summary.get("last_message_role")

        if time_since_user is None or last_role == "user":
            return insights

        insights.append(f"Última mensagem do usuário: há {self._format_time_minutes(time_since_user)}")

        # Add inconvenience level assessment
        inconvenience_insight = self._assess_inconvenience_level(time_since_user)
        if inconvenience_insight:
            insights.append(inconvenience_insight)

        return insights

    def _assess_inconvenience_level(self, time_since_user: int) -> str:
        """Assess inconvenience level based on time since last user message"""
        if time_since_user < 60:
            return "📈 NÍVEL DE INCONVENIÊNCIA: Baixo (conversa ativa)"
        elif time_since_user < 240:  # 4 hours
            return "📊 NÍVEL DE INCONVENIÊNCIA: Moderado"
        elif time_since_user < 1440:  # 24 hours
            return "📉 NÍVEL DE INCONVENIÊNCIA: Alto (pode estar ocupado)"
        else:
            return "🔴 NÍVEL DE INCONVENIÊNCIA: Muito alto (conversação parada)"

    def _get_consecutive_message_insights(self, summary: Dict[str, Any]) -> List[str]:
        """Generate insights about consecutive message patterns"""
        insights = []
        consecutive_side = summary.get("last_consecutive_message_side")
        consecutive_count = summary.get("last_consecutive_message_count", 0)

        if not consecutive_side or consecutive_count <= 1:
            return insights

        # Get detailed groups analysis
        groups_analysis = self.get_consecutive_message_groups_analysis()

        if consecutive_side == "user":
            insights.append(f"📱 USUÁRIO enviou {consecutive_count} mensagens consecutivas")
        elif consecutive_side == "office":
            insights.append(f"🏢 ESCRITÓRIO enviou {consecutive_count} mensagens consecutivas")
            if consecutive_count >= 3:
                insights.append("⚠️ ATENÇÃO: Múltiplas mensagens consecutivas do escritório - considerar aguardar resposta")

        # Add groups analysis insights
        if groups_analysis.total_messages >= 3:
            total_groups = groups_analysis.total_groups
            duration = groups_analysis.total_duration_minutes
            density = groups_analysis.message_density
            severity = groups_analysis.severity_score

            # Format duration for readability
            if duration < 60:
                duration_str = f"{duration:.1f} minutos"
            elif duration < 1440:  # less than 24 hours
                hours = duration / 60
                duration_str = f"{hours:.1f} horas"
            else:
                days = duration / 1440
                duration_str = f"{days:.1f} dias"

            insights.append(f"📊 ANÁLISE TEMPORAL: {total_groups} grupo{'s' if total_groups > 1 else ''} em {duration_str}")

            if groups_analysis.is_high_frequency:
                insights.append(f"🚨 ALTA FREQUÊNCIA: {density:.1f} mensagens/minuto (densidade alta)")
            else:
                insights.append(f"📈 DENSIDADE: {density:.1f} mensagens/minuto")

            # Add severity assessment
            if severity >= 30:
                insights.append(f"🔴 SEVERIDADE ALTA ({severity}): Possível comportamento problemático")
            elif severity >= 15:
                insights.append(f"🟡 SEVERIDADE MODERADA ({severity}): Atenção recomendada")
            elif severity >= 5:
                insights.append(f"🟢 SEVERIDADE BAIXA ({severity}): Comportamento normal")

        return insights

    def _format_conversation_insights(self) -> str:
        """Format conversation insights into a readable string"""
        summary = self.conversation_summary

        # Collect all insights from different categories
        insights = []
        insights.extend(self._get_message_statistics_insights(summary))
        insights.extend(self._get_last_message_insights(summary))
        insights.extend(self._get_user_timing_insights(summary))
        insights.extend(self._get_consecutive_message_insights(summary))

        insights_str = "ANÁLISE DA CONVERSA:\n" + "\n".join([f"• {insight}" for insight in insights])
        return insights_str

    def get_conversation_insights_only(self) -> str:
        """Get only the conversation insights without the full claim history"""
        if not self.laas_messages:
            return "ANÁLISE DA CONVERSA: Nenhuma mensagem encontrada"

        return self._format_conversation_insights()

    def _format_time_difference(self, time_diff: timedelta) -> Optional[str]:
        """Formats time difference between two messages into readable string if significant."""
        if time_diff.total_seconds() <= self._format_config.time_divider_threshold_seconds:
            return None

        days = time_diff.days
        hours = int(time_diff.seconds / 3600)
        minutes = int((time_diff.seconds % 3600) / 60)
        seconds = time_diff.seconds % 60

        if days > 0:
            time_divider = f"INTERVALO DE {days} {'DIA' if days == 1 else 'DIAS'}"
        elif hours > 0:
            time_divider = f"INTERVALO DE {hours} {'HORA' if hours == 1 else 'HORAS'}"
        elif minutes > 0:
            time_divider = f"INTERVALO DE {minutes} {'MINUTO' if minutes == 1 else 'MINUTOS'}"
        else:
            time_divider = f"INTERVALO DE {seconds} {'SEGUNDO' if seconds == 1 else 'SEGUNDOS'}"

        return f">>> {time_divider} <<<"

    @staticmethod
    def _flatten_multiline_text(text: Any, sep: str = " | ") -> str:
        """Convert multiline text to a single line by joining all lines with separator."""
        # Convert to string first to handle various input types
        if not text:
            return ""

        if not isinstance(text, str):
            text = str(text)

        # Only try splitlines() on string objects
        return sep.join([line.strip() for line in text.splitlines() if line.strip()]).strip()

    @staticmethod
    def _remove_assistant_message_prefix(message: str) -> str:
        """Remove the assistant name prefix from a message."""
        pattern = r"^\*[^*]+\*\n\n"
        return re.sub(pattern, "", message)

    @staticmethod
    def _get_time_difference(current_message: LaasMessage, previous_message: LaasMessage) -> str:
        """Calculate time difference between two LAAS Core messages."""
        time_diff = current_message.datetime_obj - previous_message.datetime_obj
        seconds = time_diff.total_seconds()
        minutes = seconds / 60

        if seconds < 60:
            return f" (+{int(seconds)}s)"
        elif minutes < 60:
            return f" (+{int(minutes)}m)"
        else:
            hours = int(minutes / 60)
            remaining_minutes = int(minutes % 60)
            if remaining_minutes > 0:
                return f" (+{hours}h{remaining_minutes}m)"
            else:
                return f" (+{hours}h)"

    def _prepare_message_str(
        self,
        msg: LaasMessage,
        prev_msg: Optional[LaasMessage] = None,
        include_time: bool = True,
        include_time_diff: bool = True,
    ) -> str:
        """Format a LAAS Core message into a string representation based on its type."""
        # Get content based on message type using class configuration
        content = self._get_message_content(msg, include_full_document_content=self._format_config.include_full_document_content)

        # Add forwarded indicator if present
        if msg.is_forwarded:
            content += "\nA mensagem anterior foi encaminhada pelo cliente."

        # Format time information if needed
        time_info = ""
        if include_time:
            time_diff_str = ""
            if include_time_diff and prev_msg:
                time_diff_str = self._get_time_difference(msg, prev_msg)

            time_info = f"[{msg.timestamp_str}]{time_diff_str}"

        # Construct the final message string
        prefix = f"> {time_info} " if time_info else "> "
        return f"{prefix}[{msg.role}] {self._flatten_multiline_text(content)}".strip()

    def _format_audio_content(self, msg: LaasMessage) -> str:
        """Format audio message content with transcription"""
        # Get transcription
        transcription_ = msg.transcription or ""
        document_text = self._get_document_text_for_message(msg)
        transcription = document_text or transcription_

        body = msg.body or ""

        # Add document ID to audio label if available
        doc_id_part = ""
        if msg.media and msg.media.document_id:
            doc_id_part = f" ({msg.media.document_id})"

        # If the body is different from the transcription, return the body with the transcription
        if body != transcription:
            audio_content = f"Texto enviado junto com o áudio: {body} -Áudio{doc_id_part}- {transcription}"
        else:
            # For assistant messages, body and transcription are typically identical or the transcription is empty
            audio_content = f"-Áudio{doc_id_part}- {body}"
        return audio_content

    def _format_image_content(self, msg: LaasMessage) -> str:
        """Format image message content with media description"""
        body = msg.body or ""
        media_info = ""

        # Get document text from pipeline if available
        document_text = self._get_document_text_for_message(msg)
        if document_text:
            # Format document text for images
            document_text = document_text.replace("<page", "<Descrição da imagem")
            document_text = document_text.replace("</page>", "</Fim da Descrição da imagem>")
            media_info = f"\\n\\n{document_text}"

        # Add document ID to image label if available
        doc_id_part = ""
        if msg.media and msg.media.document_id:
            doc_id_part = f" ({msg.media.document_id})"

        if not body:
            return f"-Imagem{doc_id_part}-{media_info}"
        return f"Texto enviado junto com a imagem: {body} -Imagem{doc_id_part}-{media_info}"

    def _format_document_content(self, msg: LaasMessage, include_full_document_content: bool = True) -> str:
        """Format document message content with document text if available"""
        body = msg.body or ""
        media_name = msg.media.file_name if msg.media else ""

        # Add document ID to document label if available
        doc_id_part = ""
        if msg.media and msg.media.document_id:
            doc_id_part = f" ({msg.media.document_id})"

        if not include_full_document_content:
            return f"{body}-Documento{doc_id_part}-"

        # Include document text from pipeline if available
        document_text = self._get_document_text_for_message(msg)

        if document_text:
            return f"{body}-Documento{doc_id_part}- {media_name}\n\n{document_text}"
        else:
            return f"{body}-Documento{doc_id_part}- {media_name}"

    def load(self, overwrite: bool = False) -> None:
        """Load claim history and related media document data if not already loaded"""
        if self._is_loaded and not overwrite:
            self._log.info("Already loaded, skipping")
            return

        self._log.debug(f"Loading claim history in partner {self.partner_id}")
        self._laas_messages, recently_reseted = laas_client.get_all_messages_v2(
            self.claim_id,
            max_timestamp=int(self.execution_timestamp) if self.execution_timestamp else None,
        )
        if recently_reseted:
            self._log.info(f"Claim was recently reset with no staff messages for {self.claim_id}")
            reset_claim(self.partner_id, self.claim_id)

        # Initialize with empty list if None was returned
        if self._laas_messages is None:
            self._log.warning("No claim history received from LAAS, initializing with empty list")
            self._laas_messages = []

        self._log.debug(f"Loaded {len(self._laas_messages)} messages")

        last_user_msg = next((msg for msg in reversed(self._laas_messages) if msg.role == "user"), None)
        media_doc_ids = [m.media.document_id for m in self._laas_messages if m.media]
        self._last_user_msg_id = last_user_msg.id if last_user_msg else None
        self._media_docs_texts_map = laas_documents_pipeline_client.get_docs_texts(media_doc_ids)
        self._doc_id_map = {doc_id: f"DDD_{i:03d}" for i, doc_id in enumerate(media_doc_ids, 1)}
        self._is_loaded = True
        self._log.info(f"Claim history loaded successfully with {len(self._laas_messages)} messages")


def map_sender_type_to_llm_role(sender_type: SenderType) -> str:
    """
    Map SenderType to LLM-compatible roles.
    Valid LLM roles: system, user, assistant, developer
    """
    mapping = {
        SenderType.AI: "assistant",  # AI messages
        SenderType.USER: "assistant",  # Lawyer/staff messages
        SenderType.APPLICANT: "user",  # Client messages
    }
    if sender_type not in mapping:
        raise ValueError(f"Unknown sender type: {sender_type}")
    return mapping[sender_type]


if __name__ == "__main__":
    claim_id = "684307550dfad8c3d22f4414"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id, execution_timestamp=None)
    self = laas_messages_mem

    # The laas_messages property will automatically load data if needed
    print(f"Loaded {len(laas_messages_mem.laas_messages)} messages with execution_timestamp=None")

    # Default behavior
    print(laas_messages_mem.get_info())

    # Print conversation summary
    print("\n" + "=" * 50)
    print("CONVERSATION SUMMARY:")
    print("=" * 50)
    summary = laas_messages_mem.conversation_summary
    for key, value in summary.items():
        print(f"{key}: {value}")

    # Test new consecutive message properties
    print("\n" + "=" * 50)
    print("NEW CONSECUTIVE MESSAGE PROPERTIES TEST:")
    print("=" * 50)
    print(f"Last consecutive message side: {laas_messages_mem.last_consecutive_message_side}")
    print(f"Last consecutive message count: {laas_messages_mem.last_consecutive_message_count}")

    last_consecutive = laas_messages_mem.last_consecutive_messages_by_side
    print(f"Last {len(last_consecutive)} consecutive messages:")
    for i, msg in enumerate(last_consecutive[-5:]):  # Show last 5
        print(f"  {i+1}. [{msg.role}] {msg.body[:100] if msg.body else 'No body'}...")

    # Test new consecutive message groups analysis
    print("\n" + "=" * 50)
    print("CONSECUTIVE MESSAGE GROUPS ANALYSIS TEST:")
    print("=" * 50)
    analysis = laas_messages_mem.get_consecutive_message_groups_analysis()
    print(f"Analysis for last consecutive messages: {analysis}")

    # Detailed breakdown of the analysis
    print("\n📋 RESUMO DA ANÁLISE:")
    print(f"   • Lado: {analysis.side}")
    print(f"   • Total de mensagens: {analysis.total_messages}")
    print(f"   • Grupos temporais: {analysis.total_groups}")
    print(f"   • Duração total: {analysis.total_duration_minutes} minutos")
    print(f"   • Densidade: {analysis.message_density} msgs/min")
    print(f"   • Alta frequência: {'Sim' if analysis.is_high_frequency else 'Não'}")
    print(f"   • Score de severidade: {analysis.severity_score}")

    if analysis.groups:
        print("\n📊 DETALHES DOS GRUPOS:")
        for i, group in enumerate(analysis.groups, 1):
            print(f"   Grupo {i}: {group.message_count} mensagens em {group.duration_minutes} min")
            print(f"      └─ De {group.start_time.strftime('%H:%M:%S')} até {group.end_time.strftime('%H:%M:%S')}")

    # Test with different thresholds
    print("\n🔍 TESTE COM DIFERENTES THRESHOLDS:")
    for threshold in [1, 5, 30, 120]:  # 1min, 5min, 30min, 2h
        analysis_custom = laas_messages_mem.get_consecutive_message_groups_analysis(group_threshold_minutes=threshold)
        print(f"   Threshold {threshold}min: {analysis_custom.total_groups} grupos, severidade {analysis_custom.severity_score}")

    # Test the summary method
    print("\n📝 RESUMO TEXTUAL:")
    summary_text = laas_messages_mem.get_consecutive_message_groups_summary()
    print(f"   {summary_text}")

    # Print insights only
    print("\n" + "=" * 50)
    print("CONVERSATION INSIGHTS ONLY:")
    print("=" * 50)
    print(laas_messages_mem.get_conversation_insights_only())

    # Print full laas messages history with insights
    print("\n" + "=" * 50)
    print("FULL LAAS MESSAGES HISTORY WITH INSIGHTS:")
    print("=" * 50)
    laas_messages_mem.update_format_config(include_conversation_insights=True)
    print(laas_messages_mem.get_info(last_n_messages=5))

    # Print full laas messages history without insights and minimal formatting
    print("\n" + "=" * 50)
    print("MINIMAL FORMATTING:")
    print("=" * 50)
    laas_messages_mem.update_format_config(
        include_conversation_insights=False, include_time_dividers=False, include_timestamps=False, include_full_document_content=False
    )
    print(laas_messages_mem.get_info(last_n_messages=5))

    # Print formatted chat history
    print("\n" + "=" * 50)
    print("FORMATTED CHAT HISTORY:")
    print("=" * 50)
    formatted_history = laas_messages_mem.get_formatted_chat_history()
    for i, msg in enumerate(formatted_history[-45:]):  # Show last 5 messages
        print(f"Message {i+1}: {msg}")

    # Print formatted chat history with all configs enabled
    print("\n" + "=" * 50)
    print("FORMATTED CHAT HISTORY WITH ALL CONFIGS ENABLED:")
    print("=" * 50)
    laas_messages_mem.update_format_config(
        include_conversation_insights=True,
        include_time_dividers=True,
        include_timestamps=True,
        include_full_document_content=True,
        time_divider_threshold_seconds=10,
    )
    formatted_history = laas_messages_mem.get_formatted_chat_history()
    for i, msg in enumerate(formatted_history[-45:]):  # Show last 5 messages
        print(f"Message {i+1}: {msg}")

    # Test with execution timestamp (first message only)
    if laas_messages_mem.laas_messages and len(laas_messages_mem.laas_messages) > 0:
        execution_timestamp = laas_messages_mem.laas_messages[0].timestamp
        laas_messages_mem = LaasMessagesMemoryPiece(partner_id=partner_id, claim_id=claim_id, execution_timestamp=execution_timestamp)
        print(f"\n\nLoaded {len(laas_messages_mem.laas_messages)} messages with execution_timestamp={execution_timestamp}")
        print(laas_messages_mem.get_conversation_insights_only())
    else:
        print("No messages found, skipping second load")
