import random
import time
from datetime import datetime
from typing import Dict, List, Optional, Union
from uuid import UUID

from pydantic import Field, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas.base import BaseModel_, DynamoItem
from lexter_copilot.services.benefits.schemas import BenefitClassificationItem
from lexter_copilot.services.claim_configs import keys
from lexter_copilot.services.claim_configs.functions.analyze_conversation import ConversationAnalysisResult
from lexter_copilot.services.claim_configs.functions.classify_applicant_persona import ApplicantPersonaResult
from lexter_copilot.services.claim_configs.functions.classify_legal_context import LegalContextResult

PERSONAS = [
    "camila_acolhedora",
    "diego_proximo",
    "marina_estrategista",
    "roberto_tecnico",

]


def get_random_persona():
    return random.choice(PERSONAS)


class VoiceConfig(BaseModel_):
    """Voice configuration for claim processing"""

    language_code: str = Field("pt-BR")
    name: str = "pt-BR-Standard-C"


class AudioConfig(BaseModel_):
    """Audio configuration for claim processing"""

    audio_encoding: str = Field("OGG_OPUS")
    effects_profile_id: list = Field(["telephony-class-application"])


class StageStatus(BaseModel_, extra="allow"):
    """Stage status configuration"""

    stage: str
    order: int = Field(default_factory=lambda: int(time.time()))
    content: str


# Assistant Persona Schema


class AssistantPersona(BaseModel_):
    """Simplified assistant persona configuration"""

    name: str = Field(description="Display name of the persona")
    description: str = Field(description="Brief description of the persona and their role")
    behavior_instructions: str = Field(description="Clear instructions on how the assistant should behave and communicate")


class ClaimConfig(BaseModel_):
    """Base claim config model for API responses"""

    partner_id: str
    claim_id: Union[str, UUID]
    prefers_audio: bool = False
    current_agent_name: Optional[str] = None
    assistant_persona: str = Field(default_factory=get_random_persona, description="Assigned assistant persona for the conversation")
    benefit_classifications: List[BenefitClassificationItem] = Field(default_factory=list)
    voice_config: VoiceConfig = Field(default_factory=lambda: VoiceConfig.model_validate({}))
    audio_config: AudioConfig = Field(default_factory=lambda: AudioConfig.model_validate({}))
    created_at: datetime = Field(default_factory=datetime.now)
    dynamic_status_by_stage: Dict[str, StageStatus] = Field(default_factory=dict)

    # Classification results as single objects
    conversation_analysis: Optional[ConversationAnalysisResult] = Field(default=None)
    legal_context_classification: Optional[LegalContextResult] = Field(default=None)
    applicant_persona_classification: Optional[ApplicantPersonaResult] = Field(default=None)


class ClaimConfigDB(ClaimConfig, DynamoItem):
    """Claim config model for database storage"""

    @model_validator(mode="after")
    def _set_keys(self) -> "ClaimConfigDB":
        """Ensures that PK, SK, GSI1_PK, and GSI1_SK are set correctly using new keys."""
        claim_keys = keys.claim_config_new(claim_id=self.claim_id, timestamp=self.created_at)
        self.pk = claim_keys[PK]
        self.sk = claim_keys[SK]
        self.gsi1_pk = claim_keys[GSI1_PK]
        self.gsi1_sk = claim_keys[GSI1_SK]
        return self


class GuidelineByStage(BaseModel_):
    """Schema for guideline by stage configuration"""

    id: str = Field(description="Unique identifier for the guideline")
    benefit: str = Field(description="Benefit type from BenefitType enum")
    stage: str = Field(description="Claim stage from ClaimStage enum")
    guideline: str = Field(description="Detailed guideline text for this type and stage")
    additional_guideline: str = Field(description="Additional detailed guideline text for this type and stage")


class UpdateCurrentAgentRequest(BaseModel_):
    """Request schema for updating current agent"""

    current_agent_name: str = Field(description="Name of the current agent")


class UpdatePrefersAudioRequest(BaseModel_):
    """Request schema for updating prefers audio setting"""

    prefers_audio: bool = Field(description="Whether the user prefers audio communication")


class UpdateVoiceConfigRequest(BaseModel_):
    """Request schema for updating voice configuration"""

    language_code: Optional[str] = Field(None, description="Language code for voice")
    name: Optional[str] = Field(None, description="Voice name")


class UpdateAudioConfigRequest(BaseModel_):
    """Request schema for updating audio configuration"""

    audio_encoding: Optional[str] = Field(None, description="Audio encoding format")
    effects_profile_id: Optional[list] = Field(None, description="Effects profile ID list")


class UpdateBenefitsRequest(BaseModel_):
    """Request schema for updating benefits list"""

    benefit_classifications: List[BenefitClassificationItem] = Field(description="List of classified benefits for the claim")


class UpdateAssistantPersonaRequest(BaseModel_):
    """Request schema for updating assistant persona"""

    assistant_persona: str = Field(description="Assigned assistant persona for the conversation")
