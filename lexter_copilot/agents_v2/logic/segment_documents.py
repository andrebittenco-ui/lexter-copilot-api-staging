import asyncio
import math
from textwrap import dedent
from typing import Any, Dict, List, Optional, Tuple

from lexter_copilot.agents_v2.logic import ocr_with_llm
from lexter_copilot.agents_v2.logic.shared import extract_pages, generate_trace_info
from lexter_copilot.agents_v2.utils import (
    calculate_chunk_sizes,
    convert_action_to_case,
    convert_pdf_to_images,
    convert_user_inputs_to_case_documents_async,
    save_images_as_pdf,
)
from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_regex_pattern
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.schemas.base import HeaderArgs

DEFAULT_CHUNK_SIZE = 500
MAX_SIMULTANEOUS_REQUESTS = 50

SYSTEM_PROMPT = dedent(
    """
    [ROLE: Especialista em Análise de Documentos Jurídicos]
    Sua tarefa é realizar uma análise estruturada de documentos jurídicos, seguindo um processo sistemático.

    OBJETIVO:
    Segmentar um documento jurídico em seções lógicas e coerentes, mantendo a integridade cronológica e estrutural.

    PROCESSO DE ANÁLISE:
    1. Examine cuidadosamente o conteúdo de cada página
    2. Identifique padrões e temas principais
    3. Agrupe páginas com conteúdo relacionado
    4. Atribua títulos descritivos específicos

    REQUISITOS TÉCNICOS:
    - Formato obrigatório: 'PAGES X-Y: Nome do Segmento'
    - Intervalo válido: páginas {start_page} a {end_page}
    - Continuidade: cada segmento deve iniciar após o término do anterior
    - Cobertura: todas as páginas do intervalo devem ser incluídas
    - Exclusividade: não incluir páginas fora do intervalo especificado

    CRITÉRIOS DE QUALIDADE:
    - Títulos devem ser específicos e descritivos
    - Manter ordem cronológica rigorosa
    - Um segmento por linha
    - Segmentos podem conter uma ou mais páginas

    EXEMPLO DE SAÍDA ESPERADA:
    ```
    PAGES 1-3: Petição Inicial
    PAGES 4-4: Procuração
    PAGES 5-7: Documentos Comprobatórios
    ...
    ```

    VALIDAÇÃO:
    - Verifique se todas as páginas estão incluídas
    - Confirme se não há sobreposição de páginas
    - Assegure que os títulos são informativos

    IMPORTANTE: Forneça apenas o resultado da segmentação, sem comentários ou texto adicional.
    """
)


async def segment_documents(
    documents: List[case_schemas.CaseDocument],
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
) -> List[case_schemas.CaseDocument]:
    segmentted_documents = []
    for document in documents:
        segment_docs = await segment_document(document, agent, header_args)
        segmentted_documents.extend(segment_docs)
    logger.info(f"Segment {len(segmentted_documents)} documents")
    return segmentted_documents


async def segment_document(
    document: case_schemas.CaseDocument,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
    page_threshold: int = 10,
) -> List[case_schemas.CaseDocument]:
    if not document.images:
        document.images = convert_pdf_to_images(document.fpath)
        document.count_pages = len(document.images)

    if not document.count_pages:
        logger.info(f"Document {document.document_id} has no pages, skipping segmentation")
        return [document]
    if document.count_pages <= page_threshold:
        logger.info(f"Document {document.document_id} has {document.count_pages} pages, below threshold of {page_threshold}, skipping segmentation")
        return [document]
    if document.metadata.get("segmentted"):
        logger.info(f"Document {document.document_id} was already segmented previously, skipping segmentation")
        return [document]

    ocr_text = document.ocr_text
    pages_dict = extract_pages(ocr_text)

    total_pages = max(pages_dict.keys())
    logger.info(f"Total pages extracted from OCR text: {total_pages}")

    chunk_sizes = calculate_chunk_sizes(total_pages, math.ceil(total_pages / DEFAULT_CHUNK_SIZE))
    logger.info(f"Chunk sizes: {chunk_sizes}")

    trace_id, session_id, trace_user_id = generate_trace_info()

    chunk_results = await process_text_chunks(
        pages_dict=pages_dict,
        trace_id=trace_id,
        session_id=session_id,
        trace_user_id=trace_user_id,
        document_id=document.document_id,
        chunk_sizes=chunk_sizes,
        agent=agent,
        header_args=header_args,
    )

    segments = []
    for line in "\n".join(chunk_results).splitlines():
        if line.strip():
            page_range, segment_name = line.split(":", 1)
            parts = page_range.split()
            if len(parts) == 2 and "-" in parts[1]:
                start, end = map(int, parts[1].split("-"))
            else:
                start = end = int(parts[1])
            segments.append({"start_page": start, "end_page": end, "name": segment_name.strip()})

    new_documents = []
    for segment in segments:
        segment_ocr_text = extract_segment_text(pages_dict, segment)
        segment_images = document.images[segment["start_page"] - 1 : segment["end_page"]]
        segment_fpath = document.fpath.parent / f"{document.fpath.stem}_{segment['name']}.pdf"
        save_images_as_pdf(segment_images, fpath=segment_fpath)
        new_document = case_schemas.CaseDocument(
            name=segment["name"][:200],
            fpath=segment_fpath,
            images=segment_images,
            count_pages=len(segment_images),
            ocr_text=segment_ocr_text,
            metadata={
                "original_document_id": document.metadata.get("original_document_id", document.document_id),
                "original_document_name": document.name,
                "start_page": segment["start_page"],
                "end_page": segment["end_page"],
                "segmentted": True,
            },
        )
        new_documents.append(new_document)
    return new_documents


def extract_segment_text(pages_dict: Dict[str, str], segment: Dict[str, Any]) -> str:
    """Extracts text for a specific segment from the OCR text."""
    start_page = segment["start_page"]
    end_page = segment["end_page"]
    segment_text = ""
    for page_num in range(start_page, end_page + 1):
        if page_num in pages_dict:
            segment_text += pages_dict[page_num] + "\n"
    segment_text = segment_text.strip()
    return segment_text


async def process_text_chunks(
    pages_dict: Dict[int, str],
    trace_id: str,
    session_id: str,
    trace_user_id: str,
    document_id: str,
    chunk_sizes: List[int],
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
) -> List[str]:
    chunk_results = [None] * len(chunk_sizes)
    semaphore = asyncio.Semaphore(MAX_SIMULTANEOUS_REQUESTS)

    tasks = []
    start_index = 0

    for chunk_index, size in enumerate(chunk_sizes):
        end_index = start_index + size
        start_page = start_index + 1
        end_page = end_index

        task = segment_text_chunk(
            pages_dict=pages_dict,
            trace_id=trace_id,
            session_id=session_id,
            trace_user_id=trace_user_id,
            chunk_index=chunk_index,
            document_id=document_id,
            start_page=start_page,
            end_page=end_page,
            semaphore=semaphore,
            agent=agent,
            header_args=header_args,
        )
        tasks.append(task)
        start_index = end_index

    for task in asyncio.as_completed(tasks):
        chunk_index, chunk_result = await task
        if chunk_result:
            chunk_results[chunk_index] = chunk_result
        else:
            logger.warning(f"Failed to process text chunk {chunk_index+1}")
            chunk_results[chunk_index] = ""

    return [result for result in chunk_results if result]


async def segment_text_chunk(
    pages_dict: Dict[int, str],
    trace_id: str,
    session_id: str,
    trace_user_id: str,
    chunk_index: int,
    document_id: str,
    start_page: int,
    end_page: int,
    semaphore: asyncio.Semaphore,
    agent: case_schemas.Agent,
    header_args: HeaderArgs,
) -> Tuple[int, Optional[str]]:
    async with semaphore:
        try:
            chunk_pages = [pages_dict[page_id] for page_id in range(start_page, end_page + 1) if page_id in pages_dict]
            logger.info(f"Segmenting text chunk {chunk_index}: {len(chunk_pages)} pages (pages {start_page}-{end_page})")

            messages = [llm_schemas.Message(role="system", content=SYSTEM_PROMPT.format(start_page=start_page, end_page=end_page))]
            messages.extend([llm_schemas.Message(role="user", content=page_content) for page_content in chunk_pages])

            for attempt in range(3):
                logger.info(f"Text chunk {chunk_index}: Attempt {attempt + 1} of 3")

                response = await try_call_load_balancer_proxy_async(
                    messages=messages,
                    params=llm_schemas.ChatParameters(deployment_name="gemini-1.5-flash", temperature=0.5 if attempt > 0 else 0, timeout=60 * 2),
                    base_agent=agent,
                    header_args=header_args,
                    action=f"segment_chunk_{chunk_index}",
                    external_id=f"segment_{document_id}_{chunk_index}",
                    base_metadata_dict={
                        "tags": ["segment_text"],
                        "trace_id": trace_id,
                        "session_id": session_id,
                        "trace_user_id": trace_user_id,
                        "mask_input": True,
                    },
                    content_validators=[validate_regex_pattern(r"PAGES \d+(?:-\d+)?: .+")],
                )

                segmentation_str = response.chat_completion.choices[0].message.content.strip("```json").strip("```").strip()
                is_valid, error_message = check_if_valid_segmentation(segmentation_str, start_page, end_page)

                if is_valid:
                    logger.info(f"Text chunk {chunk_index}: Segmentation is valid")
                    return chunk_index, segmentation_str
                elif attempt < 2:  # Only retry if it's not the last attempt
                    logger.warning(f"Text chunk {chunk_index}: Invalid segmentation: {error_message}")
                    messages.extend(
                        [
                            llm_schemas.Message(role="assistant", content=response.chat_completion.choices[0].message.content),
                            llm_schemas.Message(
                                role="user", content=f"A resposta anterior foi inválida. Por favor, corrija-a com base neste erro: {error_message}"
                            ),
                        ]
                    )
                else:
                    logger.error(f"Text chunk {chunk_index}: Failed to generate valid segmentation after 3 attempts. Last error: {error_message}")
                    return chunk_index, None

        except Exception as e:
            logger.error(f"Error processing text chunk {chunk_index}: {str(e)}")
            return chunk_index, None


def check_if_valid_segmentation(segmentation_str: str, start_page: int, end_page: int) -> Tuple[bool, Optional[str]]:
    """
    Check if the segmentation is valid by ensuring correct format and unique page references.
    Each page should be referenced only once.
    """
    pages = set()
    lines = segmentation_str.strip().replace("```json", "").replace("```", "").splitlines()

    try:
        for line in lines:
            is_valid, parsed_info = check_valid_segment_line(line)
            if not is_valid:
                raise ValueError(f"Invalid segment found: '{line}'")

            start, end, _ = parsed_info
            for page in range(start, end + 1):
                if page in pages:
                    raise ValueError(f"Page {page} is referenced more than once")
                pages.add(page)

        expected_pages = set(range(start_page, end_page + 1))
        if pages != expected_pages:
            missing_pages = expected_pages - pages
            surplus_pages = pages - expected_pages
            raise ValueError(f"Page discrepancies found: missing pages={missing_pages}, extra pages={surplus_pages}")
        return True, None
    except ValueError as e:
        return False, str(e)


def check_valid_segment_line(line: str) -> Tuple[bool, Optional[Tuple[int, int, str]]]:
    """
    Check if a line is a valid segment line and return the parsed information.

    Returns:
    - A tuple (is_valid, parsed_info)
    - is_valid: bool indicating if the line is a valid segment
    - parsed_info: Tuple of (start_page, end_page, segment_name) if valid, None otherwise
    """
    if not line.startswith("PAGES"):
        return False, None

    try:
        page_range, segment_name = line.split(":", 1)
        parts = page_range.split()
        if len(parts) == 2 and "-" in parts[1]:
            start, end = map(int, parts[1].split("-"))
        else:
            start = end = int(parts[1])
        return True, (start, end, segment_name.strip())
    except (ValueError, IndexError):
        return False, None


async def prepare_documents_for_processing(agent, input_, action):
    """
    Prepare documents for processing by converting them to the right format and running OCR.

    Args:
        agent: The agent instance handling the processing
        input_: The input message body
        action: The action containing evidence documents

    Returns:
        The processed documents with OCR results
    """
    # Convert action to case and load configs
    case = convert_action_to_case(action, input_)
    agent.load_configs(input_.header_args, case)
    agent.log(f"Processing case: '{case.id}'")

    # Convert documents and extract images
    case.documents = await convert_user_inputs_to_case_documents_async(action.evidence_documents, case.id, "evidence")
    for doc in case.documents:
        if not doc.images:
            doc.images = convert_pdf_to_images(doc.fpath)
        doc.count_pages = len(doc.images)

    # Run OCR processing
    documents = await ocr_with_llm.process_documents_ocr(case.documents, agent, agent.header_args)
    return documents


if __name__ == "__main__":
    from lexter_copilot.agents_v2 import helper
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent

    # Select input mode
    input_how = "chat_worker"  # Options: request_id, case_id, cases_dir, sample, chat_worker
    case_name = "chat_worker"
    overwrite = True
    page_threshold = 10

    agent = Agent()
    input_, action = helper.prepare_input_and_action(agent.__full_name__, case_name, input_how, overwrite)

    # Set test document
    user_input = action.evidence_documents[0]
    user_input.file.cortexId = "62394"
    action.evidence_documents = [user_input]

    # Process documents
    documents = asyncio.run(prepare_documents_for_processing(agent, input_, action))
    header_args = input_.header_args

    # Segment documents
    segmented_documents = asyncio.run(segment_documents(documents, agent, header_args))
