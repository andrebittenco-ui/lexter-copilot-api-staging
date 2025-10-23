from typing import List, Optional

from pydantic import BaseModel


class AgentInput(BaseModel):
    case_breakdown: str  # texto a ser editado
    court_code: Optional[List[str]] = None  # Explicitly typing List parameter
    min_date: Optional[str] = None


class Precedent(BaseModel):
    title: str  # tipo de documento, exemplo: Acordão
    court_code: str  # nome do tribunal
    cnj_unique_number: str  # id do documento
    headnote: Optional[str] = None  # ementa
    headnote_gen: Optional[str] = None  # ementa gerada pela gente caso não exista.
    full_text: Optional[dict] = None  # Texto
    judgment_date: Optional[str] = None  # data do julgamento
    publication_date: Optional[str] = None  # data da publicação
    release_date: Optional[str] = None  # data da disponibilização
    signature_date: Optional[str] = None  # data da assinatura
    score: str  # "Alta", "Média", "Baixa"
    score_reason: str  # explicando o motivo do Score
    url: str  # url levando para juit
    url_court: Optional[str] = None


class AgentOutput(BaseModel):
    precedents: List[Precedent]
    queries: Optional[List[str]] = None
