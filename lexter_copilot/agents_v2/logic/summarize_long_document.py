import asyncio
import re
from textwrap import dedent
from typing import List, Optional, Sequence

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services import lite_llm
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_no_repeated_words
from lexter_copilot.schemas.base import HeaderArgs

base_metadata_dict = {"tags": ["summarize_doc"], "mask_input": True, "mask_output": True}

MAX_SIMULTANEOUS_REQUESTS = 20


class SummarizeResult(BaseModel):
    summary: str
    chunk_summaries: List[str]
    total_chunks: int
    successful_chunks: int


async def summarize_long_document(
    agent,
    text: str,
    case_context: str,
    llm_params: dict = {"temperature": 0.2, "deploymentName": "gemini-1.5-flash"},
    chunk_size: int = 15000,
    chunk_overlap: int = 3000,
    token_max: int = 60000,
    header_args: Optional[HeaderArgs] = None,
) -> SummarizeResult:
    """Summarizes a long document using a map-reduce approach with parallel processing."""
    logger.info(f"Starting document summarization with params: chunk_size={chunk_size}, overlap={chunk_overlap}, token_max={token_max}")

    if not text.strip():
        logger.warning("Empty text provided for summarization")
        return SummarizeResult(summary="", chunk_summaries=[], total_chunks=0, successful_chunks=0)

    docs = _split_text_into_chunks(text, chunk_size, chunk_overlap)
    if not docs:
        logger.warning("Text splitting produced no chunks")
        return SummarizeResult(summary=text, chunk_summaries=[], total_chunks=0, successful_chunks=0)

    logger.info(f"Processing {len(docs)} chunks in parallel")
    external_id = f"summarize_{hash(text)}"

    # Process with LLM using semaphore
    semaphore = asyncio.Semaphore(MAX_SIMULTANEOUS_REQUESTS)
    summaries = await asyncio.gather(
        *[
            _process_chunk_with_semaphore(
                doc=doc,
                semaphore=semaphore,
                agent=agent,
                case_context=case_context,
                llm_params=llm_params,
                external_id=external_id,
                header_args=header_args,
            )
            for doc in docs
        ]
    )

    summaries = [s for s in summaries if s]
    if not summaries:
        logger.error("All chunk summarizations failed")
        return SummarizeResult(summary=text, chunk_summaries=[], total_chunks=len(docs), successful_chunks=0)

    logger.info(f"Successfully summarized {len(summaries)}/{len(docs)} chunks. Combining summaries...")
    final_summary = await _combine_summaries(agent, summaries, case_context, llm_params, token_max, external_id, header_args)

    result = SummarizeResult(
        summary=final_summary, chunk_summaries=[doc.page_content for doc in summaries], total_chunks=len(docs), successful_chunks=len(summaries)
    )
    logger.info(f"Document summarization completed. Success rate: {result.successful_chunks}/{result.total_chunks} chunks")
    return result


async def _process_chunk_with_semaphore(
    doc: Document,
    semaphore: asyncio.Semaphore,
    agent,
    case_context: str,
    llm_params: dict,
    external_id: str,
    header_args: Optional[HeaderArgs] = None,
) -> Optional[Document]:
    """Process a single chunk with semaphore control."""
    async with semaphore:
        try:
            return await _summarize_chunk(agent, doc, case_context, llm_params, external_id, header_args)
        except Exception as e:
            logger.error(f"Error processing chunk: {str(e)}")
            return None


def _split_text_into_chunks(text: str, chunk_size: int, chunk_overlap: int) -> List[Document]:
    """Splits text into chunks, using page tags if present or character length if not."""
    if not text.strip():
        return []

    # Check for page tags
    pages = re.split(r"(<page[^>]*>.*?</page>)", text, flags=re.DOTALL)
    pages = [p.strip() for p in pages if p.strip()]

    if len(pages) > 1:
        # Use page-based splitting if tags found
        logger.debug("Found page tags, using page-based splitting")
        n_pages = max(1, chunk_size // 1000)  # Rough estimate of pages per chunk
        n_pages_overlap = max(1, chunk_overlap // 1000)

        groups = []
        i = 0
        while i < len(pages):
            end_idx = min(i + n_pages, len(pages))
            group_text = "\n".join(pages[i:end_idx])
            # Store page range metadata
            metadata = {"page_range": f"páginas {i+1}-{end_idx}"}
            groups.append(Document(page_content=group_text, metadata=metadata))
            i += n_pages - n_pages_overlap

        logger.info(f"Split {len(pages)} pages into {len(groups)} groups with {n_pages} pages each and {n_pages_overlap} overlap")
        return groups
    else:
        # Fall back to character-based splitting
        logger.info("No page tags found, using character-based splitting")
        # Try RecursiveCharacterTextSplitter instead of CharacterTextSplitter
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap, separators=["\n\n", "\n", ". ", " ", ""])
        logger.info(f"Text length: {len(text)} characters")
        chunks = text_splitter.split_text(text)
        logger.info(f"Split into {len(chunks)} chunks")

        # Create Document objects with metadata
        documents = []
        for i, chunk in enumerate(chunks):
            documents.append(Document(page_content=chunk, metadata={"chunk": f"bloco {i+1}/{len(chunks)}"}))

        if documents:
            logger.info(f"First chunk length: {len(documents[0].page_content)} characters")

        logger.info(f"Split text into {len(documents)} total chunks")
        return documents


async def _summarize_chunk(
    agent, doc: Document, case_context: str, llm_params: dict, external_id: str, header_args: Optional[HeaderArgs] = None
) -> Optional[Document]:
    """Summarizes a single document chunk with retry logic."""
    messages = _create_summary_messages(doc, case_context)

    for attempt in range(3):
        try:
            logger.debug(f"Attempt {attempt + 1}/3 to summarize chunk")
            response = await lite_llm.try_call_load_balancer_proxy_async(
                base_agent=agent,
                messages=messages,
                params=llm_schemas.ChatParameters(**llm_params),
                base_metadata_dict=base_metadata_dict,
                action="summarize_chunk",
                external_id=external_id,
                header_args=header_args,
                content_validators=[validate_no_repeated_words()],
            )
            if response.success:
                summary = lite_llm.format_output(response.chat_completion)
                if summary:
                    # Preserve metadata in summarized document
                    return Document(page_content=summary, metadata=doc.metadata)
            await asyncio.sleep(2**attempt)
        except Exception as e:
            logger.error(f"Error summarizing chunk on attempt {attempt + 1}: {str(e)}")
            if attempt == 2:
                raise e
    logger.warning("All attempts to summarize chunk failed")
    return None


def _create_summary_messages(doc: Document, case_context: str) -> List[llm_schemas.Message]:
    """Creates the messages for the summary request."""
    location_info = f" ({doc.metadata.get('page_range', doc.metadata.get('chunk', ''))})" if doc.metadata else ""
    return [
        llm_schemas.Message(
            role="system",
            content=dedent(
                f"""
                Como advogado experiente, faça um resumo estruturado desta parte do documento.
                Caso haja sessões, capítulos ou outras divisões, faça um resumo para cada uma.
                Mantenha informações relevantes e importantes juridicamente, como fatos, datas, valores, artigos, etc.
                Não adicione informações que não constam no documento original.
                Lembre-se que você está analisando apenas uma parte do documento (ex: páginas 1-15).

                Contexto do caso:
                ```
                {case_context}
                ```
                """
            ).strip(),
        ),
        llm_schemas.Message(role="user", content=f"{doc.page_content}\n\nLocalização no documento:{location_info}"),
    ]


async def _combine_summaries(
    agent,
    summaries: List[Document],
    case_context: str,
    llm_params: dict,
    token_max: int,
    external_id: str,
    header_args: Optional[HeaderArgs] = None,
) -> str:
    """Combines summaries recursively until within token limit."""
    batch_size = 4
    total_tokens = _get_token_count(summaries)
    logger.info(f"Starting summary combination. Initial token count: {total_tokens}, target max: {token_max}")

    while len(summaries) > 1 and total_tokens > token_max:
        new_summaries = []
        for i in range(0, len(summaries), batch_size):
            batch_summaries = summaries[i : i + batch_size]
            if len(batch_summaries) > 1:
                logger.debug(f"Combining batch of {len(batch_summaries)} summaries")
                summary = await _reduce_batch(agent, batch_summaries, case_context, llm_params, external_id, header_args)
                # Combine metadata from batch
                combined_metadata = {"combined_from": [doc.metadata for doc in batch_summaries if doc.metadata]}
                new_summaries.append(Document(page_content=summary, metadata=combined_metadata))
            else:
                new_summaries.extend(batch_summaries)
        summaries = new_summaries
        total_tokens = _get_token_count(summaries)
        logger.info(f"Reduction iteration complete. New summary count: {len(summaries)}, token count: {total_tokens}")

    return (
        await _reduce_batch(agent, summaries, case_context, llm_params, external_id, header_args) if len(summaries) > 1 else summaries[0].page_content
    )


async def _reduce_batch(
    agent, summaries: Sequence[Document], case_context: str, llm_params: dict, external_id: str, header_args: Optional[HeaderArgs] = None
) -> str:
    """Combines a batch of document summaries into one."""
    # Format each summary with its location information
    formatted_summaries = []
    for summary in summaries:
        location = ""
        if summary.metadata:
            if "page_range" in summary.metadata:
                location = summary.metadata["page_range"]
            elif "chunk" in summary.metadata:
                location = summary.metadata["chunk"]
            elif "combined_from" in summary.metadata:
                ranges = [m.get("page_range", m.get("chunk", "")) for m in summary.metadata["combined_from"] if m]
                if ranges:
                    location = f"Combinado de: {', '.join(ranges)}"

        if location:
            formatted_summaries.append(f"RESUMO {location}:\n```\n{summary.page_content}\n```\n")
        else:
            formatted_summaries.append(f"```\n{summary.page_content}\n```\n")

    docs_text = "\n".join(formatted_summaries)
    messages = [
        llm_schemas.Message(
            role="system",
            content=dedent(
                f"""
                Você está analisando múltiplos resumos de um mesmo documento. Combine-os em um único resumo objetivo e completo, mantendo a coesão e coerência entre as partes.

                Mantenha o texto direto e estruturado, sem perder informações essenciais.
                Preserve a sequência lógica do documento original.
                Evite redundâncias e repetições desnecessárias.

                Ao combinar os resumos:
                - Identifique os pontos principais de cada seção
                - Estabeleça conexões lógicas entre as partes
                - Mantenha a linguagem clara e objetiva
                - Garanta que o resumo final seja coeso e bem estruturado

                Contexto do caso:
                {case_context}
                """
            ).strip(),
        ),
        llm_schemas.Message(role="user", content=docs_text),
    ]

    for attempt in range(3):
        try:
            logger.debug(f"Attempt {attempt + 1}/3 to reduce batch of {len(summaries)} summaries")
            response = await lite_llm.try_call_load_balancer_proxy_async(
                base_agent=agent,
                messages=messages,
                params=llm_schemas.ChatParameters(**llm_params),
                base_metadata_dict=base_metadata_dict,
                action="combine_summaries",
                external_id=external_id,
                header_args=header_args,
                content_validators=[validate_no_repeated_words()],
            )
            if response.success:
                return lite_llm.format_output(response.chat_completion)
            await asyncio.sleep(2**attempt)
        except Exception as e:
            logger.error(f"Error reducing batch on attempt {attempt + 1}: {str(e)}")
            if attempt == 2:
                return docs_text
    logger.warning("All attempts to reduce batch failed, returning original text")
    return docs_text


def _get_token_count(docs: Sequence[Document]) -> int:
    """Estimates token count from byte length."""
    return sum(len(doc.page_content.encode("utf-8")) // 3 for doc in docs)


if __name__ == "__main__":
    from lexter_copilot.agents_v2.pieces.agnostic_reply.v7 import Agent

    fpath = "/workspaces/lexter-copilot-api/lexter_copilot/data/cases/Contratual_1030326-35.2024.8.26.0114/2411202249_full_case_ocr.txt"
    with open(fpath, "r") as f:
        text = f.read()
    llm_params = {"temperature": 0.2, "deploymentName": "gemini-1.5-flash"}
    chunk_size = 15000
    chunk_overlap = 3000
    token_max = 60000
    agent = Agent()
    header_args = HeaderArgs(request_id="123", user_id="test-user-id")
    result = asyncio.run(summarize_long_document(agent, text, llm_params, chunk_size, chunk_overlap, token_max, header_args))
    print(result.model_dump_json(indent=4))
