from enum import Enum


class BenefitCategory(str, Enum):
    """Categorias de benefícios."""

    PREVIDENCIARIO = "previdenciario"
    CIVIL = "civil"
    TRABALHISTA = "trabalhista"
    CRIMINAL = "criminal"
    ADMINISTRATIVO = "administrativo"
    CONSUMIDOR = "consumidor"
    SAUDE = "saude"
    BANCARIO = "bancario"
    FAMILIA = "familia"
    SUCESSOES = "sucessoes"
    IMOBILIARIO = "imobiliario"
    TRIBUTARIO = "tributario"
    TRANSITO = "transito"


class ConfidenceLevel(str, Enum):
    """Níveis de confiança para classificação de benefícios."""

    HIGH = "high"  # Evidências claras e diretas do benefício
    MEDIUM = "medium"  # Evidências moderadas, contexto favorável
