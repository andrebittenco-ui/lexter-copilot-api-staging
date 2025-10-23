"""
Schemas para o serviço de atualização de informações do aplicante.
"""
from typing import Optional

from pydantic import BaseModel, Field


class ApplicantInfoUpdate(BaseModel):
    """Schema para atualização de informações do aplicante."""

    name: Optional[str] = Field(None, description="Nome completo do aplicante")
    phone_number: Optional[str] = Field(None, description="Telefone do aplicante")
    marital_status: Optional[str] = Field(None, description="Estado civil do aplicante")
    occupation: Optional[str] = Field(None, description="Ocupação do aplicante")
    cpf: Optional[str] = Field(None, description="CPF do aplicante")
    rg: Optional[str] = Field(None, description="RG do aplicante")
    email: Optional[str] = Field(None, description="Email do aplicante")
    street_name: Optional[str] = Field(None, description="Nome da rua")
    house_number: Optional[str] = Field(None, description="Número da casa")
    neighborhood: Optional[str] = Field(None, description="Bairro")
    zip_code: Optional[str] = Field(None, description="CEP")
    city: Optional[str] = Field(None, description="Cidade")
    state: Optional[str] = Field(None, description="Estado (sigla)")
    overwrite: Optional[bool] = Field(default=False, description="Sobrescrever dados existentes")


class ApplicantInfoValidationError(BaseModel):
    """Schema para erros de validação."""

    field: str = Field(..., description="Campo com erro")
    message: str = Field(..., description="Mensagem de erro")
    value: Optional[str] = Field(None, description="Valor que causou o erro")
