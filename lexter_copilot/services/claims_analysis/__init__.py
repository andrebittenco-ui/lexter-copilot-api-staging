"""
Serviço de Análise de Claims

Este serviço analisa claims em triagem (stage SCREENING) e gera
relatórios informativos e motivacionais para enviar ao Slack.
"""

from lexter_copilot.services.claims_analysis.logic import generate_claims_analysis_report

__all__ = [
    "generate_claims_analysis_report",
]
