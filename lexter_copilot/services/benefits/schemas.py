"""Pydantic models for Benefits service."""

from datetime import datetime
from typing import List, Optional, Tuple

from pydantic import Field

from lexter_copilot.schemas.base import BaseModel_
from lexter_copilot.services.benefits.enums import BenefitCategory, ConfidenceLevel


class Benefit(BaseModel_):
    """Configuração geral de um tipo de benefício."""

    id: str  # Identificador único
    name: str  # Nome do benefício (ex: "Benefício de Prestação Continuada")
    description: str  # Descrição geral do benefício
    category: BenefitCategory  # Categoria (previdenciario, civil, trabalhista, etc.)
    first_benefit_stage_id: str  # ID da primeira etapa do fluxo deste benefício
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class DueDateConfig(BaseModel_):
    """Configuração do due date da tarefa inicial."""

    business_days_from_now: int = 5  # Dias úteis a partir de hoje para o vencimento (padrão: 5)
    time_of_day: Tuple[int, int] = (10, 0)  # Horário do vencimento (hora, minuto, padrão: 10:00)
    time_zone: str = "America/Sao_Paulo"  # Fuso horário do vencimento (padrão: America/Sao_Paulo)


class BenefitStageInitialRequiredTask(BaseModel_):
    """Tarefa inicial para uma combinação específica de benefício + etapa."""

    title: str  # Título da tarefa
    description: str  # Descrição da tarefa
    priority: str  # Prioridade da tarefa (ex: "LOW", "MEDIUM", "HIGH", "URGENT")
    due_date_config: Optional[DueDateConfig] = None  # Configuração do due date - Caso não seja informado, a tarefa não terá um due date


class BenefitStage(BaseModel_):
    """Configuração de diretrizes e tarefas para uma combinação benefício + etapa."""

    id: str  # Identificador único
    benefit_id: str  # ID do benefício
    stage: str  # Etapa do claim (ex: "SCREENING", "QUALIFICATION", etc.)
    next_benefit_stage_id: Optional[str] = None  # ID da próxima etapa do benefício
    guideline: str  # Diretrizes e tarefas para esta combinação
    initial_required_tasks: List[BenefitStageInitialRequiredTask] = []  # Tarefas necessárias para a etapa
    # initial_required_documents: List[BenefitStageInitialRequiredDocument] = []  # Documentos necessários para a etapa
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class BenefitClassificationItem(BaseModel_):
    """Item individual de classificação de benefício."""

    benefit_id: str  # ID do benefício identificado
    confidence: ConfidenceLevel  # Nível de confiança na classificação
    reasoning: str  # Justificativa da classificação


class MultiBenefitClassificationResult(BaseModel_, extra="allow"):
    """Resultado da classificação multiclasse de benefícios."""

    classifications: List[BenefitClassificationItem] = []  # Lista de classificações (pode ser vazia)
    primary_benefit_id: Optional[str] = None  # ID do benefício com maior confiança (opcional se lista vazia)
    context_analysis: str  # Análise do contexto das mensagens
    potential_conflicts: List[str] = []
