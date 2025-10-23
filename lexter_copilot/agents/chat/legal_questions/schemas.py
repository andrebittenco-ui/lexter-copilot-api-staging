from pydantic import BaseModel


class AgentInput(BaseModel):
    area: str = "Não definida"  # Área do Direito
    question: str  # Dúvida jurídica


class AgentOutput(BaseModel):
    answer: str  # Resposta do Agente
