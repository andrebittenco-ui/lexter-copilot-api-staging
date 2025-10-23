from textwrap import dedent
from typing import List, Optional

from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey
from lexter_copilot.services.laas_assistant import crud
from lexter_copilot.services.laas_assistant.schemas import MessageRole, ThreadMessageEnhanced
from lexter_copilot.simple_utils import flatten_multiline_text

assistant_table = get_assistant_table()


class ThreadMessagesMemoryPiece(BaseMemoryPiece):
    """Memory piece that loads messages from an assistant thread."""

    key: MemoryKey = MemoryKey.THREAD_MESSAGES
    _messages: Optional[List[ThreadMessageEnhanced]] = None
    thread_id: str
    user_id: str
    limit: int = 50
    scan_index_forward: bool = False  # Most recent first

    @property
    def messages(self) -> List[ThreadMessageEnhanced]:
        """Get thread messages, loading if not loaded yet."""
        if not self._is_loaded:
            self.load()
        return self._messages if self._messages is not None else []

    @property
    def last_user_message(self) -> Optional[ThreadMessageEnhanced]:
        """Get the last user message from thread history"""
        if not self._is_loaded:
            self.load()
        return next((msg for msg in reversed(self.messages) if msg.role == MessageRole.USER), None)

    def load(self) -> None:
        """Load messages from the specified thread."""
        if self._is_loaded:
            self._log.info("Already loaded, skipping")
            return

        self._log.debug(f"Loading thread messages for thread {self.thread_id} for user {self.user_id}")

        response = crud.get_thread_messages(
            table=assistant_table,
            user_id=self.user_id,
            thread_id=self.thread_id,
            limit=self.limit,
            scan_index_forward=self.scan_index_forward,
        )

        self._messages = [item for item in response.Items]

        self._log.info(f"Loaded {len(self._messages)} messages from thread {self.thread_id}")
        self._is_loaded = True

    def get_info(self) -> str:
        """Format thread messages into a structured string representation."""
        if not self.messages:
            self._log.warning("No messages found in thread")
            return "MENSAGENS DA THREAD: Nenhuma mensagem"

        # Reverse the message order - oldest first, newest last
        messages_chronological = list(reversed(self.messages))

        formatted_msgs = []
        for i, message in enumerate(messages_chronological):
            # Format each message with timestamp and content
            timestamp = message.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            formatted_msg = flatten_multiline_text(f"[{timestamp}] {message.role.upper()}: {message.content}")

            # Add message ID and execution status
            formatted_msg += f"\nID: {message.message_id}"
            formatted_msg += f"\nStatus: {message.execution_status}"

            # Add metadata if present
            if message.metadata:
                metadata_str = ", ".join(f"{k}: {v}" for k, v in message.metadata.items())
                formatted_msg += f"\nMetadata: {metadata_str}"

            # Add agent name if present
            if message.agent_name:
                formatted_msg += f"\nAgente: {message.agent_name}"

            # Add document IDs if present
            if message.document_ids and len(message.document_ids) > 0:
                doc_ids_str = ", ".join(message.document_ids)
                formatted_msg += f"\nDocumentos: {doc_ids_str}"

            # Add result summary if present
            if message.result:
                formatted_msg += f"\nResultado: {message.result.markdown_content[:100]}..."

                # Add actions if present
                if message.result.actions:
                    actions_str = ", ".join(f"{a.type} ({a.status})" for a in message.result.actions)
                    formatted_msg += f"\nAções: {actions_str}"

                # Add files if present
                if message.result.files and len(message.result.files) > 0:
                    files_str = ", ".join([f"{f.label} ({f.url})" for f in message.result.files])
                    formatted_msg += f"\nArquivos: {files_str}"

            # Add feedback if present
            if message.feedback:
                formatted_msg += f"\nFeedback: {message.feedback.type}"
                if message.feedback.comment:
                    formatted_msg += f" - {message.feedback.comment}"

            # Add step operations if present
            if message.step_operations:
                step_ops_str = ", ".join([op.get_info() for op in message.step_operations])
                formatted_msg += f"\nOperações: {step_ops_str}"

            formatted_msgs.append(formatted_msg)

        formatted_msgs_str = "\n\n".join(formatted_msgs)
        info = dedent(
            f"""
MENSAGENS DA THREAD:
```
{formatted_msgs_str}
```
"""
        ).strip()
        return info


if __name__ == "__main__":
    # Mock data for testing
    thread_id = "2e148e83-b2bd-4728-98c7-30fd7f9a9f7d"
    user_id = "6834a94e0ece53ee446409e0"

    # Create and load the memory piece
    thread_msgs_mem = ThreadMessagesMemoryPiece(
        thread_id=thread_id,
        user_id=user_id,
    )
    self = thread_msgs_mem
    self.load()

    # Get and print the formatted info
    print(thread_msgs_mem.get_info())
