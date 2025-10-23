from typing import Literal, Optional

from pydantic import BaseModel, Field


class InvokeLawyerAction(BaseModel):
    id: Literal["INVOKE_LAWYER"] = "INVOKE_LAWYER"
    reason: str = Field(description="Motivo da invocação")
    message: Optional[str] = None
    summary_text: Optional[str] = None
    splitted_summary: Optional[dict[str, str]] = Field(None, description="Texto do resumo dividido por partes")
    close_current_ticket: bool = False


class SendWhatsAppMessageAction(BaseModel):
    id: Literal["SEND_WPP_MSG"] = "SEND_WPP_MSG"
    message: str = Field(description="Mensagem para o cliente (duplicado no AgentOutput, deveríamos remover?)")
    audio_message_url: Optional[str] = Field(
        default=None,
        description="URL assinado do áudio opcional gerado a partir das preferências do usuário. Contém o URL do arquivo armazenado no S3",
    )
    status_client: Optional[str] = None


class CaseSummaryAction(BaseModel):
    id: Literal["CASE_SUMMARY"] = "CASE_SUMMARY"
    summary_text: str = Field(description="Texto do resumo")


class ApplicantInfo(BaseModel):
    id: Optional[str] = Field(default=None, description="ID do cliente")
    user_id: Optional[str] = Field(default=None, alias="userId", description="ID do usuário associado ao cliente")
    company_id: str = Field(alias="companyId", description="ID da empresa associada ao cliente")
    name: str = Field(description="Nome do cliente")
    phone_number: str = Field(alias="phoneNumber", description="Número de telefone do cliente")
    marital_status: Optional[str] = Field(default=None, alias="maritalStatus", description="Estado civil do cliente")
    occupation: Optional[str] = Field(default=None, description="Profissão/ocupação do cliente")
    rg: Optional[str] = Field(default=None, description="RG do cliente")
    cpf: Optional[str] = Field(default=None, description="CPF do cliente")
    email: Optional[str] = Field(default=None, description="Email do cliente")
    street_name: Optional[str] = Field(default=None, alias="streetName", description="Nome da rua do endereço do cliente")
    house_number: Optional[str] = Field(default=None, alias="houseNumber", description="Número da casa/apartamento do cliente")
    nationality: Optional[str] = Field(default=None, description="Nacionalidade do cliente")
    complement: Optional[str] = Field(default=None, description="Complemento do endereço do cliente")
    neighborhood: Optional[str] = Field(default=None, description="Bairro do cliente")
    zip_code: Optional[str] = Field(default=None, alias="zipCode", description="CEP do endereço do cliente")
    city: Optional[str] = Field(default=None, description="Cidade do cliente")
    state: Optional[str] = Field(default=None, description="Estado do cliente")
    profile_picture_url: Optional[str] = Field(default=None, alias="profilePictureUrl", description="URL da foto de perfil do cliente")
    last_modified_at: Optional[str] = Field(default=None, alias="lastModifiedAt", description="Data da última modificação do registro")
    created_at: Optional[str] = Field(default=None, alias="createdAt", description="Data de criação do registro")
    whatsapp_name: Optional[str] = Field(default=None, alias="whatsappName", description="Nome do cliente no WhatsApp")
    response_name: Optional[str] = Field(default=None, alias="responseName", description="Nome do responsável pelo cliente")
    active: Optional[bool] = Field(default=None, description="Status de ativação do cliente")

    class Config:
        populate_by_name = True
        validate_by_name = True


class TriageStatus(BaseModel):
    tipo_de_demanda: Optional[str] = Field(default=None, description="Tipo de Demanda")
    cumprimento: bool = Field(default=False, description="Cumprimento do objetivo")
    subcategoria: Optional[str] = Field(default=None, description="Subcategoria")
    cumprimento_subcategoria: bool = Field(default=False, description="Cumprimento da subcategoria")
    requisitos_minimos: Optional[list[str]] = Field(default=None, description="Requisitos mínimos")
    cumprimento_requisitos_minimos: Optional[list[str]] = Field(default=None, description="Cumprimento de cada requisito mínimo")
    cumprimento_geral_requisitos_minimos: bool = Field(default=False, description="Cumprimento geral dos requisitos mínimos")


class TicketSummaryAction(BaseModel):
    id: Literal["TICKET_SUMMARY"] = "TICKET_SUMMARY"
    summary_text: str = Field(description="Texto do resumo")
    applicant_info: Optional[ApplicantInfo] = Field(None, description="Informações do cliente")
