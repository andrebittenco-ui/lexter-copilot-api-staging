"""
Schemas para o serviço de análise de claims.
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ReportType(str, Enum):
    """Tipos de relatórios que podem ser gerados."""

    DAILY_MORNING = "DAILY_MORNING"  # Resumo matinal (últimas 8h)
    DAILY_AFTERNOON = "DAILY_AFTERNOON"  # Resumo vespertino (últimas 12h)
    HOURLY_PEAK = "HOURLY_PEAK"  # Alerta de pico de volume
    WEEKLY_SUMMARY = "WEEKLY_SUMMARY"  # Retrospectiva semanal


class ClaimTypeStats(BaseModel):
    """Estatísticas por tipo de claim."""

    name: str = Field(..., description="Nome do tipo de claim")
    count: int = Field(..., description="Número de claims deste tipo")
    percentage: float = Field(..., description="Percentual do total")


class SourceStats(BaseModel):
    """Estatísticas por origem dos claims."""

    source: str = Field(..., description="Origem do claim (WhatsApp, Site, etc.)")
    count: int = Field(..., description="Número de claims desta origem")
    percentage: float = Field(..., description="Percentual do total")


class HourlyDistribution(BaseModel):
    """Distribuição de claims por hora."""

    hour: int = Field(..., description="Hora do dia (0-23)")
    count: int = Field(..., description="Número de claims nesta hora")


class ClaimsAnalysisStats(BaseModel):
    """Estatísticas consolidadas de análise de claims."""

    total_claims: int = Field(..., description="Total de claims no período")
    period_start: datetime = Field(..., description="Início do período analisado")
    period_end: datetime = Field(..., description="Fim do período analisado")
    claim_types: List[ClaimTypeStats] = Field(default_factory=list, description="Estatísticas por tipo")
    sources: List[SourceStats] = Field(default_factory=list, description="Estatísticas por origem")
    hourly_distribution: List[HourlyDistribution] = Field(default_factory=list, description="Distribuição por hora")
    peak_hour: Optional[int] = Field(default=None, description="Hora de maior volume")
    peak_count: Optional[int] = Field(default=None, description="Número de claims no pico")
    interesting_facts: List[str] = Field(default_factory=list, description="Fatos interessantes identificados")


class AnalysisMessage(BaseModel):
    """Mensagem de análise gerada."""

    title: str = Field(..., description="Título da mensagem")
    content: str = Field(..., description="Conteúdo principal da mensagem")
    report_type: ReportType = Field(..., description="Tipo de relatório")
    generation_timestamp: datetime = Field(..., description="Timestamp de geração")
    stats_used: Optional[ClaimsAnalysisStats] = Field(default=None, description="Estatísticas utilizadas")
    engagement_level: float = Field(..., description="Nível de engajamento aplicado (0.0-1.0)")


class ClaimsReportResult(BaseModel):
    """Resultado da geração de relatório."""

    partner_id: str = Field(..., description="ID do parceiro")
    report_type: ReportType = Field(..., description="Tipo de relatório gerado")
    generation_timestamp: datetime = Field(..., description="Timestamp de geração")
    message: Optional[AnalysisMessage] = Field(default=None, description="Mensagem gerada")
    slack_sent: bool = Field(default=False, description="Se foi enviado para Slack")
    slack_channel: Optional[str] = Field(default=None, description="Canal onde foi enviado")
    stats: Optional[ClaimsAnalysisStats] = Field(default=None, description="Estatísticas utilizadas")
    processing_time_seconds: float = Field(..., description="Tempo de processamento")
    success: bool = Field(..., description="Se a operação foi bem sucedida")
    error_message: Optional[str] = Field(default=None, description="Mensagem de erro se houver")
    generator_version: str = Field(default="1.0.0", description="Versão do gerador")
