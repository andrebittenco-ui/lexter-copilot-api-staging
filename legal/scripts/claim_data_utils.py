"""
Utilitários para extração e manipulação de dados de claims.

Este módulo fornece funções reutilizáveis para trabalhar com dados de claims
usando as classes de memory do sistema Lexter.
"""

from typing import Any, Dict, List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.services.partner_configs.crud import get_partner_config


class ClaimDataExtractor:
    """
    Classe para extração estruturada de dados de claims.

    Esta classe encapsula toda a lógica de inicialização e carregamento
    das memory pieces, fornecendo uma interface simples para extrair dados.
    """

    def __init__(self, claim_id: str):
        """
        Inicializa o extrator para uma claim específica.

        Args:
            claim_id: ID da claim para extrair dados
        """
        self.claim_id = claim_id
        self.partner_id: Optional[str] = None
        self.claim_mem: Optional[ClaimMemoryPiece] = None
        self.laas_messages_mem: Optional[LaasMessagesMemoryPiece] = None
        self.claim_cfg_mem: Optional[ClaimCfgMemoryPiece] = None
        self._is_loaded = False

    def load_data(self) -> None:
        """
        Carrega todos os dados necessários das memory pieces.

        Raises:
            Exception: Se houver erro ao carregar os dados
        """
        if self._is_loaded:
            logger.debug("Dados já carregados, pulando carregamento")
            return

        try:
            logger.info(f"Carregando dados para claim: {self.claim_id}")

            # 1. Obter dados básicos da claim
            claim = laas_client.get_claim(self.claim_id)
            self.partner_id = claim.partner_id

            # 2. Obter configuração do partner
            partner_config = get_partner_config(self.partner_id)

            # 3. Inicializar memory pieces
            common_params = {
                "partner_id": self.partner_id,
                "claim_id": self.claim_id,
            }

            self.claim_mem = ClaimMemoryPiece(**common_params)
            self.laas_messages_mem = LaasMessagesMemoryPiece(**common_params)
            self.claim_cfg_mem = ClaimCfgMemoryPiece(
                **common_params,
                claim_mem=self.claim_mem,
                laas_messages_mem=self.laas_messages_mem,
                partner_config=partner_config,
            )

            # 4. Carregar dados
            logger.debug("Carregando dados das memory pieces...")
            self.claim_mem.load()
            self.laas_messages_mem.load()
            self.claim_cfg_mem.load()

            self._is_loaded = True
            logger.info("Dados carregados com sucesso")

        except Exception as e:
            logger.error(f"Erro ao carregar dados: {e}")
            raise

    def get_basic_info(self) -> Dict[str, Any]:
        """
        Retorna informações básicas da claim.

        Returns:
            Dicionário com informações básicas
        """
        if not self._is_loaded:
            self.load_data()

        claim = self.claim_mem.claim
        return {
            "claim_id": self.claim_id,
            "partner_id": self.partner_id,
            "type": claim.type,
            "benefit": claim.benefit,
            "stage": claim.stage,
            "status": claim.status,
            "requester_name": claim.requester.name if claim.requester else None,
        }

    def get_conversation_stats(self) -> Dict[str, Any]:
        """
        Retorna estatísticas da conversa.

        Returns:
            Dicionário com estatísticas da conversa
        """
        if not self._is_loaded:
            self.load_data()

        return self.laas_messages_mem.conversation_summary

    def get_message_analysis(self) -> Dict[str, Any]:
        """
        Retorna análise detalhada das mensagens.

        Returns:
            Dicionário com análise das mensagens
        """
        if not self._is_loaded:
            self.load_data()

        groups_analysis = self.laas_messages_mem.get_consecutive_message_groups_analysis()

        return {
            "total_messages": len(self.laas_messages_mem.laas_messages),
            "consecutive_analysis": {
                "side": groups_analysis.side,
                "total_messages": groups_analysis.total_messages,
                "total_groups": groups_analysis.total_groups,
                "duration_minutes": groups_analysis.total_duration_minutes,
                "message_density": groups_analysis.message_density,
                "is_high_frequency": groups_analysis.is_high_frequency,
                "severity_score": groups_analysis.severity_score,
            },
            "insights": self.laas_messages_mem.get_conversation_insights_only(),
        }

    def get_formatted_messages(self, last_n: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Retorna mensagens formatadas para uso em LLM.

        Args:
            last_n: Número de últimas mensagens a retornar (None = todas)

        Returns:
            Lista de mensagens formatadas
        """
        if not self._is_loaded:
            self.load_data()

        return self.laas_messages_mem.get_formatted_chat_history(last_n_messages=last_n)

    def get_complete_extraction(self) -> Dict[str, Any]:
        """
        Retorna extração completa de todos os dados.

        Returns:
            Dicionário com todos os dados extraídos
        """
        if not self._is_loaded:
            self.load_data()

        return {
            "basic_info": self.get_basic_info(),
            "conversation_stats": self.get_conversation_stats(),
            "message_analysis": self.get_message_analysis(),
            "formatted_content": {
                "claim_info": self.claim_mem.get_info(),
                "config_info": self.claim_cfg_mem.get_info(),
                "messages_info": self.laas_messages_mem.get_info(),
            },
            "technical_data": {
                "last_user_msg_id": self.laas_messages_mem.last_user_msg_id,
                "media_docs_count": len(self.laas_messages_mem.media_docs_texts_map),
                "doc_id_map_count": len(self.laas_messages_mem.doc_id_map),
            },
        }


def quick_extract_claim_summary(claim_id: str) -> Dict[str, Any]:
    """
    Função utilitária para extração rápida de resumo da claim.

    Args:
        claim_id: ID da claim

    Returns:
        Dicionário com resumo da claim
    """
    extractor = ClaimDataExtractor(claim_id)
    extractor.load_data()

    basic_info = extractor.get_basic_info()
    stats = extractor.get_conversation_stats()

    return {
        "claim_id": claim_id,
        "type": basic_info.get("type"),
        "stage": basic_info.get("stage"),
        "status": basic_info.get("status"),
        "total_messages": stats.get("total_messages", 0),
        "last_message_role": stats.get("last_message_role"),
        "is_reinforcement": stats.get("is_reinforcement", False),
        "consecutive_side": stats.get("last_consecutive_message_side"),
        "consecutive_count": stats.get("last_consecutive_message_count", 0),
    }


def get_claims_batch_summary(claim_ids: List[str]) -> List[Dict[str, Any]]:
    """
    Extrai resumo de múltiplas claims.

    Args:
        claim_ids: Lista de IDs das claims

    Returns:
        Lista com resumos das claims
    """
    summaries = []

    for claim_id in claim_ids:
        try:
            summary = quick_extract_claim_summary(claim_id)
            summaries.append(summary)
            logger.info(f"Resumo extraído para claim {claim_id}")
        except Exception as e:
            logger.error(f"Erro ao extrair resumo da claim {claim_id}: {e}")
            summaries.append(
                {
                    "claim_id": claim_id,
                    "error": str(e),
                }
            )

    return summaries


def analyze_conversation_behavior(claim_id: str) -> Dict[str, Any]:
    """
    Analisa comportamento da conversa de uma claim específica.

    Args:
        claim_id: ID da claim

    Returns:
        Dicionário com análise de comportamento
    """
    extractor = ClaimDataExtractor(claim_id)
    extractor.load_data()

    analysis = extractor.get_message_analysis()
    consecutive = analysis["consecutive_analysis"]

    # Classificar severidade
    severity = consecutive["severity_score"]
    if severity >= 30:
        severity_level = "ALTA"
        severity_color = "🔴"
    elif severity >= 15:
        severity_level = "MODERADA"
        severity_color = "🟡"
    elif severity >= 5:
        severity_level = "BAIXA"
        severity_color = "🟢"
    else:
        severity_level = "NORMAL"
        severity_color = "⚪"

    return {
        "claim_id": claim_id,
        "behavior_analysis": {
            "severity_score": severity,
            "severity_level": severity_level,
            "severity_indicator": severity_color,
            "is_problematic": severity >= 15,
            "consecutive_messages": consecutive["total_messages"],
            "message_side": consecutive["side"],
            "is_high_frequency": consecutive["is_high_frequency"],
            "density": consecutive["message_density"],
        },
        "recommendations": _get_behavior_recommendations(consecutive, severity),
    }


def _get_behavior_recommendations(consecutive: Dict[str, Any], severity: float) -> List[str]:
    """
    Gera recomendações baseadas na análise de comportamento.

    Args:
        consecutive: Dados de análise consecutiva
        severity: Score de severidade

    Returns:
        Lista de recomendações
    """
    recommendations = []

    if severity >= 30:
        recommendations.append("⚠️ Atenção urgente necessária - comportamento altamente problemático")
        recommendations.append("📞 Considerar contato telefônico direto")

    if consecutive["side"] == "office" and consecutive["total_messages"] >= 3:
        recommendations.append("🛑 Evitar enviar mais mensagens consecutivas")
        recommendations.append("⏰ Aguardar resposta do cliente antes de prosseguir")

    if consecutive["is_high_frequency"]:
        recommendations.append("🚨 Mensagens enviadas em alta frequência - revisar abordagem")

    if severity >= 15:
        recommendations.append("📋 Documentar padrão de comportamento")
        recommendations.append("👥 Considerar escalação para supervisor")

    if not recommendations:
        recommendations.append("✅ Comportamento dentro do esperado")

    return recommendations


# Exemplo de uso
if __name__ == "__main__":
    # Teste básico
    claim_id = "example_claim_id"

    try:
        # Usar a classe extrator
        extractor = ClaimDataExtractor(claim_id)
        basic_info = extractor.get_basic_info()
        print(f"Informações básicas: {basic_info}")

        # Usar função utilitária
        summary = quick_extract_claim_summary(claim_id)
        print(f"Resumo rápido: {summary}")

        # Analisar comportamento
        behavior = analyze_conversation_behavior(claim_id)
        print(f"Análise de comportamento: {behavior}")

    except Exception as e:
        print(f"Erro no teste: {e}")
