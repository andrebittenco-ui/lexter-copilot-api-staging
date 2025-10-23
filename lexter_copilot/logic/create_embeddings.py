import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import openai

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.llm_config import get_llm_api_config_with_ghost

main_config, ghost_config = get_llm_api_config_with_ghost()
main_api_key, main_base_url = main_config

client = openai.OpenAI(
    base_url=main_base_url,
    api_key=main_api_key,
)

# Cliente ghost se disponível
ghost_client = None
if ghost_config:
    ghost_api_key, ghost_base_url = ghost_config
    ghost_client = openai.OpenAI(
        base_url=ghost_base_url,
        api_key=ghost_api_key,
    )


def _make_ghost_embedding_request(
    texts: Union[str, List[str]], extra_body: Optional[Dict[str, Any]] = None, action: str = "ghost_embedding_request"
) -> None:
    """
    Faz uma chamada ghost (background) para testar a geração de embeddings na API alternativa.
    Esta função não retorna resultado e não deve afetar o fluxo principal.
    """
    if not ghost_client:
        return

    try:
        attempts = 3
        for attempt in range(attempts):
            try:
                logger.debug(f"Ghost embedding attempt {attempt + 1}/{attempts} for {action}")
                ghost_client.embeddings.create(input=texts, model="text-embedding-3-large", dimensions=256, extra_body=extra_body)
                logger.info(f"Ghost embedding request successful for {action}")
                return
            except Exception as e:
                if attempt == attempts - 1:
                    logger.warning(f"Ghost embedding request failed after {attempts} attempts for {action}: {str(e)}")
                    return
                logger.debug(f"Ghost embedding attempt {attempt + 1} failed for {action}: {str(e)}")
                time.sleep(1)
    except Exception as e:
        logger.warning(f"Ghost embedding request error for {action}: {str(e)}")


def create_embedding_chunked(
    texts: Union[str, List[str]],
    extra_body: Optional[Dict[str, Any]] = None,
    chunk_size: int = 15,
) -> List[List[float]]:
    """Creates embeddings by breaking input into chunks with ghost request support.

    Args:
        texts: Single text string or list of text strings to embed
        extra_body: Optional extra parameters to pass to the embedding API
        chunk_size: Maximum number of texts to process in each chunk (default: 15)

    Returns:
        List of embeddings, one per input text
    """

    # Executar ghost request em background se disponível
    if ghost_client:
        import threading

        threading.Thread(target=_make_ghost_embedding_request, args=(texts, extra_body, "create_embedding_chunked_ghost"), daemon=True).start()

    # For single text, no chunking needed
    if isinstance(texts, str):
        result = create_embedding(texts, extra_body)
        return [i.embedding for i in result.data]

    # Process lists of texts in chunks
    text_chunks = [texts[i : i + chunk_size] for i in range(0, len(texts), chunk_size)]
    logger.info(f"Created {len(text_chunks)} chunks for {len(texts)} texts")

    # Process chunks in parallel
    with ThreadPoolExecutor() as executor:
        # Map chunks to futures
        chunk_futures = {executor.submit(create_embedding, chunk, extra_body): chunk_idx for chunk_idx, chunk in enumerate(text_chunks)}

        # Initialize results array
        ordered_results = [None] * len(chunk_futures)

        # Collect results in order as they complete
        for future in as_completed(chunk_futures):
            chunk_idx = chunk_futures[future]
            chunk_result = future.result()
            ordered_results[chunk_idx] = chunk_result.data

    # Combine all embeddings into single list
    all_embeddings = []
    for chunk_embeddings in ordered_results:
        all_embeddings.extend([i.embedding for i in chunk_embeddings])

    return all_embeddings


def create_embedding(
    texts: Union[str, List[str]],
    extra_body: Optional[Dict[str, Any]] = None,
) -> openai.types.CreateEmbeddingResponse:
    attempts = 3

    # Log input texts info
    if isinstance(texts, str):
        logger.info(f"Creating embedding for single text of length {len(texts)}")
    else:
        total_len = sum(len(text) for text in texts)
        logger.info(f"Creating embedding for {len(texts)} texts with total length {total_len}")

    # Executar ghost request em background se disponível
    if ghost_client:
        import threading

        threading.Thread(target=_make_ghost_embedding_request, args=(texts, extra_body, "create_embedding_ghost"), daemon=True).start()

    for attempt in range(attempts):
        try:
            logger.info(f"Attempt {attempt + 1}/{attempts} to create embedding")
            return client.embeddings.create(input=texts, model="text-embedding-3-large", dimensions=256, extra_body=extra_body)
        except Exception as e:
            if attempt == attempts - 1:  # Last attempt
                raise
            logger.warning(f"Embedding creation failed on attempt {attempt + 1}/{attempts}: {str(e)}")
            time.sleep(1)  # Add small delay between retries


def test_get_headnote_embedding():
    import random
    import threading

    logger.info("Starting headnote embedding test with 20 concurrent requests")

    # task_num = 0
    def run_embedding(task_num):
        thread_name = threading.current_thread().name
        logger.debug(f"Task {task_num} [{thread_name}]: Starting embedding")

        fpath = Path("/workspaces/lexter-copilot-api/lexter_copilot/assets/headnote_list_example.json")
        with fpath.open("r") as f:
            headnote_list = json.load(f)
        random.shuffle(headnote_list)
        logger.debug(f"Task {task_num} [{thread_name}]: Loaded {len(headnote_list)} headnotes")

        # Expand headnote_list to be 50 times bigger
        headnote_list = headnote_list * 10
        logger.debug(f"Task {task_num} [{thread_name}]: Expanded to {len(headnote_list)} headnotes")

        extra_body = {"metadata": {"trace_id": "test_id", "session_id": "test_session", "trace_user_id": "test_user"}}
        embedding = create_embedding_chunked(headnote_list, extra_body)
        logger.info(f"Task {task_num} [{thread_name}]: Generated embeddings {len(embedding)}x{len(embedding[0])}")

    with ThreadPoolExecutor(max_workers=5) as executor:
        logger.info("Created thread pool with 5 workers")
        # Submit 20 tasks to be executed across 5 threads
        futures = [executor.submit(run_embedding, i) for i in range(10)]

        # Wait for all tasks to complete
        for i, future in enumerate(futures):
            future.result()
            logger.debug(f"{i} - |Completed task {i+1}/{len(futures)}")

    logger.info("All embedding tasks completed successfully")
