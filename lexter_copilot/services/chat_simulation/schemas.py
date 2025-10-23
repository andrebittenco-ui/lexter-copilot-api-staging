"""Schemas for chat simulation service.

This module defines pure data models for simulating conversations between AI agents
and simulated users for testing and validation purposes.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from lexter_copilot.external_services.laas_core.schemas.claims import BenefitType, Claim, ClaimStage, ClaimType
from lexter_copilot.schemas.base import BaseModel_
from lexter_copilot.services.claim_configs.schemas import ClaimConfigDB


class UserSimulatorAgent(BaseModel):
    """Configuration for the user simulator agent."""

    background: str = Field(description="Contexto/persona do usuário - quem é, idade, situação, etc.")
    objective: str = Field(description="Objetivo principal da conversa - o que o usuário quer alcançar")
    model: str = Field(default="gpt-4.1", description="Modelo LLM para geração de respostas do usuário")
    max_tokens: int = Field(default=300, description="Máximo de tokens por resposta do usuário")
    temperature: float = Field(default=0.3, description="Temperatura para controlar criatividade das respostas")
    additional_instructions: Optional[str] = Field(default=None, description="Instruções adicionais específicas para o comportamento do usuário")


class SimulationConfig(BaseModel):
    """Configuração da simulação de conversa."""

    claim_id: Optional[str] = Field(default=None, description="ID do claim para a simulação (se None, será criado automaticamente)")
    partner_id: Optional[str] = Field(default=None, description="ID do partner (obrigatório junto com partner_channel_id se claim_id não fornecido)")
    partner_channel_id: Optional[str] = Field(default=None, description="ID do partner channel (obrigatório junto com partner_id se claim_id não fornecido)")
    auto_create_claim: bool = Field(default=True, description="Se deve criar claim automaticamente quando claim_id não fornecido")
    requester_name: Optional[str] = Field(default=None, description="Nome do requerente para criação automática de claim")
    requester_phone: Optional[str] = Field(default=None, description="Telefone do requerente para criação automática de claim")
    claim_type: ClaimType = Field(default=ClaimType.OTHER, description="Tipo do claim para criação automática")
    benefit_type: BenefitType = Field(default=BenefitType.OTHER, description="Tipo do benefício para criação automática")
    user_agent: UserSimulatorAgent = Field(description="Configuração do agente usuário")
    max_turns: int = Field(default=20, description="Máximo de turnos (mensagens do usuário) na conversa")
    reset_claim: bool = Field(default=True, description="Se deve resetar o claim antes da simulação")
    initial_user_message: Optional[str] = Field(default=None, description="Mensagem inicial do usuário (se None, será gerada automaticamente)")
    simulation_speed: float = Field(default=1.0, description="Multiplicador de velocidade (delay entre mensagens)")
    timeout_seconds: int = Field(default=300, description="Timeout total da simulação em segundos")
    save_results: bool = Field(default=True, description="Se deve salvar os resultados em arquivo")

    def should_create_claim(self) -> bool:
        """Verifica se deve criar um claim automaticamente."""
        return not self.claim_id and self.auto_create_claim and self.partner_id and self.partner_channel_id


class ConversationTurn(BaseModel_):
    """Representa um turno da conversa (mensagem do usuário + resposta do agente)."""

    turn_number: int = Field(description="Número do turno na conversa")
    user_message: str = Field(description="Mensagem enviada pelo usuário simulado")
    timestamp: datetime = Field(default_factory=datetime.now, description="Timestamp do turno")
    success: bool = Field(default=True, description="Se o turno foi executado com sucesso")
    error: Optional[str] = Field(default=None, description="Erro ocorrido durante o turno (se houver)")
    duration_seconds: float = Field(default=0.0, description="Duração do processamento deste turno")

    # Claim stage tracking
    claim_stage_before: Optional[ClaimStage] = Field(default=None, description="Stage do claim antes do turno")
    claim_stage_after: Optional[ClaimStage] = Field(default=None, description="Stage do claim após o turno")

    # Essential state snapshots for analysis
    claim: Optional[Claim] = Field(default=None, description="Snapshot dos dados do claim capturados da memória do agente")
    claim_config: Optional[ClaimConfigDB] = Field(default=None, description="Snapshot da configuração do claim capturada da memória do agente")

    # Note: Messages, tasks, and notes are not captured per-turn since they can be fetched
    # directly from the database using claim_id and message_id for analysis


class SimulationResult(BaseModel_):
    """Resultado completo de uma simulação de conversa."""

    simulation_id: str = Field(default_factory=lambda: uuid4().hex, description="ID único da simulação")
    config: SimulationConfig = Field(description="Configuração usada na simulação")
    turns: List[ConversationTurn] = Field(default=[], description="Lista de turnos da conversa")
    total_turns: int = Field(default=0, description="Número total de turnos executados")
    success: bool = Field(default=False, description="Se a simulação foi concluída com sucesso")
    start_time: datetime = Field(default_factory=datetime.now, description="Timestamp de início da simulação")
    end_time: Optional[datetime] = Field(default=None, description="Timestamp de fim da simulação")
    duration_seconds: float = Field(default=0.0, description="Duração total da simulação")
    summary: str = Field(default="", description="Resumo dos resultados da simulação")
    error: Optional[str] = Field(default=None, description="Erro geral da simulação (se houver)")

    def add_turn(self, turn: ConversationTurn) -> None:
        """Adiciona um turno à simulação."""
        self.turns.append(turn)
        self.total_turns = len(self.turns)

    def finalize(self, success: bool = True, error: Optional[str] = None) -> None:
        """Finaliza a simulação com timestamps e resumo."""
        self.end_time = datetime.now()
        self.success = success
        self.error = error

        if self.end_time and self.start_time:
            self.duration_seconds = (self.end_time - self.start_time).total_seconds()

        # Gerar resumo
        if self.turns:
            successful_turns = len([t for t in self.turns if t.success])
            self.summary = (
                f"Simulação {'bem-sucedida' if success else 'falhou'}: "
                f"{successful_turns}/{self.total_turns} turnos executados com sucesso em "
                f"{self.duration_seconds:.1f}s"
            )
            if error:
                self.summary += f". Erro: {error}"
        else:
            self.summary = "Simulação não iniciada ou sem turnos executados"

    def get_conversation_history(self) -> List[Dict[str, Any]]:
        """Extrai o histórico da conversa em formato estruturado."""
        history = []

        for turn in self.turns:
            # Adiciona mensagem do usuário
            history.append({"role": "user", "content": turn.user_message, "timestamp": turn.timestamp.isoformat(), "turn": turn.turn_number})

            # Adiciona resposta do agente (se houver)
            if turn.success:
                history.append(
                    {"role": "assistant", "content": "Agent response processed", "timestamp": turn.timestamp.isoformat(), "turn": turn.turn_number}
                )

        return history

    def get_final_turn_data(self) -> Optional[ConversationTurn]:
        """Get the data from the last successful turn."""
        for turn in reversed(self.turns):
            if turn.success:
                return turn
        return None
