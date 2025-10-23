"""Generator for claim messages tab content."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.laas_core.schemas.conversations import Message as LaasMessage
from lexter_copilot.services.claim_report.enums import TabStatus
from lexter_copilot.services.claim_report.schemas import ClaimMessagesTabData
from lexter_copilot.services.laas_assistant.schemas import StepOperation, ThreadMessageEnhanced

# Type aliases for better clarity and type checking
MessageLike = Union[LaasMessage, ThreadMessageEnhanced, Dict[str, Any]]
MessageDict = Dict[str, Any]
HTMLContent = str  # HTML string content
TimestampLike = Union[str, datetime, int, float, None]


class ClaimMessagesTabGenerator:
    """Generator for claim messages tab content with enhanced layout and typography."""

    def __init__(
        self, thread_messages_map: Optional[Dict[str, ThreadMessageEnhanced]] = None, thread_messages: Optional[List[ThreadMessageEnhanced]] = None
    ):
        self.thread_messages_map = thread_messages_map or {}
        self.thread_messages = thread_messages or []

    def create_tab(self, messages: Optional[List[LaasMessage]], error_message: Optional[str] = None) -> ClaimMessagesTabData:
        """Create claim messages tab with proper status and data."""
        tab_id = "tab_claim_messages"
        if error_message:
            return ClaimMessagesTabData(
                tab_id=tab_id,
                title="Claim Messages",
                status=TabStatus.ERROR,
                error_message=error_message,
                item_count=0,
            )
        elif not messages:
            return ClaimMessagesTabData(
                tab_id=tab_id,
                title="Claim Messages",
                status=TabStatus.EMPTY,
                item_count=0,
            )
        else:
            return ClaimMessagesTabData(
                tab_id=tab_id,
                title="Claim Messages",
                status=TabStatus.LOADED,
                data=messages,
                item_count=len(messages),
            )

    def generate_content(self, messages: List[MessageLike], title: str = "Claim Messages") -> HTMLContent:
        """Generate HTML for messages data with enhanced layout."""
        if not messages:
            return f'<div class="empty-content"><p>No {title.lower()} available.</p></div>'

        # Enhanced container with better structure
        html_parts: List[str] = [
            '<div class="content messages-container">',
            '<div class="messages-header">',
            f'<h3 class="messages-title">{title}</h3>',
            f'<div class="messages-count">{len(messages)} mensagem{"s" if len(messages) != 1 else ""}</div>',
            "</div>",
            '<div class="messages-grid">',
        ]

        for i, msg in enumerate(messages):
            msg_dict: MessageDict = msg.model_dump() if hasattr(msg, "model_dump") else dict(msg)
            sender: str = msg_dict.get("sender", msg_dict.get("role", "unknown"))
            created_at: Any = msg_dict.get("created_at", "unknown")
            body: str = msg_dict.get("body", msg_dict.get("content", "No content"))

            # Determinar classe CSS baseada no tipo de sender
            sender_class: str = self._get_sender_class(sender)

            # Tentar encontrar thread message correspondente para incluir informações de tools
            thread_message_info: str = self._get_thread_message_info(msg)

            # Format timestamp for better readability
            formatted_timestamp = self._format_timestamp(created_at)

            # Enhanced message structure with better layout
            html_parts.append(
                f"""
            <div class="message-card {sender_class}">
                <div class="message-card-header">
                    <div class="sender-info">
                        {self._format_sender(sender)}
                    </div>
                    <div class="message-meta">
                        <span class="message-number">#{i + 1}</span>
                        <span class="message-timestamp">{formatted_timestamp}</span>
                    </div>
                </div>
                <div class="message-card-body">
                    <div class="message-content">{self._format_message_content(body)}</div>
                    {thread_message_info}
                </div>
            </div>"""
            )

        html_parts.extend(["</div>", "</div>"])
        return "\n".join(html_parts)

    def _format_message_content(self, content: str) -> str:
        """Format message content with better typography and line breaks."""
        if not content:
            return '<em class="no-content">Sem conteúdo</em>'

        # Split long content into paragraphs for better readability
        paragraphs = content.split("\n\n")
        if len(paragraphs) > 1:
            formatted_paragraphs = [f'<p class="message-paragraph">{p.strip()}</p>' for p in paragraphs if p.strip()]
            return "".join(formatted_paragraphs)

        # For single paragraph, handle line breaks
        formatted_content = content.replace("\n", "<br>")
        return f'<p class="message-paragraph">{formatted_content}</p>'

    def _format_timestamp(self, timestamp: Any) -> str:
        """Format timestamp for better readability."""
        try:
            if isinstance(timestamp, str) and timestamp != "unknown":
                # Try to parse and format as Brazilian date/time
                dt = self._normalize_timestamp(timestamp)
                if dt:
                    return dt.strftime("%d/%m/%Y às %H:%M")
            return str(timestamp) if timestamp != "unknown" else "Data não disponível"
        except Exception:
            return str(timestamp) if timestamp != "unknown" else "Data não disponível"

    def _format_sender(self, sender: str) -> str:
        """
        Format sender with icon and friendly name in Portuguese.

        Creates visually appealing sender badges with:
        - 🤖 IA Assistente (purple gradient) for AI messages
        - 👨‍💼 Advogado (pink gradient) for lawyer/user messages
        - 👤 Cliente (blue gradient) for applicant/client messages
        - ❓ Original name (orange gradient) for unknown senders
        """
        sender_upper = sender.upper()

        if sender_upper in ["AI", "ASSISTANT"]:
            return '<span class="sender-badge sender-ai"><span class="sender-icon">🤖</span><span class="sender-text">IA Assistente</span></span>'
        elif sender_upper in ["USER", "LAWYER"]:
            return '<span class="sender-badge sender-lawyer"><span class="sender-icon">👨‍💼</span><span class="sender-text">Advogado</span></span>'
        elif sender_upper in ["APPLICANT", "CLIENT"]:
            return '<span class="sender-badge sender-client"><span class="sender-icon">👤</span><span class="sender-text">Cliente</span></span>'
        else:
            # Para casos desconhecidos, usar o valor original com ícone padrão
            return f'<span class="sender-badge sender-unknown"><span class="sender-icon">❓</span><span class="sender-text">{sender}</span></span>'

    def _get_sender_class(self, sender: str) -> str:
        """Get CSS class for message item based on sender type."""
        sender_upper = sender.upper()

        if sender_upper in ["AI", "ASSISTANT"]:
            return "message-ai"
        elif sender_upper in ["USER", "LAWYER"]:
            return "message-lawyer"
        elif sender_upper in ["APPLICANT", "CLIENT"]:
            return "message-client"
        else:
            return "message-unknown"

    def _normalize_timestamp(self, timestamp: Any) -> Optional[datetime]:
        """Normalize various timestamp formats to UTC datetime."""
        from datetime import datetime, timezone

        if timestamp is None:
            return None

        if isinstance(timestamp, datetime):
            # If already datetime, ensure it has timezone info
            if timestamp.tzinfo is None:
                return timestamp.replace(tzinfo=timezone.utc)
            return timestamp.astimezone(timezone.utc)

        if isinstance(timestamp, str):
            try:
                # Handle various string formats
                if timestamp.endswith("Z"):
                    dt = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                elif "+" in timestamp or timestamp.count(":") >= 2:
                    dt = datetime.fromisoformat(timestamp)
                else:
                    # Assume UTC if no timezone info
                    dt = datetime.fromisoformat(timestamp).replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)
            except (ValueError, AttributeError):
                logger.warning(f"⚠️ Failed to parse timestamp: {timestamp}")
                return None

        # Try to handle numeric timestamps (epoch)
        if isinstance(timestamp, (int, float)):
            try:
                return datetime.fromtimestamp(timestamp, tz=timezone.utc)
            except (ValueError, OSError):
                logger.warning(f"⚠️ Failed to parse numeric timestamp: {timestamp}")
                return None

        return None

    def _get_thread_message_info(self, msg: MessageLike) -> HTMLContent:
        """Get thread message info including tools used, if available."""
        # Tentar diferentes estratégias para encontrar thread message correspondente
        thread_msg: Optional[ThreadMessageEnhanced] = None

        # Estratégia 1: Buscar por message_id direto (se disponível)
        msg_dict: MessageDict = msg.model_dump() if hasattr(msg, "model_dump") else dict(msg)
        msg_id: Optional[str] = msg_dict.get("id", msg_dict.get("message_id"))

        if msg_id and msg_id in self.thread_messages_map:
            thread_msg = self.thread_messages_map[msg_id]
        else:
            # Estratégia 2: Buscar por timestamp próximo (janela de ±5 segundos)
            msg_timestamp = msg_dict.get("created_at") or msg_dict.get("timestamp")
            if msg_timestamp:
                normalized_timestamp = self._normalize_timestamp(msg_timestamp)
                if normalized_timestamp:
                    thread_msg = self._find_thread_message_by_timestamp(normalized_timestamp)

        if not thread_msg or not thread_msg.step_operations:
            return ""

        # Extrair informações das tools
        tools_info = self._extract_tools_info(thread_msg.step_operations)
        if not tools_info:
            return ""

        return f'<div class="thread-tools-section">{tools_info}</div>'

    def _find_thread_message_by_timestamp(self, target_timestamp: TimestampLike, window_seconds: int = 5) -> Optional[ThreadMessageEnhanced]:
        """Find thread message by timestamp within a time window."""
        # Normalize target timestamp to UTC
        target_timestamp_utc = self._normalize_timestamp(target_timestamp)
        if target_timestamp_utc is None:
            return None

        for thread_msg in self.thread_messages:
            try:
                # Normalize thread message timestamp to UTC
                thread_timestamp_utc = self._normalize_timestamp(thread_msg.timestamp)
                if thread_timestamp_utc is None:
                    continue

                # Now both timestamps are in UTC, safe to subtract
                time_diff = abs((thread_timestamp_utc - target_timestamp_utc).total_seconds())
                if time_diff <= window_seconds:
                    return thread_msg
            except (AttributeError, TypeError, ValueError) as e:
                # Skip this message if timestamp comparison fails
                logger.warning(f"⚠️ Failed to compare timestamps for thread message {thread_msg.message_id}: {e}")
                continue

        return None

    def _extract_tools_info(self, step_operations: List[StepOperation]) -> HTMLContent:
        """Extract and format tools information from step operations with enhanced expandable interface."""
        if not step_operations:
            return ""

        # Sort operations by timestamp to show chronological order
        sorted_operations = sorted(step_operations, key=lambda op: op.timestamp)

        # Create summary for collapsed state
        tools_count = sum(1 for op in sorted_operations if op.type == "tool")
        llm_count = sum(1 for op in sorted_operations if op.type == "llm")

        # Get unique agents used
        agents_used = list(set(op.current_agent_name for op in sorted_operations))
        agents_summary = ", ".join(agents_used) if len(agents_used) <= 2 else f"{agents_used[0]}, {agents_used[1]} +{len(agents_used)-2}"

        # Create unique ID for this operations group
        operations_id = f"ops_{hash(str([op.step_operation_id for op in sorted_operations])) % 10000}"

        # Summary text for collapsed state
        summary_parts = []
        if tools_count > 0:
            summary_parts.append(f"{tools_count} ferramenta{'s' if tools_count > 1 else ''}")
        if llm_count > 0:
            summary_parts.append(f"{llm_count} LLM call{'s' if llm_count > 1 else ''}")

        summary_text = " + ".join(summary_parts) if summary_parts else "Nenhuma operação"

        # Build HTML for enhanced expandable section
        html_parts = [
            f"""<div class="enhanced-operations-container">
                <div class="enhanced-operations-header" onclick="toggleStepOperations('{operations_id}')">
                    <div class="operations-summary">
                        <span class="operations-icon">⚙️</span>
                        <div class="operations-details">
                            <span class="operations-title">{summary_text}</span>
                            <span class="operations-agents">por {agents_summary}</span>
                        </div>
                    </div>
                    <span class="expand-toggle" id="icon_{operations_id}">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M7 10l5 5 5-5z"/>
                        </svg>
                    </span>
                </div>
                <div class="enhanced-operations-details" id="{operations_id}" style="display: none;">
                    <div class="operations-grid">"""
        ]

        # Add each operation in chronological order with enhanced layout
        for i, operation in enumerate(sorted_operations):
            operation_html = self._format_enhanced_operation(operation, i + 1)
            html_parts.append(operation_html)

        html_parts.append("""</div></div></div>""")

        return "".join(html_parts)

    def _format_enhanced_operation(self, operation: StepOperation, sequence_number: int) -> HTMLContent:
        """Format a single step operation with enhanced visual design."""
        timestamp_str = operation.timestamp.strftime("%H:%M:%S")

        if operation.type == "tool":
            return f"""
                <div class="enhanced-operation-card tool-operation">
                    <div class="operation-header">
                        <div class="operation-meta">
                            <span class="sequence-badge">#{sequence_number}</span>
                            <span class="operation-type-badge tool-badge">
                                <span class="badge-icon">🔧</span>
                                <span class="badge-text">FERRAMENTA</span>
                            </span>
                        </div>
                        <span class="operation-time">{timestamp_str}</span>
                    </div>
                    <div class="operation-content">
                        <h4 class="operation-title">{operation.tool_name}</h4>
                        <p class="operation-agent">Executado por: <strong>{operation.current_agent_name}</strong></p>
                        {self._format_enhanced_tool_result(operation.tool_result) if hasattr(operation, 'tool_result') and operation.tool_result else ""}
                    </div>
                </div>"""

        elif operation.type == "llm":
            # Format knowledge blocks and support docs with enhanced display
            kb_display = self._format_enhanced_resource_list(operation.knowledge_blocks_codes, "Knowledge Blocks", "📚")
            docs_display = self._format_enhanced_resource_list(operation.support_docs_codes, "Support Docs", "📄")

            return f"""
                <div class="enhanced-operation-card llm-operation">
                    <div class="operation-header">
                        <div class="operation-meta">
                            <span class="sequence-badge">#{sequence_number}</span>
                            <span class="operation-type-badge llm-badge">
                                <span class="badge-icon">🧠</span>
                                <span class="badge-text">LLM</span>
                            </span>
                        </div>
                        <span class="operation-time">{timestamp_str}</span>
                    </div>
                    <div class="operation-content">
                        <h4 class="operation-title">{operation.generation_name}</h4>
                        <p class="operation-agent">Executado por: <strong>{operation.current_agent_name}</strong></p>
                        <div class="operation-resources">
                            {kb_display}
                            {docs_display}
                        </div>
                        {f'<div class="langfuse-link"><a href="{operation.langfuse_url}" target="_blank"><span class="link-icon">🔗</span> Ver no Langfuse</a></div>' if operation.langfuse_url else ""}
                    </div>
                </div>"""

        return ""

    def _format_enhanced_resource_list(self, items: List[str], label: str, icon: str) -> HTMLContent:
        """Format a list of items with enhanced display and better space usage."""
        if not items:
            return f'<div class="resource-item empty"><span class="resource-icon">{icon}</span><span class="resource-label">{label}:</span><em class="resource-empty">Nenhum</em></div>'

        if len(items) <= 3:
            items_html = "".join([f'<span class="resource-tag">{item}</span>' for item in items])
            return f"""<div class="resource-item">
                        <span class="resource-icon">{icon}</span>
                        <span class="resource-label">{label}:</span>
                        <div class="resource-tags">{items_html}</div>
                       </div>"""
        else:
            # Show first 2 items and count of remaining
            shown_items_html = "".join([f'<span class="resource-tag">{item}</span>' for item in items[:2]])
            remaining_count = len(items) - 2
            return f"""<div class="resource-item">
                        <span class="resource-icon">{icon}</span>
                        <span class="resource-label">{label}:</span>
                        <div class="resource-tags">
                            {shown_items_html}
                            <span class="resource-tag more">+{remaining_count} outros</span>
                        </div>
                       </div>"""

    def _format_enhanced_tool_result(self, tool_result) -> HTMLContent:
        """Format tool result information with enhanced visual design."""
        if not tool_result or not hasattr(tool_result, "type"):
            return ""

        result_type = tool_result.type
        type_config = {
            "agent_transfer": {"icon": "🔄", "text": "Transferência de Agente", "class": "transfer"},
            "simple_response": {"icon": "💬", "text": "Resposta Simples", "class": "response"},
            "no_further_action": {"icon": "✅", "text": "Nenhuma Ação Adicional", "class": "complete"},
        }

        config = type_config.get(result_type, {"icon": "ℹ️", "text": result_type, "class": "default"})

        return f"""<div class="tool-result {config['class']}">
                    <span class="result-icon">{config['icon']}</span>
                    <span class="result-text">Resultado: {config['text']}</span>
                   </div>"""

    def get_enhanced_css(self) -> str:
        """Get enhanced CSS for improved messages layout and typography."""
        return """
        /* Enhanced Messages Container Styles */
        .messages-container {
            max-width: 100%;
            margin: 0 auto;
        }

        .messages-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 24px;
            padding-bottom: 16px;
            border-bottom: 2px solid #e9ecef;
        }

        .messages-title {
            color: #2c3e50 !important;
            font-size: 24px !important;
            font-weight: 600;
            margin: 0 !important;
        }

        .messages-count {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 14px;
            font-weight: 600;
        }

        /* Enhanced Messages Grid */
        .messages-grid {
            display: grid;
            grid-template-columns: 1fr;
            gap: 20px;
            max-width: 100%;
        }

        /* Enhanced Message Cards */
        .message-card {
            background: #ffffff;
            border-radius: 12px;
            border: 2px solid transparent;
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
            transition: all 0.3s ease;
            overflow: hidden;
        }

        .message-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 24px rgba(0,0,0,0.12);
        }

        .message-ai {
            border-left: 4px solid #667eea;
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f2ff 100%);
        }

        .message-lawyer {
            border-left: 4px solid #f093fb;
            background: linear-gradient(135deg, #fff8fd 0%, #fef0f8 100%);
        }

        .message-client {
            border-left: 4px solid #4facfe;
            background: linear-gradient(135deg, #f8fcff 0%, #f0f8ff 100%);
        }

        .message-unknown {
            border-left: 4px solid #fcb69f;
            background: linear-gradient(135deg, #fffcf8 0%, #fef8f0 100%);
        }

        .message-card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 16px 20px 12px;
            background: rgba(255,255,255,0.7);
            border-bottom: 1px solid rgba(0,0,0,0.05);
        }

        .sender-info {
            display: flex;
            align-items: center;
        }

        .sender-badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 8px 16px;
            border-radius: 24px;
            font-weight: 600;
            font-size: 14px;
            text-shadow: 0 1px 2px rgba(0,0,0,0.1);
        }

        .sender-ai {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }

        .sender-lawyer {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
        }

        .sender-client {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
        }

        .sender-unknown {
            background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
            color: #333;
        }

        .message-meta {
            display: flex;
            align-items: center;
            gap: 12px;
            font-size: 13px;
            color: #6c757d;
        }

        .message-number {
            background: #e9ecef;
            color: #495057;
            padding: 4px 8px;
            border-radius: 12px;
            font-weight: 600;
            font-size: 12px;
        }

        .message-timestamp {
            font-weight: 500;
        }

        .message-card-body {
            padding: 20px;
        }

        .message-content {
            margin-bottom: 16px;
        }

        .message-paragraph {
            margin: 0 0 12px 0;
            line-height: 1.6;
            font-size: 16px !important;
            color: #2c3e50;
        }

        .message-paragraph:last-child {
            margin-bottom: 0;
        }

        .no-content {
            color: #6c757d;
            font-style: italic;
            font-size: 14px;
        }

        /* Enhanced Thread Tools Section */
        .thread-tools-section {
            margin-top: 16px;
            border-top: 1px solid rgba(0,0,0,0.05);
            padding-top: 16px;
        }

        .enhanced-operations-container {
            background: rgba(255,255,255,0.8);
            border: 1px solid rgba(0,0,0,0.08);
            border-radius: 12px;
            overflow: hidden;
            transition: all 0.3s ease;
        }

        .enhanced-operations-container:hover {
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
        }

        .enhanced-operations-header {
            padding: 16px 20px;
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f2ff 100%);
            border-bottom: 1px solid rgba(0,0,0,0.05);
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: all 0.2s ease;
            user-select: none;
        }

        .enhanced-operations-header:hover {
            background: linear-gradient(135deg, #e8f0ff 0%, #dde7ff 100%);
        }

        .operations-summary {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .operations-icon {
            font-size: 18px;
        }

        .operations-details {
            display: flex;
            flex-direction: column;
            gap: 2px;
        }

        .operations-title {
            font-weight: 600;
            color: #2c3e50;
            font-size: 15px;
        }

        .operations-agents {
            color: #6c757d;
            font-style: italic;
            font-size: 13px;
        }

        .expand-toggle {
            color: #6c757d;
            transition: transform 0.3s ease;
        }

        .expand-toggle svg {
            width: 16px;
            height: 16px;
        }

        .enhanced-operations-details {
            max-height: 600px;
            overflow-y: auto;
            background: #fafbfc;
        }

        .operations-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 16px;
            padding: 20px;
        }

        /* Enhanced Operation Cards */
        .enhanced-operation-card {
            background: white;
            border-radius: 8px;
            border: 1px solid rgba(0,0,0,0.08);
            overflow: hidden;
            transition: all 0.2s ease;
        }

        .enhanced-operation-card:hover {
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            transform: translateY(-1px);
        }

        .tool-operation {
            border-left: 3px solid #f39c12;
        }

        .llm-operation {
            border-left: 3px solid #3498db;
        }

        .operation-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 16px;
            background: rgba(0,0,0,0.02);
            border-bottom: 1px solid rgba(0,0,0,0.05);
        }

        .operation-meta {
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .sequence-badge {
            background: #e9ecef;
            color: #495057;
            padding: 4px 8px;
            border-radius: 12px;
            font-weight: 600;
            font-size: 12px;
        }

        .operation-type-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 4px 12px;
            border-radius: 16px;
            font-weight: 600;
            font-size: 12px;
            text-transform: uppercase;
        }

        .tool-badge {
            background: linear-gradient(135deg, #f39c12, #e67e22);
            color: white;
        }

        .llm-badge {
            background: linear-gradient(135deg, #3498db, #2980b9);
            color: white;
        }

        .operation-time {
            color: #6c757d;
            font-size: 12px;
            font-weight: 500;
        }

        .operation-content {
            padding: 16px;
        }

        .operation-title {
            color: #2c3e50;
            margin: 0 0 8px 0;
            font-size: 16px !important;
            font-weight: 600;
        }

        .operation-agent {
            color: #6c757d;
            margin: 0 0 12px 0;
            font-size: 14px;
        }

        .operation-resources {
            margin: 12px 0;
        }

        .resource-item {
            display: flex;
            align-items: flex-start;
            gap: 8px;
            margin: 8px 0;
            font-size: 14px;
        }

        .resource-icon {
            font-size: 16px;
            margin-top: 2px;
        }

        .resource-label {
            font-weight: 600;
            color: #495057;
            min-width: 120px;
        }

        .resource-tags {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }

        .resource-tag {
            background: #e9ecef;
            color: #495057;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 500;
        }

        .resource-tag.more {
            background: #dee2e6;
            color: #6c757d;
            font-style: italic;
        }

        .resource-empty {
            color: #6c757d;
            font-style: italic;
        }

        .tool-result {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-top: 12px;
            padding: 8px 12px;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 500;
        }

        .tool-result.transfer {
            background: rgba(52, 152, 219, 0.1);
            color: #3498db;
            border: 1px solid rgba(52, 152, 219, 0.2);
        }

        .tool-result.response {
            background: rgba(46, 204, 113, 0.1);
            color: #2ecc71;
            border: 1px solid rgba(46, 204, 113, 0.2);
        }

        .tool-result.complete {
            background: rgba(39, 174, 96, 0.1);
            color: #27ae60;
            border: 1px solid rgba(39, 174, 96, 0.2);
        }

        .tool-result.default {
            background: rgba(149, 165, 166, 0.1);
            color: #95a5a6;
            border: 1px solid rgba(149, 165, 166, 0.2);
        }

        .langfuse-link {
            margin-top: 12px;
        }

        .langfuse-link a {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            color: #3498db;
            text-decoration: none;
            font-size: 14px;
            font-weight: 500;
            transition: color 0.2s ease;
        }

        .langfuse-link a:hover {
            color: #2980b9;
            text-decoration: underline;
        }

        /* Responsive Design */
        @media (max-width: 768px) {
            .messages-header {
                flex-direction: column;
                align-items: flex-start;
                gap: 12px;
            }

            .operations-grid {
                grid-template-columns: 1fr;
                padding: 16px;
                gap: 12px;
            }

            .message-card-header {
                flex-direction: column;
                align-items: flex-start;
                gap: 8px;
            }

            .message-meta {
                align-self: flex-end;
            }
        }
        """

    def _get_toggle_script(self) -> HTMLContent:
        """Get JavaScript for toggle functionality - now centralized in main service."""
        return ""  # JavaScript is now centralized in the main service _get_javascript method
