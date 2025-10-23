"""Schemas for auto abandon claims job."""

from typing import Dict, Optional

from pydantic import BaseModel, Field

from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage


class AbandonmentCandidate(BaseModel):
    """Schema for claims returned from data lake query as abandonment candidates."""

    partner_id: str = Field(..., description="Partner identifier")
    claim_id: str = Field(..., description="Claim identifier")
    stage: str = Field(..., description="Current claim stage")
    status: str = Field(..., description="Claim status")
    ai_enabled: bool = Field(..., description="Whether AI is enabled for this claim")
    last_contact: str = Field(..., description="Last contact timestamp")
    last_message_timestamp: str = Field(..., description="Timestamp of last agent message")
    days_since_last_agent_message: int = Field(..., description="Days since last agent message")


class AbandonmentJobInput(BaseModel):
    """Input for the abandonment process."""

    partner_id: str = Field(..., description="Partner identifier")
    claim_id: str = Field(..., description="Claim identifier")
    current_stage: str = Field(..., description="Current stage before abandonment")
    days_since_last_agent_message: int = Field(..., description="Days without response")
    abandonment_reason: str = Field(..., description="Reason for abandonment")


class AbandonmentJobStats(BaseModel):
    """Statistics for abandonment job execution."""

    total_candidates: int = Field(default=0, description="Total candidates found")
    validated_candidates: int = Field(default=0, description="Candidates validated via API")
    successful_abandonments: int = Field(default=0, description="Claims successfully abandoned")
    failed_abandonments: int = Field(default=0, description="Failed abandonment attempts")
    threshold_reached_count: int = Field(default=0, description="Claims that reached threshold but weren't abandoned (alert_only mode)")


class StageAbandonmentConfig(BaseModel):
    """Configuration for abandonment behavior specific to a claim stage."""

    threshold: int = Field(..., description="Days without response before action")
    auto_abandon_enabled: bool = Field(default=True, description="Whether to actually abandon claims for this stage")
    send_slack_alerts: bool = Field(default=True, description="Whether to send Slack alerts for abandonment")
    alert_threshold_reached: bool = Field(default=False, description="Whether to send alerts when threshold reached but not abandoning")
    abandon_even_with_ai_disabled: bool = Field(default=False, description="Whether to abandon claims even when AI is disabled")


class AbandonmentJobConfig(BaseModel):
    """Configuration for the abandonment job."""

    days_threshold: int = Field(default=5, description="Default days without response before abandonment")
    query_limit: int = Field(default=1000, description="Maximum candidates per execution")
    enabled: bool = Field(default=True, description="Whether the job is enabled")

    # Stage-specific configurations
    stage_configs: Optional[Dict[str, StageAbandonmentConfig]] = Field(None, description="Stage-specific abandonment configurations")

    # Global alert configuration (fallback)
    slack_channel_override: Optional[str] = Field(None, description="Override default Slack channel for alerts")
    alert_frequency_limit: Optional[int] = Field(None, description="Max alerts per claim per day to avoid spam")

    def get_stage_config(self, stage: str) -> StageAbandonmentConfig:
        """Get the configuration for a specific claim stage."""
        if self.stage_configs and stage in self.stage_configs:
            return self.stage_configs[stage]

        # Return default configuration for non-configured stages
        # Default behavior: Alert-only mode for most stages (no auto-abandon)
        return StageAbandonmentConfig(
            threshold=5,  # Standard 5-day threshold for all stages
            auto_abandon_enabled=False,  # Alert-only mode by default
            send_slack_alerts=False,  # No abandonment alerts (since not abandoning)
            alert_threshold_reached=True,  # Send threshold alerts for manual review
        )

    def get_threshold_for_stage(self, stage: str) -> int:
        """Get the threshold days for a specific claim stage."""
        stage_config = self.get_stage_config(stage)
        return stage_config.threshold

    def get_all_stage_thresholds(self) -> Dict[str, int]:
        """Get all stage thresholds as a complete mapping."""
        # Default thresholds for all stages
        all_stages = {stage.value: self.days_threshold for stage in ClaimStage}

        # Override with specific stage configs if configured
        if self.stage_configs:
            for stage_name, stage_config in self.stage_configs.items():
                all_stages[stage_name] = stage_config.threshold

        return all_stages

    def should_auto_abandon_stage(self, stage: str) -> bool:
        """Check if claims should be auto-abandoned for this stage."""
        stage_config = self.get_stage_config(stage)
        return stage_config.auto_abandon_enabled

    def should_send_alerts_for_stage(self, stage: str) -> bool:
        """Check if alerts should be sent for this stage."""
        stage_config = self.get_stage_config(stage)
        return stage_config.send_slack_alerts or stage_config.alert_threshold_reached

    def is_alert_only_mode_for_stage(self, stage: str) -> bool:
        """Check if stage is running in alert-only mode."""
        stage_config = self.get_stage_config(stage)
        return not stage_config.auto_abandon_enabled
