"""Schemas for claim report service."""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import uuid4

from pydantic import Field

from lexter_copilot.external_services.laas_core.schemas.claim_notes import ClaimNote
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import Message as LaasMessage
from lexter_copilot.schemas.base import BaseModel_
from lexter_copilot.services.claim_configs.schemas import ClaimConfigDB
from lexter_copilot.services.claim_report.enums import ReportDataType, ReportFormat, TabStatus
from lexter_copilot.services.laas_assistant.schemas import ThreadMessageEnhanced


class ReportConfig(BaseModel_):
    """Configuration for generating claim reports."""

    claim_id: str = Field(description="ID of the claim to generate report for")
    include_data_types: List[ReportDataType] = Field(
        default=[
            ReportDataType.CLAIM_CONFIG,
            ReportDataType.CLAIM_DATA,
            ReportDataType.CLAIM_MESSAGES,
            ReportDataType.CLAIM_NOTES,
        ],
        description="Types of data to include in the report",
    )
    format: ReportFormat = Field(default=ReportFormat.HTML, description="Output format for the report")
    title: Optional[str] = Field(default=None, description="Custom title for the report")
    thread_user_id: str = Field(default="system", description="User ID for thread messages lookup")
    max_messages_per_tab: int = Field(default=100, description="Maximum number of messages to show per tab")


class BaseTabData(BaseModel_):
    """Base class for all tab data types."""

    tab_id: str = Field(description="Unique identifier for the tab")
    title: str = Field(description="Display title for the tab")
    data_type: ReportDataType = Field(description="Type of data in this tab")
    status: TabStatus = Field(default=TabStatus.LOADING, description="Current status of the tab")
    error_message: Optional[str] = Field(default=None, description="Error message if loading failed")
    item_count: int = Field(default=0, description="Number of items in this tab")
    last_updated: datetime = Field(default_factory=datetime.now, description="When this tab was last updated")


class ClaimConfigTabData(BaseTabData):
    """Tab data for claim configuration."""

    data_type: ReportDataType = Field(default=ReportDataType.CLAIM_CONFIG, description="Type of data in this tab")
    data: Optional[ClaimConfigDB] = Field(default=None, description="Claim configuration data")


class ClaimDataTabData(BaseTabData):
    """Tab data for basic claim information."""

    data_type: ReportDataType = Field(default=ReportDataType.CLAIM_DATA, description="Type of data in this tab")
    data: Optional[Claim] = Field(default=None, description="Basic claim information")


class ClaimMessagesTabData(BaseTabData):
    """Tab data for claim messages."""

    data_type: ReportDataType = Field(default=ReportDataType.CLAIM_MESSAGES, description="Type of data in this tab")
    data: List[LaasMessage] = Field(default=[], description="Messages from the claim")


class ClaimNotesTabData(BaseTabData):
    """Tab data for claim notes."""

    data_type: ReportDataType = Field(default=ReportDataType.CLAIM_NOTES, description="Type of data in this tab")
    data: List[ClaimNote] = Field(default=[], description="Notes associated with the claim")


# Union type for all tab data types
TabData = Union[ClaimConfigTabData, ClaimDataTabData, ClaimMessagesTabData, ClaimNotesTabData]


class ClaimReportData(BaseModel_):
    """Complete data structure for a claim report."""

    claim_id: str = Field(description="ID of the claim")
    partner_id: Optional[str] = Field(default=None, description="Partner ID from claim data")

    # Core data sections
    claim_config: Optional[ClaimConfigDB] = Field(default=None, description="Claim configuration data")
    claim: Optional[Claim] = Field(default=None, description="Basic claim information")
    claim_messages: List[LaasMessage] = Field(default=[], description="Messages from the claim")
    claim_notes: List[ClaimNote] = Field(default=[], description="Notes associated with the claim")
    thread_messages: List[ThreadMessageEnhanced] = Field(default=[], description="Thread messages for the claim")

    # Thread messages mapping for easy lookup
    thread_messages_map: Dict[str, ThreadMessageEnhanced] = Field(default={}, description="Thread messages mapped by message_id for quick lookup")

    # Metadata
    generated_at: datetime = Field(default_factory=datetime.now, description="When this report was generated")
    data_loaded: Dict[ReportDataType, bool] = Field(default_factory=dict, description="Which data types were successfully loaded")
    errors: Dict[ReportDataType, str] = Field(default_factory=dict, description="Errors encountered while loading data")


class ClaimReport(BaseModel_):
    """Complete claim report with metadata and presentation structure."""

    report_id: str = Field(default_factory=lambda: uuid4().hex, description="Unique identifier for this report")
    config: ReportConfig = Field(description="Configuration used to generate this report")
    data: ClaimReportData = Field(description="The report data")
    tabs: List[TabData] = Field(default=[], description="Structured tab data for UI rendering")

    # Report metadata
    generated_at: datetime = Field(default_factory=datetime.now, description="When this report was generated")
    generation_time_seconds: float = Field(default=0.0, description="Time taken to generate the report")
    success: bool = Field(default=True, description="Whether the report was generated successfully")
    error_message: Optional[str] = Field(default=None, description="Overall error message if generation failed")

    def add_tab(self, tab: TabData) -> None:
        """Add a tab to the report."""
        self.tabs.append(tab)

    def get_tab(self, data_type: ReportDataType) -> Optional[TabData]:
        """Get a tab by its data type."""
        return next((tab for tab in self.tabs if tab.data_type == data_type), None)

    def get_summary_stats(self) -> Dict[str, Any]:
        """Get summary statistics for the report."""
        return {
            "total_tabs": len(self.tabs),
            "loaded_tabs": len([tab for tab in self.tabs if tab.status == TabStatus.LOADED]),
            "error_tabs": len([tab for tab in self.tabs if tab.status == TabStatus.ERROR]),
            "empty_tabs": len([tab for tab in self.tabs if tab.status == TabStatus.EMPTY]),
            "total_claim_messages": len(self.data.claim_messages),
            "total_claim_notes": len(self.data.claim_notes),
            "total_thread_messages": len(self.data.thread_messages),
            "has_claim_config": self.data.claim_config is not None,
            "has_claim_data": self.data.claim is not None,
        }


class ReportGenerationResult(BaseModel_):
    """Result of report generation including file paths if applicable."""

    report: ClaimReport = Field(description="The generated report")
    html_content: Optional[str] = Field(default=None, description="HTML content if HTML format was requested")
    json_content: Optional[str] = Field(default=None, description="JSON content if JSON format was requested")
    csv_content: Optional[str] = Field(default=None, description="CSV content if CSV format was requested")
    file_path: Optional[str] = Field(default=None, description="Path to saved report file")
    success: bool = Field(default=True, description="Whether generation was successful")
    error_message: Optional[str] = Field(default=None, description="Error message if generation failed")
