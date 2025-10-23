import asyncio
import base64
import copy
from io import BytesIO
from pathlib import Path
from textwrap import dedent
from typing import List, Optional, Tuple

import aiohttp
from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage, SystemMessage
from PIL import Image
from tqdm import tqdm

from lexter_copilot.agents_v2.logic.shared import prepare_output_path, prepare_page_text
from lexter_copilot.agents_v2.utils import convert_pdf_to_images
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.schemas.base import HeaderArgs

# Constants
MAX_SIMULTANEOUS_REQUESTS = 100
MAX_RETRIES = 5
BASE_RETRY_DELAY = 2
OCR_PROMPT = dedent(
    """
    Você é um especialista em OCR (Reconhecimento Óptico de Caracteres) com vasta experiência em documentos jurídicos.

    TAREFA:
    Transcreva precisamente o texto da imagem, mantendo a formatação original sempre que possível.

    DIRETRIZES:
    1. Formatação Geral:
       - Use \n para quebras de linha (apenas uma quebra por vez)
       - Preserve recuos e alinhamentos importantes
       - Mantenha a hierarquia visual do documento

    2. Elementos Específicos:
       - Assinaturas Digitais: Inclua todas as informações de certificação digital como notas à direita
       - Tabelas: Use formato markdown para tabelas (| coluna1 | coluna2 | etc |)
       - Formulários: Coloque cada campo em uma linha separada, mantendo rótulos e valores
       - Figuras/Imagens: Forneça uma descrição detalhada entre [colchetes]
       - Carimbos: Transcreva o texto e descreva o formato entre [colchetes]
       - Numeração: Preserve números de páginas, parágrafos e seções

    3. Tipos de Documentos:
       - Contratos: Preserve numeração de cláusulas e parágrafos
       - Petições: Mantenha formatação de cabeçalho e rodapé
       - Documentos Oficiais: Preserve timbre e informações de cabeçalho
       - Formulários: Mantenha clara a relação entre campos e valores

    4. Elementos Textuais:
       - Preserve destaques (negrito, itálico, sublinhado) usando markdown
       - Mantenha listas numeradas e com marcadores
       - Preserve referências cruzadas e citações

    IMPORTANTE:
    - Priorize precisão sobre velocidade
    - Mantenha a estrutura hierárquica do documento
    - Preserve todos os metadados relevantes
    - Indique texto ilegível com [ilegível]
    - Use sempre formatação markdown para manter a estrutura do documento
"""
)


async def process_documents_ocr(
    documents: List[case_schemas.CaseDocument],
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
    overwrite: bool = False,
) -> List[case_schemas.CaseDocument]:
    if not documents:
        return []

    logger.info("Starting OCR processing for %d documents", len(documents))
    processed_docs = copy.deepcopy(documents)
    semaphore = asyncio.Semaphore(MAX_SIMULTANEOUS_REQUESTS)

    async with aiohttp.ClientSession() as session:
        tasks = [
            process_document_ocr(session=session, document=doc, agent=agent, header_args=header_args, semaphore=semaphore, overwrite=overwrite)
            for doc in processed_docs
        ]
        await asyncio.gather(*tasks)

    logger.info("OCR processing completed for %d documents", len(processed_docs))
    return processed_docs


async def process_document_ocr(
    session: aiohttp.ClientSession,
    document: case_schemas.CaseDocument,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
    semaphore: asyncio.Semaphore,
    overwrite: bool = False,
) -> None:
    """Process a single document through OCR"""
    if not overwrite and document.ocr_text:
        return

    try:
        if not document.images:
            document.images = convert_pdf_to_images(document.fpath)
            document.count_pages = len(document.images)

        pages_texts = await process_document_pages(session=session, document=document, agent=agent, header_args=header_args, semaphore=semaphore)

        if pages_texts:
            document.ocr_path = save_ocr_results(document.fpath, pages_texts)
            document.ocr_text = "\n\n".join(pages_texts)
            logger.debug(f"Successfully processed OCR for {document.name}")

    except Exception as e:
        logger.error(f"Failed to process document {document.name}: {str(e)}")


async def process_document_pages(
    session: aiohttp.ClientSession,
    document: case_schemas.CaseDocument,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
    semaphore: asyncio.Semaphore,
) -> List[str]:
    all_page_texts = [None] * len(document.images)
    tasks = [
        process_single_page(
            session=session, image=image, document_id=document.document_id, page_num=i + 1, semaphore=semaphore, agent=agent, header_args=header_args
        )
        for i, image in enumerate(document.images)
    ]

    for task in tqdm(asyncio.as_completed(tasks), total=len(document.images), desc=f"Processing {document.name}"):
        page_num, page_text = await task
        if page_text:
            all_page_texts[page_num - 1] = page_text

    return [text for text in all_page_texts if text is not None]


async def process_single_page(
    session: aiohttp.ClientSession,
    image: Image.Image,
    document_id: str,
    page_num: int,
    semaphore: asyncio.Semaphore,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
) -> Tuple[int, Optional[str]]:
    async with semaphore:
        logger.debug("Starting to process page %d", page_num)
        for attempt in range(MAX_RETRIES):
            try:
                response = await send_ocr_request(image=image, document_id=document_id, page_num=page_num, agent=agent, header_args=header_args)
                if response.success:
                    result = prepare_page_text(response.chat_completion.choices[0].message.content, page_num)
                    logger.debug("Successfully processed page %d", page_num)
                    return page_num, result
                raise Exception(response.error_msg)

            except Exception as e:
                if not should_retry(attempt):
                    logger.error("Failed to process page %d after %d attempts. Last error: %s", page_num, MAX_RETRIES, str(e))
                    break

                delay = calculate_retry_delay(attempt)
                log_retry_attempt(page_num, attempt, str(e), delay)
                await asyncio.sleep(delay)

        logger.error("Failed to process page %d after %d attempts.", page_num, MAX_RETRIES)
        return page_num, None


async def send_ocr_request(
    image: Image.Image, document_id: str, page_num: int, agent: case_schemas.Agent, header_args: HeaderArgs
) -> llm_schemas.ChatResponse:
    messages = prepare_ocr_messages(image)
    params = llm_schemas.ChatParameters(deployment_name="gemini-1.5-flash", temperature=0, presence_penalty=0.2, timeout=60 * 2)

    return await try_call_load_balancer_proxy_async(
        messages=messages,
        params=params,
        base_agent=agent,
        header_args=header_args,
        action=f"ocr_doc_{document_id}",
        external_id=f"ocr_page_{page_num}",
        base_metadata_dict={"tags": ["ocr_doc"], "mask_input": True, "mask_output": True},
    )


def prepare_ocr_messages(image: Image.Image) -> List[llm_schemas.Message]:
    system_message = SystemMessage(content=PromptTemplate(template=OCR_PROMPT).format())

    buffered = BytesIO()
    image.save(buffered, format="PNG", optimize=True, quality=95)
    image_data = base64.b64encode(buffered.getvalue()).decode("utf-8")

    human_message = HumanMessage(
        content=[
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_data}", "detail": "high"},
            }
        ]
    )

    return [llm_schemas.Message(role="system", content=system_message.content), llm_schemas.Message(role="user", content=human_message.content)]


def should_retry(attempt: int) -> bool:
    return attempt < MAX_RETRIES - 1


def calculate_retry_delay(attempt: int) -> float:
    return BASE_RETRY_DELAY * (2**attempt)


def log_retry_attempt(page_num: int, attempt: int, error: str, delay: float) -> None:
    logger.warning(
        "Error processing image for page %d (attempt %d/%d): %s. Retrying in %.2f seconds...",
        page_num,
        attempt + 1,
        MAX_RETRIES,
        error,
        delay,
    )


def save_ocr_results(pdf_path: Path, page_texts: List[str]) -> Path:
    ocr_path = prepare_output_path(pdf_path.parent, f"{pdf_path.stem}_ocr")
    with open(ocr_path, "w") as f:
        f.write("\n".join(page_texts))
    return ocr_path


if __name__ == "__main__":
    from lexter_copilot.agents_v2 import helper
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent

    agent = Agent()
    case_name = "Processo 0034904-64.2021.8.19.0209"
    case_id = agent.__full_name__ + "_" + case_name

    input_, action = helper.get_inputs_from_case_id(agent.__full_name__, case_id, overwrite=True)
    documents = action.case.documents
    header_args = input_.header_args
    document_id = "DDD_89c84cc748024d069009f400"
    documents = [d for d in documents if d.document_id == document_id]
    asyncio.run(process_documents_ocr(documents, agent, header_args, overwrite=True))
