from typing import Dict, List, Optional

from pydantic import BaseModel


class MetricsJobInput(BaseModel):
    partner_id: str
    start_date: str  # YYYY-MM-DD
    end_date: str  # YYYY-MM-DD


class DataLakeQueryResult(BaseModel):
    """Result from data lake query - may be outdated but serves as filter."""

    claim_id: str
    partner_id: str
    last_activity_timestamp: int
    message_count_estimate: int
    stage: Optional[str] = None


class ValidatedClaim(BaseModel):
    """Claim validated via API with real-time data."""

    claim_id: str
    partner_id: str
    stage: str
    total_messages: int
    messages_by_type: Dict[str, int]
    ai_messages: int
    user_messages: int
    lawyer_messages: int
    average_response_time: float
    first_message_time: int
    last_message_time: int
    validation_status: str  # 'validated', 'filtered_out', 'not_found'


class DataLakeStats(BaseModel):
    """Summary statistics from data lake."""

    total_claims: int
    total_messages: int
    ai_messages: int
    user_messages: int
    lawyer_messages: int
    text_messages: int
    image_messages: int
    document_messages: int


class ProcessingStats(BaseModel):
    """Statistics about the processing pipeline."""

    data_lake_candidates: int
    api_validated_claims: int
    filtered_out_claims: int
    not_found_claims: int
    processing_time_data_lake: float
    processing_time_api: float
    processing_time_total: float


class DailyReport(BaseModel):
    date: str
    partner_id: str
    total_active_conversations: int
    total_messages_exchanged: int
    messages_by_type: Dict[str, int]
    average_response_time: float
    conversations_by_stage: Dict[str, int]
    ai_vs_human_messages: Dict[str, int]
    hourly_distribution: Dict[str, int]
    response_time_distribution: Dict[str, int]
    top_active_conversations: List[str]

    # NEW: Processing statistics
    processing_stats: ProcessingStats
    data_lake_stats: Optional[DataLakeStats] = None


class MultiPartnerDailyReport(BaseModel):
    """Combined report for multiple partners."""

    date: str
    partner_reports: List[DailyReport]
    total_partners: int

    @property
    def total_active_conversations(self) -> int:
        """Total active conversations across all partners."""
        return sum(report.total_active_conversations for report in self.partner_reports)

    @property
    def total_messages_exchanged(self) -> int:
        """Total messages across all partners."""
        return sum(report.total_messages_exchanged for report in self.partner_reports)

    @property
    def average_response_time(self) -> float:
        """Weighted average response time across all partners."""
        if not self.partner_reports:
            return 0.0

        total_weighted_time = sum(report.average_response_time * report.total_messages_exchanged for report in self.partner_reports)
        total_messages = self.total_messages_exchanged

        return total_weighted_time / total_messages if total_messages > 0 else 0.0

    @property
    def messages_by_type(self) -> Dict[str, int]:
        """Aggregated messages by type across all partners."""
        aggregated = {}
        for report in self.partner_reports:
            for message_type, count in report.messages_by_type.items():
                aggregated[message_type] = aggregated.get(message_type, 0) + count
        return aggregated

    @property
    def conversations_by_stage(self) -> Dict[str, int]:
        """Aggregated conversations by stage across all partners."""
        aggregated = {}
        for report in self.partner_reports:
            for stage, count in report.conversations_by_stage.items():
                aggregated[stage] = aggregated.get(stage, 0) + count
        return aggregated

    @property
    def ai_vs_human_messages(self) -> Dict[str, int]:
        """Aggregated AI vs human messages across all partners."""
        aggregated = {}
        for report in self.partner_reports:
            for message_type, count in report.ai_vs_human_messages.items():
                aggregated[message_type] = aggregated.get(message_type, 0) + count
        return aggregated
