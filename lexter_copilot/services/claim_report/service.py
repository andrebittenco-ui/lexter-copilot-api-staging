"""Main service for generating claim reports."""

import json
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import REPORTS_DIR
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claim_notes import ClaimNote
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.memory.pieces.notes import NotesMemoryPiece
from lexter_copilot.memory.pieces.thread_messages import ThreadMessagesMemoryPiece
from lexter_copilot.services.claim_report.enums import ReportDataType, ReportFormat, TabStatus
from lexter_copilot.services.claim_report.schemas import (
    ClaimConfigTabData,
    ClaimDataTabData,
    ClaimMessagesTabData,
    ClaimNotesTabData,
    ClaimReport,
    ClaimReportData,
    ReportConfig,
    ReportGenerationResult,
    TabData,
)
from lexter_copilot.services.claim_report.tabs import ClaimConfigTabGenerator, ClaimMessagesTabGenerator
from lexter_copilot.services.partner_configs.crud import get_partner_config

# Type aliases para melhor clareza e type checking
HTMLContent = str  # HTML string content


class ClaimReportGenerator:
    """Service for generating comprehensive claim reports."""

    def __init__(self, claim_id: str, config: Optional[ReportConfig] = None):
        self.claim_id = claim_id
        self.config = config or ReportConfig(claim_id=claim_id)
        self.report_data = ClaimReportData(claim_id=claim_id)
        self.start_time: Optional[datetime] = None

    def generate_report(self) -> ReportGenerationResult:
        """Generate a complete claim report."""
        self.start_time = datetime.now()

        try:
            logger.info(f"🚀 Starting claim report generation for claim: {self.claim_id}")

            # Load all claim memories
            self._load_claim_memories()

            # Create structured report
            report = self._build_report()

            # Generate output content based on format
            result = self._generate_output_content(report)

            end_time = datetime.now()
            if self.start_time:
                report.generation_time_seconds = (end_time - self.start_time).total_seconds()

            logger.info(f"✅ Claim report generated successfully in {report.generation_time_seconds:.2f}s")
            return result

        except Exception as e:
            logger.error(f"❌ Error generating claim report: {e}")
            end_time = datetime.now()
            generation_time = (end_time - self.start_time).total_seconds() if self.start_time else 0

            # Return error report
            error_report = ClaimReport(
                config=self.config, data=self.report_data, success=False, error_message=str(e), generation_time_seconds=generation_time
            )

            return ReportGenerationResult(report=error_report, success=False, error_message=str(e))

    def _load_claim_memories(self) -> None:
        """Load all claim-related memory pieces."""
        logger.info("📚 Loading claim memories...")

        # Get basic claim info first to get partner_id
        try:
            claim = laas_client.get_claim(self.claim_id)
            self.report_data.partner_id = claim.partner_id
            logger.info(f"📋 Found claim for partner: {claim.partner_id}")
        except Exception as e:
            logger.error(f"❌ Failed to load basic claim info: {e}")
            self.report_data.errors[ReportDataType.CLAIM_DATA] = str(e)
            return

        # Get partner config
        try:
            partner_config = get_partner_config(claim.partner_id)
        except Exception as e:
            logger.error(f"❌ Failed to load partner config: {e}")
            partner_config = None

        # Load each data type if requested
        for data_type in self.config.include_data_types:
            try:
                if data_type == ReportDataType.CLAIM_DATA:
                    self._load_claim_data()
                elif data_type == ReportDataType.CLAIM_CONFIG:
                    self._load_claim_config(claim, partner_config)
                elif data_type == ReportDataType.CLAIM_MESSAGES:
                    self._load_claim_messages(claim)
                    # Always load thread messages together with claim messages
                    self._load_thread_messages()
                    self._create_thread_messages_map()
                elif data_type == ReportDataType.CLAIM_NOTES:
                    self._load_claim_notes()

                self.report_data.data_loaded[data_type] = True
                logger.info(f"✅ Loaded {data_type.value}")

            except Exception as e:
                logger.error(f"❌ Failed to load {data_type.value}: {e}")
                self.report_data.errors[data_type] = str(e)
                self.report_data.data_loaded[data_type] = False

    def _load_claim_data(self) -> None:
        """Load basic claim data."""
        claim_mem = ClaimMemoryPiece(partner_id=self.report_data.partner_id, claim_id=self.claim_id)
        claim_mem.load()
        self.report_data.claim = claim_mem.claim

    def _load_claim_config(self, claim, partner_config) -> None:
        """Load claim configuration."""
        if not partner_config:
            raise ValueError("Partner config required for claim config loading")

        # Create necessary memory pieces for claim config
        laas_messages_mem = LaasMessagesMemoryPiece(partner_id=self.report_data.partner_id, claim_id=self.claim_id)

        claim_mem = ClaimMemoryPiece(partner_id=self.report_data.partner_id, claim_id=self.claim_id)
        claim_mem._claim = claim  # Use already loaded claim
        claim_mem._is_loaded = True

        claim_cfg_mem = ClaimCfgMemoryPiece(
            partner_id=self.report_data.partner_id,
            claim_id=self.claim_id,
            claim_mem=claim_mem,
            laas_messages_mem=laas_messages_mem,
            partner_config=partner_config,
        )
        claim_cfg_mem.load()
        self.report_data.claim_config = claim_cfg_mem.claim_config

    def _load_claim_messages(self, claim) -> None:
        """Load claim messages."""
        laas_messages_mem = LaasMessagesMemoryPiece(partner_id=claim.partner_id, claim_id=self.claim_id)
        laas_messages_mem.load()
        self.report_data.claim_messages = laas_messages_mem.laas_messages[: self.config.max_messages_per_tab]

    def _load_claim_notes(self) -> None:
        """Load claim notes."""
        notes_mem = NotesMemoryPiece(partner_id=self.report_data.partner_id, claim_id=self.claim_id)
        notes_mem.load()
        self.report_data.claim_notes = notes_mem.notes

    def _load_thread_messages(self) -> None:
        """Load thread messages using system user_id and claim_id as thread_id."""
        thread_messages_mem = ThreadMessagesMemoryPiece(
            user_id=self.config.thread_user_id, thread_id=self.claim_id, limit=self.config.max_messages_per_tab
        )
        thread_messages_mem.load()
        self.report_data.thread_messages = thread_messages_mem.messages

    def _create_thread_messages_map(self) -> None:
        """Create a map of message_id to thread_messages for quick lookup."""
        self.report_data.thread_messages_map = {msg.message_id: msg for msg in self.report_data.thread_messages}

    def _build_report(self) -> ClaimReport:
        """Build the structured report with tabs."""
        report = ClaimReport(config=self.config, data=self.report_data)

        # Create tabs for each data type using specific functions
        for data_type in self.config.include_data_types:
            if data_type == ReportDataType.CLAIM_CONFIG:
                tab = self._create_claim_config_tab()
            elif data_type == ReportDataType.CLAIM_DATA:
                tab = self._create_claim_data_tab()
            elif data_type == ReportDataType.CLAIM_MESSAGES:
                tab = self._create_claim_messages_tab()
            elif data_type == ReportDataType.CLAIM_NOTES:
                tab = self._create_claim_notes_tab()
            else:
                continue  # Skip unknown data types

            report.add_tab(tab)

        return report

    def _create_claim_config_tab(self) -> ClaimConfigTabData:
        """Create tab for claim configuration data using enhanced generator."""
        data_type = ReportDataType.CLAIM_CONFIG
        generator = ClaimConfigTabGenerator()

        # Determine error message if any
        error_message = None
        if data_type in self.report_data.errors:
            error_message = self.report_data.errors[data_type]
        elif not self.report_data.data_loaded.get(data_type, False):
            error_message = "Data not loaded"

        return generator.create_tab(config=self.report_data.claim_config, error_message=error_message)

    def _create_claim_data_tab(self) -> ClaimDataTabData:
        """Create tab for basic claim data."""
        tab_id = "tab_claim_data"
        data_type = ReportDataType.CLAIM_DATA

        # Determine tab status and data
        if data_type in self.report_data.errors:
            return ClaimDataTabData(
                tab_id=tab_id,
                title="Claim Data",
                status=TabStatus.ERROR,
                error_message=self.report_data.errors[data_type],
                item_count=0,
            )
        elif not self.report_data.data_loaded.get(data_type, False):
            return ClaimDataTabData(
                tab_id=tab_id,
                title="Claim Data",
                status=TabStatus.ERROR,
                error_message="Data not loaded",
                item_count=0,
            )
        else:
            data = self.report_data.claim
            status = TabStatus.LOADED if data else TabStatus.EMPTY
            item_count = 1 if data else 0

            return ClaimDataTabData(
                tab_id=tab_id,
                title="Claim Data",
                status=status,
                data=data,
                item_count=item_count,
            )

    def _create_claim_messages_tab(self) -> ClaimMessagesTabData:
        """Create tab for claim messages using enhanced generator."""
        data_type = ReportDataType.CLAIM_MESSAGES
        claim_messages_tab_generator = ClaimMessagesTabGenerator(
            thread_messages_map=self.report_data.thread_messages_map, thread_messages=self.report_data.thread_messages
        )

        # Determine error message if any
        error_message = None
        if data_type in self.report_data.errors:
            error_message = self.report_data.errors[data_type]
        elif not self.report_data.data_loaded.get(data_type, False):
            error_message = "Data not loaded"

        return claim_messages_tab_generator.create_tab(messages=self.report_data.claim_messages, error_message=error_message)

    def _create_claim_notes_tab(self) -> ClaimNotesTabData:
        """Create tab for claim notes."""
        tab_id = "tab_claim_notes"
        data_type = ReportDataType.CLAIM_NOTES

        # Determine tab status and data
        if data_type in self.report_data.errors:
            return ClaimNotesTabData(
                tab_id=tab_id,
                title="Claim Notes",
                status=TabStatus.ERROR,
                error_message=self.report_data.errors[data_type],
                item_count=0,
            )
        elif not self.report_data.data_loaded.get(data_type, False):
            return ClaimNotesTabData(
                tab_id=tab_id,
                title="Claim Notes",
                status=TabStatus.ERROR,
                error_message="Data not loaded",
                item_count=0,
            )
        else:
            data = self.report_data.claim_notes
            status = TabStatus.LOADED if data else TabStatus.EMPTY
            item_count = len(data)

            return ClaimNotesTabData(
                tab_id=tab_id,
                title="Claim Notes",
                status=status,
                data=data,
                item_count=item_count,
            )

    def _generate_output_content(self, report: ClaimReport) -> ReportGenerationResult:
        """Generate output content based on the requested format."""
        result = ReportGenerationResult(report=report)

        if self.config.format == ReportFormat.HTML:
            result.html_content = self._generate_html_report(report)
        elif self.config.format == ReportFormat.JSON:
            result.json_content = self._generate_json_report(report)
        elif self.config.format == ReportFormat.CSV:
            result.csv_content = self._generate_csv_report(report)

        return result

    def _generate_html_report(self, report: ClaimReport) -> HTMLContent:
        """Generate HTML report content."""
        title: str = self.config.title or f"Claim Report - {self.claim_id}"

        # Build navigation tabs
        nav_tabs: str = ""
        for i, tab in enumerate(report.tabs):
            active_class: str = "active" if i == 0 else ""
            status_indicator: str = self._get_status_indicator(tab.status)
            nav_tabs += f"""
            <button onclick="showTab('{tab.tab_id}')" class="nav-btn {active_class}" id="{tab.tab_id}-btn">
                {status_indicator} {tab.title} ({tab.item_count})
            </button>"""

        # Build tab contents
        tab_contents: str = ""
        for i, tab in enumerate(report.tabs):
            active_class: str = "active" if i == 0 else ""
            content: str = self._generate_tab_content(tab)
            tab_contents += f"""
            <div id="{tab.tab_id}" class="tab-content {active_class}">
                {content}
            </div>"""

        # Get summary stats
        stats: Dict[str, Any] = report.get_summary_stats()

        return f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>{self._get_css()}</style>
</head>
<body>
    <div class="container">
        <header>
            <h1>{title}</h1>
            <div class="meta-info">
                <p><strong>Claim ID:</strong> {self.claim_id}</p>
                <p><strong>Partner ID:</strong> {report.data.partner_id or 'N/A'}</p>
                <p><strong>Generated:</strong> {report.generated_at.strftime("%Y-%m-%d %H:%M:%S")}</p>
                <p><strong>Generation Time:</strong> {report.generation_time_seconds:.2f}s</p>
            </div>
            <div class="stats-summary">
                <div class="stat-item">
                    <span class="stat-label">Total Tabs:</span>
                    <span class="stat-value">{stats['total_tabs']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Loaded:</span>
                    <span class="stat-value success">{stats['loaded_tabs']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Errors:</span>
                    <span class="stat-value {'error' if stats['error_tabs'] > 0 else 'success'}">{stats['error_tabs']}</span>
                </div>
            </div>
        </header>

        <nav class="tab-navigation">
            {nav_tabs}
        </nav>

        <main class="tab-container">
            {tab_contents}
        </main>
    </div>

    <script>{self._get_javascript()}</script>
</body>
</html>"""

    def _get_status_indicator(self, status: TabStatus) -> str:
        """Get status indicator icon."""
        indicators = {TabStatus.LOADED: "✅", TabStatus.ERROR: "❌", TabStatus.EMPTY: "⚪", TabStatus.LOADING: "⏳"}
        return indicators.get(status, "❓")

    def _generate_tab_content(self, tab: TabData) -> str:
        """Generate HTML content for a specific tab."""
        if tab.status == TabStatus.ERROR:
            return f"""
            <div class="error-content">
                <h3>❌ Error Loading Data</h3>
                <p>{tab.error_message}</p>
            </div>"""

        if tab.status == TabStatus.EMPTY:
            return f"""
            <div class="empty-content">
                <h3>⚪ No Data</h3>
                <p>No {tab.title.lower()} found for this claim.</p>
            </div>"""

        # Generate content based on tab type with proper typing
        if isinstance(tab, ClaimConfigTabData):
            claim_config_generator = ClaimConfigTabGenerator()
            return claim_config_generator.generate_content(tab.data)
        elif isinstance(tab, ClaimDataTabData):
            return self._generate_claim_data_content(tab.data)
        elif isinstance(tab, ClaimMessagesTabData):
            claim_messages_generator = ClaimMessagesTabGenerator(
                thread_messages_map=self.report_data.thread_messages_map, thread_messages=self.report_data.thread_messages
            )
            return claim_messages_generator.generate_content(tab.data, "Claim Messages")
        elif isinstance(tab, ClaimNotesTabData):
            return self._generate_notes_content(tab.data)

        return f'<div class="content"><pre>{json.dumps(tab.data, indent=2, default=str)}</pre></div>'

    def _generate_claim_data_content(self, claim: Optional[Claim]) -> HTMLContent:
        """Generate HTML for basic claim data."""
        if not claim:
            return '<div class="empty-content"><p>No claim data available.</p></div>'

        claim_dict: Dict[str, Any] = claim.model_dump() if hasattr(claim, "model_dump") else dict(claim)

        html_parts: List[str] = ['<div class="content"><h3>Basic Claim Information</h3>']

        # Key fields to display
        key_fields = ["id", "partner_id", "stage", "status", "type", "benefit", "created_at", "first_contact", "last_contact", "current_agent"]

        for field in key_fields:
            if field in claim_dict and claim_dict[field] is not None:
                value = claim_dict[field]
                html_parts.append(f'<div class="field"><strong>{field.replace("_", " ").title()}:</strong> {value}</div>')

        # Requester info
        if claim_dict.get("requester"):
            html_parts.append("<h4>Requester Information</h4>")
            requester = claim_dict["requester"]
            for key, value in requester.items():
                if value:
                    html_parts.append(f'<div class="field"><strong>{key.replace("_", " ").title()}:</strong> {value}</div>')

        html_parts.append("</div>")
        return "\n".join(html_parts)

    def _generate_notes_content(self, notes: List[ClaimNote]) -> HTMLContent:
        """Generate HTML for claim notes."""
        if not notes:
            return '<div class="empty-content"><p>No claim notes available.</p></div>'

        html_parts: List[str] = [f'<div class="content"><h3>Claim Notes ({len(notes)})</h3>']

        for note in notes:
            note_dict: Dict[str, Any] = note.model_dump() if hasattr(note, "model_dump") else dict(note)
            author: Union[Dict[str, Any], str] = note_dict.get("author", {})
            author_name: str = author.get("name", "Unknown") if isinstance(author, dict) else str(author)

            html_parts.append(
                f"""
            <div class="note-item">
                <div class="note-header">
                    <span class="author">{author_name}</span>
                    <span class="timestamp">{note_dict.get('created_at', 'unknown')}</span>
                    <span class="status">{note_dict.get('status', 'unknown')}</span>
                </div>
                <div class="note-content">{note_dict.get('content', 'No content')}</div>
            </div>"""
            )

        html_parts.append("</div>")
        return "\n".join(html_parts)

    def _generate_json_report(self, report: ClaimReport) -> str:
        """Generate JSON report content."""
        return report.model_dump_json(indent=2)

    def _generate_csv_report(self, report: ClaimReport) -> str:
        """Generate CSV report content."""
        # For CSV, we'll create a simple summary table
        lines: List[str] = [
            "Data Type,Status,Item Count,Error Message",
        ]

        for tab in report.tabs:
            error_msg: str = tab.error_message or ""
            lines.append(f'"{tab.title}","{tab.status.value}",{tab.item_count},"{error_msg}"')

        return "\n".join(lines)

    def _get_css(self) -> HTMLContent:
        """Get CSS styles for the HTML report."""
        # Get enhanced CSS for claim config tab
        config_generator = ClaimConfigTabGenerator()
        config_enhanced_css = config_generator.get_enhanced_css()

        # Get enhanced CSS for claim messages tab
        messages_generator = ClaimMessagesTabGenerator()
        messages_enhanced_css = messages_generator.get_enhanced_css()

        base_css = """
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; line-height: 1.6; color: #333; background: #f5f5f5; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }

        header { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); margin-bottom: 20px; }
        header h1 { color: #2c3e50; margin-bottom: 15px; }
        .meta-info { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 10px; font-size: 14px; color: #666; margin-bottom: 15px; }
        .stats-summary { display: flex; gap: 20px; flex-wrap: wrap; }
        .stat-item { display: flex; gap: 5px; align-items: center; }
        .stat-label { color: #666; }
        .stat-value { font-weight: 600; color: #2c3e50; }
        .stat-value.success { color: #27ae60; }
        .stat-value.error { color: #e74c3c; }

        .tab-navigation { display: flex; gap: 10px; margin-bottom: 20px; flex-wrap: wrap; }
        .nav-btn { padding: 12px 20px; border: none; border-radius: 6px; background: white; color: #666; cursor: pointer; font-weight: 500; transition: all 0.3s; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .nav-btn.active, .nav-btn:hover { background: #3498db; color: white; transform: translateY(-2px); }

        .tab-container { background: white; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); min-height: 500px; }
        .tab-content { display: none; padding: 30px; }
        .tab-content.active { display: block; }

        .content h3 { color: #2c3e50; margin-bottom: 20px; }
        .content h4 { color: #34495e; margin: 15px 0 10px 0; }
        .field { padding: 8px 0; border-bottom: 1px solid #eee; }
        .field:last-child { border-bottom: none; }

        .message-item, .note-item { background: #f8f9fa; padding: 15px; margin-bottom: 15px; border-radius: 8px; border-left: 4px solid #3498db; }
        .message-header, .note-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; font-size: 12px; color: #666; }
        .sender, .author { font-weight: 600; color: #2c3e50; }
        .timestamp { color: #999; }
        .status { background: #e8f5e8; color: #2d7a2d; padding: 2px 6px; border-radius: 3px; font-size: 10px; }
        .message-body, .note-content { color: #444; line-height: 1.5; }

        /* Estilos específicos para tipos de sender */
        .sender-ai {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
            text-shadow: 0 1px 2px rgba(0,0,0,0.1);
        }
        .sender-lawyer {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
            text-shadow: 0 1px 2px rgba(0,0,0,0.1);
        }
        .sender-client {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
            color: white;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
            text-shadow: 0 1px 2px rgba(0,0,0,0.1);
        }
        .sender-unknown {
            background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
            color: #333;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 11px;
            font-weight: 600;
        }

        /* Estilos específicos para mensagens baseadas no tipo de sender */
        .message-ai {
            border-left-color: #667eea !important;
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f2ff 100%);
        }
        .message-lawyer {
            border-left-color: #f093fb !important;
            background: linear-gradient(135deg, #fff8fd 0%, #fef0f8 100%);
        }
        .message-client {
            border-left-color: #4facfe !important;
            background: linear-gradient(135deg, #f8fcff 0%, #f0f8ff 100%);
        }
        .message-unknown {
            border-left-color: #fcb69f !important;
            background: linear-gradient(135deg, #fffcf8 0%, #fef8f0 100%);
        }

        /* Estilos para step operations expandíveis */
        .step-operations-container {
            margin-top: 12px;
            border: 1px solid rgba(0,0,0,0.08);
            border-radius: 8px;
            background: rgba(255,255,255,0.6);
            overflow: hidden;
            transition: all 0.3s ease;
        }
        .step-operations-container:hover {
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }

        .step-operations-header {
            padding: 10px 12px;
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f2ff 100%);
            border-bottom: 1px solid rgba(0,0,0,0.05);
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            transition: all 0.2s ease;
            user-select: none;
        }
        .step-operations-header:hover {
            background: linear-gradient(135deg, #e8f0ff 0%, #dde7ff 100%);
        }

        .step-operations-summary {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 12px;
        }
        .operations-icon {
            font-size: 14px;
        }
        .operations-text {
            font-weight: 600;
            color: #2c3e50;
        }
        .operations-agents {
            color: #666;
            font-style: italic;
        }

        .expand-icon {
            font-size: 12px;
            color: #666;
            transition: transform 0.3s ease;
        }

        .step-operations-details {
            max-height: 500px;
            overflow-y: auto;
            background: #fafbfc;
        }

        .operation-item {
            padding: 12px;
            border-bottom: 1px solid rgba(0,0,0,0.05);
            transition: background-color 0.2s ease;
        }
        .operation-item:last-child {
            border-bottom: none;
        }
        .operation-item:hover {
            background: rgba(255,255,255,0.8);
        }

        .tool-operation {
            border-left: 3px solid #f39c12;
        }
        .llm-operation {
            border-left: 3px solid #3498db;
        }

        .operation-header {
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 8px;
            font-size: 11px;
        }

        .operation-sequence {
            background: #ecf0f1;
            color: #2c3e50;
            padding: 2px 6px;
            border-radius: 10px;
            font-weight: 600;
            font-size: 10px;
            min-width: 20px;
            text-align: center;
        }

        .operation-type {
            padding: 2px 8px;
            border-radius: 12px;
            font-weight: 600;
            font-size: 10px;
            text-transform: uppercase;
        }
        .tool-type {
            background: linear-gradient(135deg, #f39c12, #e67e22);
            color: white;
        }
        .llm-type {
            background: linear-gradient(135deg, #3498db, #2980b9);
            color: white;
        }

        .operation-timestamp {
            color: #95a5a6;
            font-size: 10px;
            margin-left: auto;
        }

        .operation-details {
            font-size: 11px;
            line-height: 1.4;
        }

        .operation-name {
            color: #2c3e50;
            margin-bottom: 4px;
        }
        .operation-agent {
            color: #7f8c8d;
            margin-bottom: 6px;
        }

        .operation-resource {
            margin: 2px 0;
            color: #555;
        }
        .operation-resource.empty {
            color: #999;
            font-style: italic;
        }

        .tool-result {
            margin-top: 4px;
            padding: 4px 8px;
            background: rgba(46, 204, 113, 0.1);
            border-radius: 4px;
            color: #27ae60;
            font-size: 10px;
        }

        .langfuse-link {
            margin-top: 4px;
        }
        .langfuse-link a {
            color: #3498db;
            text-decoration: none;
            font-size: 10px;
        }
        .langfuse-link a:hover {
            text-decoration: underline;
        }

        .error-content, .empty-content { text-align: center; padding: 60px 20px; color: #666; }
        .error-content { background: #ffebee; color: #c62828; border-radius: 8px; }
        .empty-content { background: #f8f9fa; border-radius: 8px; }

        pre { background: #f8f9fa; padding: 15px; border-radius: 8px; overflow-x: auto; font-size: 12px; }

        @media (max-width: 768px) {
            .container { padding: 10px; }
            .tab-navigation { flex-direction: column; }
            .stats-summary { flex-direction: column; }
        }"""

        return base_css + config_enhanced_css + messages_enhanced_css

    def _get_javascript(self) -> HTMLContent:
        """Get JavaScript code for the HTML report."""
        return """
        function showTab(tabId) {
            // Hide all tab contents
            const contents = document.querySelectorAll('.tab-content');
            contents.forEach(content => content.classList.remove('active'));

            // Remove active class from all buttons
            const buttons = document.querySelectorAll('.nav-btn');
            buttons.forEach(btn => btn.classList.remove('active'));

            // Show selected tab content
            const targetTab = document.getElementById(tabId);
            if (targetTab) {
                targetTab.classList.add('active');
            }

            // Add active class to clicked button
            const targetBtn = document.getElementById(tabId + '-btn');
            if (targetBtn) {
                targetBtn.classList.add('active');
            }
        }

        // Enhanced toggle step operations functionality
        function toggleStepOperations(operationsId) {
            const details = document.getElementById(operationsId);
            const icon = document.getElementById('icon_' + operationsId);

            if (details.style.display === 'none') {
                details.style.display = 'block';
                icon.style.transform = 'rotate(180deg)';

                // Add smooth animation
                details.style.opacity = '0';
                details.style.maxHeight = '0';
                setTimeout(() => {
                    details.style.transition = 'opacity 0.3s ease, max-height 0.3s ease';
                    details.style.opacity = '1';
                    details.style.maxHeight = '600px';
                }, 10);
            } else {
                details.style.transition = 'opacity 0.3s ease, max-height 0.3s ease';
                details.style.opacity = '0';
                details.style.maxHeight = '0';
                icon.style.transform = 'rotate(0deg)';

                setTimeout(() => {
                    details.style.display = 'none';
                    details.style.transition = '';
                }, 300);
            }
        }

        // Initialize first tab as active on page load
        document.addEventListener('DOMContentLoaded', function() {
            const firstTab = document.querySelector('.tab-content');
            const firstBtn = document.querySelector('.nav-btn');
            if (firstTab && firstBtn) {
                firstTab.classList.add('active');
                firstBtn.classList.add('active');
            }
        });"""


def save_report_to_file(result: ReportGenerationResult, output_path: Optional[Path] = None, open_in_browser: bool = True) -> Path:
    """
    Save a report result to a file in an organized folder structure.

    If output_path is not provided, the file will be saved in:
    {PROJECT_ROOT}/lexter_copilot/data/reports/YYYY-MM/claim_report_{claim_id}_{timestamp}.{ext}

    Args:
        result: The report generation result
        output_path: Optional path to save the file (if not provided, will be auto-generated)
        open_in_browser: Whether to open the report in browser (default True, only for HTML reports)

    Returns:
        Path to the saved file
    """
    if not result.success:
        raise ValueError("Cannot save failed report")

    # Determine file extension and content
    if result.html_content:
        ext = "html"
        content = result.html_content
    elif result.json_content:
        ext = "json"
        content = result.json_content
    elif result.csv_content:
        ext = "csv"
        content = result.csv_content
    else:
        raise ValueError("No content to save")

    # Generate filename if not provided
    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date_folder = datetime.now().strftime("%Y-%m")
        filename = f"claim_report_{result.report.config.claim_id}_{timestamp}.{ext}"

        # Create organized folder structure: reports/YYYY-MM/claim_report_ID_timestamp.ext
        reports_folder = REPORTS_DIR / date_folder
        output_path = reports_folder / filename

    # Ensure directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Write content
    output_path.write_text(content, encoding="utf-8")

    logger.info(f"📁 Report saved to: {output_path}")

    # Open in browser if requested and it's an HTML file
    if open_in_browser and ext == "html":
        try:
            webbrowser.open(str(output_path.absolute()))
            logger.info("🌐 Report opened in browser")
        except Exception as e:
            logger.warning(f"⚠️ Failed to open report in browser: {e}")

    return output_path


if __name__ == "__main__":
    from lexter_copilot.services.claim_report.schemas import ReportConfig

    claim_id = "68815eecccad8334e9757a70"
    config = ReportConfig(claim_id=claim_id)
    generator = ClaimReportGenerator(claim_id=claim_id, config=config)
    self = generator
    result = generator.generate_report()
    save_report_to_file(result)
