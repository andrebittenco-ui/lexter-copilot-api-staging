"""Business logic for Support Docs selection and processing."""

from typing import List, Optional

from lexter_copilot.services.support_docs.schemas import SupportDoc


def format_support_docs_message(
    support_docs: Optional[List[SupportDoc]],
    has_transfer_tools: bool = False,
) -> Optional[dict]:
    """Generate a developer message about support documents that will be sent along with the response.

    When support documents are being sent, this function also adds specific guidance to prevent
    unnecessary agent transfers, ensuring the LLM focuses on providing a complete response
    with the support documents rather than transferring to another agent.

    Args:
        support_docs: List of support documents to be sent to the client

    Returns:
        Optional dict containing the developer message with document info and transfer guidance,
        or None if no support documents are provided
    """
    if not support_docs:
        return None

    doc_descriptions = []
    for doc in support_docs:
        doc_descriptions.append(f"- {doc.name}: {doc.description}")

    support_docs_text = "\n".join(doc_descriptions)

    transfer_guidance = ""
    if has_transfer_tools:
        transfer_guidance = """
IMPORTANTE - DOCUMENTOS DE SUPORTE ESTÃO SENDO ENVIADOS:
- EVITE transferências de agente desnecessárias quando documentos estão sendo enviados
- FOQUE em responder ao cliente de forma completa e útil com base nos documentos
- Só transfira se for absolutamente essencial para o fluxo (ex: cliente explicitamente pede para falar com advogado)
- Os documentos complementam sua resposta, então contextualize-os adequadamente
"""

    message_content = f"""DOCUMENTOS DE SUPORTE DISPONÍVEIS:

Os seguintes documentos serão enviados junto com sua resposta ao cliente:

{support_docs_text}

INSTRUÇÕES:
- Você pode referenciar estes documentos em sua resposta
- Mencione que o documento será enviado junto para ajudar o cliente
- Contextualize sua mensagem sabendo que o cliente receberá estes materiais de apoio
- Use linguagem natural para explicar como o documento pode ajudar o cliente{transfer_guidance}"""

    return {"role": "developer", "content": message_content}


def filter_docs_by_codes(available_docs: List[SupportDoc], codes: List[str]) -> List[SupportDoc]:
    """Filter support docs by their codes.

    Args:
        available_docs: List of available support documents
        codes: List of codes to filter by

    Returns:
        List of support docs that match the provided codes
    """
    code_set = set(codes)
    return [doc for doc in available_docs if doc.code in code_set]


def validate_doc_availability(doc: SupportDoc) -> bool:
    """Validate that a support doc has document IDs for the current stage.

    Args:
        doc: The support document to validate

    Returns:
        True if the document has IDs available, False otherwise
    """
    return len(doc.document_ids) > 0
