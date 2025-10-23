from typing import Literal, Optional, Union

from pydantic import BaseModel, Field

from lexter_copilot.agents.communication.schemas import CaseSummaryAction, InvokeLawyerAction, SendWhatsAppMessageAction, TicketSummaryAction


class AgentInput(BaseModel):
    subagent_name: str = Field(default="Front Desk")  # Mudança, tava ficando grande d+ para ser literal.
    chat_history: list  # Histórico do Whatsapp
    last_action_id: Optional[
        Literal["INVOKE_LAWYER", "SEND_WPP_MSG", "CASE_SUMMARY", "CASE_SUMMARY_LAWYER"]
    ] = None  # Se contém respostas do questionário


class AgentOutput(BaseModel):
    subagent_name: str
    action: Union[SendWhatsAppMessageAction, InvokeLawyerAction, CaseSummaryAction, TicketSummaryAction]  # Ação devolvida para engenharia


class InvokeLawyerLLMOutput(BaseModel):
    invoke_lawyer: Optional[bool] = None  # Invocar advogado
