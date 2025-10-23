import asyncio
import base64
import concurrent.futures
import copy
from io import BytesIO
from textwrap import dedent
from typing import Any, List

from lexter_copilot.agents_v2.utils import convert_pdf_to_images
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_no_repeated_words, validate_regex_pattern
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.schemas.base import HeaderArgs

# Constants
MAX_SIMULTANEOUS_REQUESTS = 20
SUMMARY_PROMPT_TEMPLATE = dedent(
    """
    Você está analisando um documento jurídico. Por favor, forneça:

    1. O tipo do documento
    2. Uma descrição detalhada de todos os blocos e informações principais do documento, incluindo:
       - Estrutura e organização do documento
       - Conteúdo de cada seção principal
       - Argumentos e fundamentações apresentados
       - Todos os detalhes factuais importantes
    3. Como este documento se relaciona com o caso em questão
    4. Um sumário conciso do conteúdo, incluindo TODOS os fatos relevantes como:
       - Datas e horários específicos
       - Valores monetários e quantidades
       - Nomes completos de pessoas e empresas
       - Marcas e produtos mencionados
       - Localizações e endereços
       - Números de documentos, protocolos e processos

    IMPORTANTE: Não omita nenhum detalhe factual que possa ser relevante para o caso.

    Contexto do caso: ```
    {case_context}
    ```

    Formate sua resposta assim: ```
    DOCUMENT_TYPE
    [tipo do documento]
    ---
    DETAILED_DESCRIPTION
    [descrição detalhada de todos os blocos e informações do documento, preservando sua estrutura e todos os detalhes importantes]
    ---
    CASE_RELATED_DESCRIPTION
    [relação com o caso]
    ---
    SUMMARY
    [sumário conciso com todos os fatos relevantes]
    ```
"""
)


async def summarize_case_documents(
    documents: List[case_schemas.CaseDocument],
    case: case_schemas.Case,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
    overwrite: bool = False,
) -> List[case_schemas.CaseDocument]:
    """Process and summarize a list of legal documents."""
    if not documents:
        logger.info("Documents: No documents to process")
        return []

    logger.info(f"Documents: Starting to process {len(documents)} documents")
    case_context = _build_case_context(case)
    processed_docs = copy.deepcopy(documents)

    # Convert PDFs and prepare messages
    processed_docs = await _prepare_documents(processed_docs, case_context)

    # Process with LLM using semaphore
    semaphore = asyncio.Semaphore(MAX_SIMULTANEOUS_REQUESTS)
    await asyncio.gather(
        *[
            _process_single_document(doc=doc, doc_idx=idx, semaphore=semaphore, agent=agent, header_args=header_args, overwrite=overwrite)
            for idx, doc in enumerate(processed_docs)
        ]
    )

    logger.info(f"Documents: Finished processing {len(documents)} documents")
    return processed_docs


async def _prepare_documents(documents: List[case_schemas.CaseDocument], case_context: str) -> List[case_schemas.CaseDocument]:
    """Convert PDFs to images and prepare messages in parallel."""
    # Convert PDFs to images
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = [executor.submit(_convert_pdf_to_images, doc, idx) for idx, doc in enumerate(documents)]
        concurrent.futures.wait(futures)

    # Prepare messages
    messages_by_doc = {}
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = [executor.submit(_prepare_doc_messages, doc, idx, case_context, messages_by_doc) for idx, doc in enumerate(documents)]
        concurrent.futures.wait(futures)

    # Attach messages to documents
    for idx, doc in enumerate(documents):
        doc.messages = messages_by_doc.get(idx)

    return documents


def _convert_pdf_to_images(doc: case_schemas.CaseDocument, doc_idx: int) -> None:
    """Convert a single PDF document to images."""
    if not doc.images:
        try:
            logger.debug(f"Document {doc_idx} - '{doc.name}': Converting PDF to images")
            doc.images = convert_pdf_to_images(doc.fpath)
            doc.count_pages = len(doc.images)
        except Exception as e:
            logger.error(f"Document {doc_idx} - '{doc.name}': Failed to convert PDF - {str(e)}")


def _prepare_doc_messages(doc: case_schemas.CaseDocument, doc_idx: int, case_context: str, messages_by_doc: dict) -> None:
    """Prepare messages for a single document."""
    if doc.images:
        messages_by_doc[doc_idx] = _prepare_messages(case_context, doc.images)


async def _process_single_document(
    doc: case_schemas.CaseDocument,
    doc_idx: int,
    semaphore: asyncio.Semaphore,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
    overwrite: bool,
) -> None:
    """Process a single document with LLM."""
    async with semaphore:
        try:
            if not overwrite and all([doc.summary, doc.detailed_description, doc.case_related_description]):
                logger.info(f"Document {doc_idx} - '{doc.name}': Already processed")
                return

            if not doc.messages:
                logger.error(f"Document {doc_idx} - '{doc.name}': No messages prepared")
                return

            response = await _get_llm_response(doc, agent, header_args)
            if response.success:
                _update_document_with_response(doc, doc_idx, response)
            else:
                logger.error(f"Document {doc_idx} - '{doc.name}': Processing failed")

            # Delete messages after being used
            doc.messages = None

        except Exception as e:
            logger.error(f"Document {doc_idx} - '{doc.name}': Error - {str(e)}")


async def _get_llm_response(
    doc: case_schemas.CaseDocument,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
) -> Any:
    """Get response from LLM with fallback."""
    request_config = {
        "validators": [
            validate_no_repeated_words(),
            validate_regex_pattern(r"DOCUMENT_TYPE\n.*\n---\nDETAILED_DESCRIPTION\n.*\n---\nCASE_RELATED_DESCRIPTION\n.*\n---\nSUMMARY"),
        ],
        "metadata": {
            "tags": ["summarize_doc"],
            "mask_input": cfg.langfuse.mask_input,
            "mask_output": cfg.langfuse.mask_output,
        },
    }

    # Try primary model (gemini)
    params = llm_schemas.ChatParameters(deployment_name="gemini-1.5-flash", top_p=0.3, timeout=120, temperature=1.0)
    response = await try_call_load_balancer_proxy_async(
        messages=doc.messages,
        params=params,
        base_agent=agent,
        header_args=header_args,
        action=f"summarize_doc_{doc.document_id}",
        external_id=f"summarize_{doc.document_id}",
        base_metadata_dict=request_config["metadata"],
        content_validators=request_config["validators"],
    )

    # Fallback to alternative model if needed
    if not response.success:
        params.deployment_name = "gemini-1.5-pro"
        response = await try_call_load_balancer_proxy_async(
            messages=doc.messages,
            params=params,
            base_agent=agent,
            header_args=header_args,
            action=f"summarize_doc_{doc.document_id}",
            external_id=f"summarize_{doc.document_id}",
            base_metadata_dict=request_config["metadata"],
            content_validators=request_config["validators"],
        )

    return response


def _update_document_with_response(doc: case_schemas.CaseDocument, doc_idx: int, response: Any) -> None:
    """Update document with LLM response content."""
    content = response.chat_completion.choices[0].message.content
    sections = content.split("---")
    summaries = {"DOCUMENT_TYPE": "", "DETAILED_DESCRIPTION": "", "CASE_RELATED_DESCRIPTION": "", "SUMMARY": ""}

    for section in sections:
        for key in summaries:
            if key in section:
                summaries[key] = section.replace(key, "").strip("```").strip()

    # Truncate fields to max lengths
    lengths = case_schemas.CaseDocumentDB.DocumentFieldLengths
    doc.document_type = summaries["DOCUMENT_TYPE"][: lengths.DOCUMENT_TYPE]
    doc.detailed_description = summaries["DETAILED_DESCRIPTION"][: lengths.DETAILED_DESCRIPTION]
    doc.case_related_description = summaries["CASE_RELATED_DESCRIPTION"][: lengths.CASE_RELATED_DESCRIPTION]
    doc.summary = summaries["SUMMARY"][: lengths.SUMMARY]
    logger.info(f"Document {doc_idx} - '{doc.name}': Successfully processed")


def _build_case_context(case: case_schemas.Case) -> str:
    """Build context string from case details."""
    logger.debug(f"Case Context: Building for case {case.id}")
    context_mapping = {
        "Cliente": case.client,
        "Área": case.area,
        "Tipo de peça": case.legal_piece_micro_type,
        "Categoria": case.legal_piece_macro_type,
        "Detalhamento do caso": case.case_breakdown.text if case.case_breakdown else None,
    }

    return "\n".join(f"{key}: {value}" for key, value in context_mapping.items() if value)


def _prepare_messages(case_context: str, doc_images: List[Any]) -> List[llm_schemas.Message]:
    """Prepare messages for LLM processing."""
    system_msg = llm_schemas.Message(role="system", content=SUMMARY_PROMPT_TEMPLATE.format(case_context=case_context))
    image_contents = [
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{_encode_image(img)}", "detail": "high"}} for img in doc_images
    ]
    user_msg = llm_schemas.Message(role="user", content=image_contents)
    return [system_msg, user_msg]


def _encode_image(image: Any) -> str:
    """Encode image to base64 string."""
    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True, quality=95)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


async def run_test():
    from lexter_copilot.agents_v2 import helper
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent
    from lexter_copilot.agents_v2.utils import convert_user_inputs_to_case_documents_async

    agent = Agent()
    request_id = "67ff4a44-6022-47f6-a3f1-a9cf952172fd"

    input_, action = helper.get_inputs_from_request_id_in_db(request_id)
    documents = action.case.documents
    case = action.case
    header_args = input_.header_args
    if not case.documents and action.evidence_documents:
        case.documents = await convert_user_inputs_to_case_documents_async(action.evidence_documents, case.id, "evidence")

    agent.load_configs(input_.header_args, case)
    agent.log(f"Processing case: '{case.id}'")
    await summarize_case_documents(documents, case, agent, header_args, overwrite=True)


if __name__ == "__main__":
    asyncio.run(run_test())
