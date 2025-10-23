import json
from typing import List, Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim, ClaimStage
from lexter_copilot.schemas.whatsapp import SimpleResponseResult, ToolResult, ToolResultType


class ListStageClaimsInput(BaseModel):
    """Input schema for listing claims by stage."""

    stage: str = Field(description="Estágio do caso (ex: SCREENING, COMMERCIAL_CLOSURE, etc.)")
    partner_id: Optional[str] = Field(default=None, description="ID do parceiro (opcional, se não fornecido, lista de todos os parceiros)")
    limit: str = Field(default="50", description="Número máximo de casos por página (padrão: 50)")
    page: str = Field(default="0", description="Número da página (padrão: 0)")


class ListStageClaimsOutput(BaseModel):
    """Output schema for listing claims by stage."""

    claims: List[Claim] = Field(description="Lista de casos no estágio especificado")
    total_pages: int = Field(description="Total de páginas disponíveis")
    total_items: int = Field(description="Total de itens encontrados")
    page: int = Field(description="Página atual")
    limit: int = Field(description="Limite de itens por página")


@tool(args_schema=ListStageClaimsInput)
def list_claims_by_stage(
    stage: str,
    partner_id: Optional[str] = None,
    limit: str = "50",
    page: str = "0",
) -> ListStageClaimsOutput:
    """Lista todos os casos em um estágio específico.

    Args:
        stage: Estágio do caso (ex: SCREENING, COMMERCIAL_CLOSURE, etc.)
        partner_id: ID do parceiro (opcional, se não fornecido, lista de todos os parceiros)
        limit: Número máximo de casos por página (padrão: 50)
        page: Número da página (padrão: 0)

    Returns:
        ListStageClaimsOutput com lista de casos no estágio especificado
    """
    logger.info(f"Listing claims by stage: {stage}, partner_id: {partner_id}")

    # Validate stage
    ClaimStage(stage.upper())

    # Get claims from LAAS API
    claims_response = laas_client.get_claims(stage=stage, partner_id=partner_id, limit=limit, page=page)

    return ListStageClaimsOutput(
        claims=claims_response.data,
        total_pages=claims_response.meta.total_pages,
        total_items=claims_response.meta.total_items,
        page=claims_response.meta.page,
        limit=claims_response.meta.limit,
    )


@tool
def check_claims_last_message_from_applicant(claim_ids: str) -> ToolResult:
    """Verifica quais casos de uma lista têm a última mensagem do requerente.

    Args:
        claim_ids: Lista de IDs de casos separados por vírgula (ex: "id1,id2,id3")

    Returns:
        ToolResult com lista de casos cuja última mensagem é do requerente
    """
    # Parse claim IDs
    claim_id_list = [claim_id.strip() for claim_id in claim_ids.split(",") if claim_id.strip()]

    if not claim_id_list:
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message="Nenhum ID de caso válido fornecido. Use o formato: 'id1,id2,id3'"),
        )

    logger.info(f"Checking last message from applicant for {len(claim_id_list)} claims")

    claims_with_applicant_last_message = []
    claims_with_errors = []

    for claim_id in claim_id_list:
        # Get claim info first
        claim = laas_client.get_claim(claim_id)

        # Get last message using LAAS messages
        messages_response = laas_client.get_messages(claim_id=claim_id, limit="1")

        if messages_response.messages:
            last_message = messages_response.messages[0]

            # Check if last message is from applicant (user role)
            if last_message.role == "user":
                claim_info = {
                    "claim_id": claim_id,
                    "requester_name": claim.requester.name,
                    "requester_phone": claim.requester.phone,
                    "stage": claim.stage,
                    "last_message_content": (
                        last_message.body[:100] + "..." if last_message.body and len(last_message.body) > 100 else last_message.body
                    ),
                    "last_message_timestamp": last_message.timestamp_str,
                    "last_message_type": last_message.type.value,
                    "unread_count": claim.unread_count,
                }
                claims_with_applicant_last_message.append(claim_info)
        else:
            # No messages found
            claims_with_errors.append({"claim_id": claim_id, "error": "Nenhuma mensagem encontrada"})

    response_parts = []

    if claims_with_applicant_last_message:
        response_parts.append(f"Casos com última mensagem do requerente ({len(claims_with_applicant_last_message)}):")
        response_parts.append(json.dumps(claims_with_applicant_last_message, indent=2, ensure_ascii=False))
    else:
        response_parts.append("Nenhum caso encontrado com última mensagem do requerente.")

    if claims_with_errors:
        response_parts.append(f"\nCasos com erros ({len(claims_with_errors)}):")
        response_parts.append(json.dumps(claims_with_errors, indent=2, ensure_ascii=False))

    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(message="\n\n".join(response_parts)),
    )


# List of all claims conversations tools
CLAIMS_CONVERSATIONS_TOOLS = [
    list_claims_by_stage,
    check_claims_last_message_from_applicant,
]
