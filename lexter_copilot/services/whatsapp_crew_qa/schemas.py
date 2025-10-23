from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Union
from uuid import UUID

from pydantic import Field, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas.base import BaseModel_, DynamoItem
from lexter_copilot.services.whatsapp_crew_qa import keys


class QAIssueType(str, Enum):
    """Types of QA issues that can be detected."""

    REPETITIVE_RESPONSE = "repetitive_response"
    UNAVAILABLE_SERVICE = "unavailable_service"
    INAPPROPRIATE_TONE = "inappropriate_tone"
    MISSING_INFORMATION = "missing_information"
    GENERIC_RESPONSE = "generic_response"


class QAIssueSeverity(str, Enum):
    """Severity levels for QA issues."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ToneQuality(str, Enum):
    """Overall tone quality assessment."""

    EXCELLENT = "excellent"  # Tom perfeitamente adequado para WhatsApp jurídico - acolhedor, profissional e empático
    GOOD = "good"  # Tom apropriado com pequenos ajustes necessários
    ADEQUATE = "adequate"  # Tom neutro, funcionalmente correto mas pode melhorar
    POOR = "poor"  # Tom inadequado - muito formal, informal ou sem empatia
    CRITICAL = "critical"  # Tom completamente inadequado - hostil, desrespeitoso ou extremamente inapropriado


class EmpathyLevel(str, Enum):
    """Empathy level in communication."""

    EXCELLENT = "excellent"  # Demonstra compreensão profunda, reconhece preocupações, linguagem muito acolhedora
    GOOD = "good"  # Mostra empatia adequada, reconhece situação do cliente
    ADEQUATE = "adequate"  # Empatia básica presente, mas pode ser mais acolhedor
    POOR = "poor"  # Pouca empatia, respostas mecânicas ou frias
    CRITICAL = "critical"  # Sem empatia, respostas que ignoram ou minimizam preocupações do cliente


class ProfessionalismLevel(str, Enum):
    """Professionalism level in communication."""

    EXCELLENT = "excellent"  # Linguagem clara, objetiva, adequada ao contexto jurídico, sem jargão excessivo
    GOOD = "good"  # Profissionalismo adequado com linguagem apropriada
    ADEQUATE = "adequate"  # Profissional mas pode ser mais claro ou menos formal
    POOR = "poor"  # Linguagem inadequada - muito casual ou excessivamente formal
    CRITICAL = "critical"  # Linguagem completamente inapropriada - gírias, informalidade excessiva ou formalidade arcaica


class RepetitionLevel(str, Enum):
    """Level of repetitive responses detected."""

    NONE = "none"  # Sem repetições problemáticas detectadas
    LOW = "low"  # Algumas repetições menores, personalização adequada
    MODERATE = "moderate"  # Repetições evidentes mas controláveis, templates sendo reusados
    HIGH = "high"  # Muitas repetições, falta de personalização significativa
    CRITICAL = "critical"  # Repetições excessivas, respostas idênticas ou quase idênticas frequentes


class SimilarityAssessment(str, Enum):
    """Assessment of message similarity patterns."""

    DIVERSE = "diverse"  # Mensagens bem diversificadas e personalizadas
    VARIED = "varied"  # Boa variação com alguns padrões esperados
    SIMILAR = "similar"  # Similaridades evidentes mas aceitáveis
    REPETITIVE = "repetitive"  # Padrões repetitivos problemáticos
    IDENTICAL = "identical"  # Mensagens idênticas ou quase idênticas


class ServiceMentionSeverity(str, Enum):
    """Severity of unavailable service mentions."""

    NONE = "none"  # Nenhum serviço indisponível mencionado
    LOW = "low"  # Menções menores de serviços não críticos
    MODERATE = "moderate"  # Algumas menções de serviços importantes mas não críticos
    HIGH = "high"  # Menções de serviços importantes ou múltiplas menções
    CRITICAL = "critical"  # Menções de serviços críticos (médicos, garantias irreais) ou muitas menções


class QAAnalysisFilter(BaseModel_):
    """Filter parameters for querying QA analyses."""

    partner_id: Optional[str] = None
    claim_id: Optional[Union[str, UUID]] = None
    issue_types: Optional[List[QAIssueType]] = None
    severity_levels: Optional[List[QAIssueSeverity]] = None
    min_quality_score: Optional[float] = None
    max_quality_score: Optional[float] = None
    date_start: Optional[datetime] = None
    date_end: Optional[datetime] = None
    agent_names: Optional[List[str]] = None


class QAAnalysisSummary(BaseModel_):
    """Summary statistics for QA analyses."""

    total_analyses: int
    total_issues: int
    avg_quality_score: float
    issue_type_distribution: Dict[QAIssueType, int]
    severity_distribution: Dict[QAIssueSeverity, int]
    agent_performance: Dict[str, Dict[str, float]]  # agent_name -> metrics
    trend_data: Dict[str, List[float]]  # date -> scores for trending


# Database storage models for individual analysis results
class ToneAnalysisDB(BaseModel_, DynamoItem):
    """Database model for tone analysis results."""

    claim_id: Union[str, UUID]
    partner_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    overall_tone_quality: ToneQuality = Field(description="Overall tone quality assessment")
    empathy_level: EmpathyLevel = Field(description="Empathy level in communication")
    professionalism_level: ProfessionalismLevel = Field(description="Professionalism level in communication")
    tone_insights: List[str] = Field(default_factory=list)
    analysis_summary: str = Field(default="")

    @model_validator(mode="after")
    def _set_keys(self) -> "ToneAnalysisDB":
        """Set DynamoDB keys."""
        qa_keys = keys.qa_analysis(self.partner_id, self.claim_id, self.timestamp)
        self.pk = f"{qa_keys[PK]}#TONE"
        self.sk = qa_keys[SK]
        self.gsi1_pk = f"{qa_keys[GSI1_PK]}#TONE"
        self.gsi1_sk = qa_keys[GSI1_SK]
        return self


class RepetitiveAnalysisDB(BaseModel_, DynamoItem):
    """Database model for repetitive analysis results."""

    claim_id: Union[str, UUID]
    partner_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    repetition_level: RepetitionLevel = Field(description="Level of repetitive responses detected")
    similarity_assessment: SimilarityAssessment = Field(description="Assessment of message similarity patterns")
    repetitive_pairs_found: int = Field(description="Number of repetitive message pairs found")
    patterns_detected: List[str] = Field(default_factory=list, description="Common patterns found in messages")
    analysis_summary: str = Field(default="")

    @model_validator(mode="after")
    def _set_keys(self) -> "RepetitiveAnalysisDB":
        """Set DynamoDB keys."""
        qa_keys = keys.qa_analysis(self.partner_id, self.claim_id, self.timestamp)
        self.pk = f"{qa_keys[PK]}#REPETITIVE"
        self.sk = qa_keys[SK]
        self.gsi1_pk = f"{qa_keys[GSI1_PK]}#REPETITIVE"
        self.gsi1_sk = qa_keys[GSI1_SK]
        return self


class UnavailableServicesAnalysisDB(BaseModel_, DynamoItem):
    """Database model for unavailable services analysis results."""

    claim_id: Union[str, UUID]
    partner_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    service_mention_severity: ServiceMentionSeverity = Field(description="Severity of unavailable service mentions")
    unavailable_services_found: int = Field(description="Number of unavailable service mentions found")
    services_mentioned: List[str] = Field(default_factory=list, description="List of service types mentioned")
    service_categories: Dict[str, int] = Field(default_factory=dict, description="Count by service category")
    analysis_summary: str = Field(default="")

    @model_validator(mode="after")
    def _set_keys(self) -> "UnavailableServicesAnalysisDB":
        """Set DynamoDB keys."""
        qa_keys = keys.qa_analysis(self.partner_id, self.claim_id, self.timestamp)
        self.pk = f"{qa_keys[PK]}#UNAVAILABLE_SERVICES"
        self.sk = qa_keys[SK]
        self.gsi1_pk = f"{qa_keys[GSI1_PK]}#UNAVAILABLE_SERVICES"
        self.gsi1_sk = qa_keys[GSI1_SK]
        return self
