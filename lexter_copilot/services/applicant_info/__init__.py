"""
Serviço de Atualização de Informações do Aplicante

Este serviço permite coletar, validar e atualizar informações pessoais
de requerentes através de agentes LLM especializados.
"""

from lexter_copilot.services.applicant_info.agents import applicant_info_agent
from lexter_copilot.services.applicant_info.logic import execute_applicant_info_update
from lexter_copilot.services.applicant_info.schemas import ApplicantInfoUpdate, ApplicantInfoValidationError
from lexter_copilot.services.applicant_info.tools import update_applicant_info

__all__ = [
    # Core functions
    "execute_applicant_info_update",
    # Agent
    "applicant_info_agent",
    # Tool
    "update_applicant_info",
    # Schemas
    "ApplicantInfoUpdate",
    "ApplicantInfoValidationError",
]
