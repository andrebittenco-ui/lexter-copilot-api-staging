import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unicodedata import normalize

import aiohttp
import requests

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.base import BaseApi
from lexter_copilot.external_services.documents_pipeline import enums
from lexter_copilot.external_services.documents_pipeline import schemas as dp_schemas

MAX_TIME = 5 * 60  # 5 minutes
INTERVAL = 5
MAX_SIMULTANEOUS_REQUESTS = 20


def _normalize_filename(filename: str) -> str:
    """Normalize filename to ASCII characters only.

    This removes accents, diacritics and other non-ASCII characters
    while preserving the basic ASCII representation.
    """
    return normalize("NFKD", filename).encode("ASCII", "ignore").decode("ASCII")


def get_content_type_from_path(fpath: Path) -> str:
    """Get appropriate content type based on file extension."""
    suffix = fpath.suffix.lower()

    # Content type mappings
    content_type_map = {
        # Image types
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
        ".tiff": "image/tiff",
        # Video types
        ".mov": "video/quicktime",
        ".mp4": "video/mp4",
        # Audio types
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".ogg": "audio/ogg",
        ".m4a": "audio/mp4",
        ".aac": "audio/aac",
        ".flac": "audio/flac",
        # Document types
        ".pdf": "application/pdf",
        ".doc": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xls": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".ppt": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".txt": "text/plain",
        ".csv": "text/csv",
        ".json": "application/json",
        ".xml": "application/xml",
    }

    return content_type_map.get(suffix, "application/octet-stream")


class DocumentsPipelineApi(BaseApi):
    def __init__(
        self,
        api_url: str,
        auth_token: str,
        **kwargs,
    ):
        super().__init__(api_url, auth_token, **kwargs)

    def get_documents_all(
        self,
        limit: Optional[int] = None,
        **kwargs,
    ) -> List[dict]:
        """Get all documents with pagination support.

        Args:
            limit: Maximum number of documents to return
            **kwargs: Additional parameters for get_documents

        Returns:
            List of document dictionaries
        """
        docs = []
        last_evaluated_key = kwargs.pop("last_evaluated_key", None)
        while True:
            docs_resp = self.get_documents(last_evaluated_key=last_evaluated_key, **kwargs)

            # Handle response format based on return_json setting
            if isinstance(docs_resp, dict):
                docs_data = docs_resp
            else:
                docs_data = docs_resp.json()

            docs.extend(docs_data.get("Items", []))
            last_evaluated_key = docs_data.get("LastEvaluatedKey")
            if last_evaluated_key is None:
                break
            if limit is not None and len(docs) >= limit:
                docs = docs[:limit]
                break
        return docs

    def get_documents(
        self,
        ids: Optional[List[str]] = None,
        company_ids: Optional[List[str]] = None,
        user_ids: Optional[List[str]] = None,
        search: Optional[str] = None,
        statuses: Optional[List[enums.DocumentStatus]] = None,
        ext_client_ids: Optional[List[str]] = None,
        ext_document_types: Optional[List[str]] = None,
        cortex_document_ids: Optional[List[str]] = None,
        sources: Optional[List[str]] = None,
        types: Optional[List[enums.DocumentType]] = None,
        upload_start_date: Optional[str] = None,
        max_created_at: Optional[datetime] = None,
        limit: Optional[int] = None,
        last_evaluated_key: Optional[str] = None,
        expiration: Optional[int] = None,
    ):
        params = {}
        append_if_not_none(params, "ids", ids)
        append_if_not_none(params, "company_ids", company_ids)
        append_if_not_none(params, "user_ids", user_ids)
        append_if_not_none(params, "search", search)
        append_if_not_none(params, "statuses", statuses)
        append_if_not_none(params, "ext_client_ids", ext_client_ids)
        append_if_not_none(params, "ext_document_types", ext_document_types)
        append_if_not_none(params, "cortex_document_ids", cortex_document_ids)
        append_if_not_none(params, "sources", sources)
        append_if_not_none(params, "types", types)
        append_if_not_none(params, "upload_start_date", upload_start_date)
        append_if_not_none(params, "max_created_at", max_created_at)
        append_if_not_none(params, "limit", limit)
        append_if_not_none(params, "last_evaluated_key", last_evaluated_key)
        append_if_not_none(params, "expiration", expiration)
        return self.request("get", "documents", params=params)

    def get_documents_by_ids(
        self,
        ids: Optional[List[str]] = None,
        expiration: Optional[int] = None,
        response_content_type: Optional[str] = None,
        response_content_disposition: Optional[str] = None,
    ):
        """Get documents by IDs with pagination support (max 10 IDs per request)."""
        if not ids:
            return {"Items": []}

        all_items = []
        batch_size = 50

        # Process IDs in batches of 50
        for i in range(0, len(ids), batch_size):
            batch_ids = ids[i : i + batch_size]

            params = {}
            append_if_not_none(params, "ids", batch_ids)
            append_if_not_none(params, "expiration", expiration)
            append_if_not_none(params, "response_content_type", response_content_type)
            append_if_not_none(params, "response_content_disposition", response_content_disposition)

            batch_response = self.request("get", "documents/by-ids", params=params)

            # Handle response format based on return_json setting
            if isinstance(batch_response, dict):
                batch_data = batch_response
            else:
                batch_data = batch_response.json()

            # Extract items from batch response
            batch_items = batch_data.get("Items", [])
            all_items.extend(batch_items)

        return {"Items": all_items}

    def get_document(
        self,
        id: str,
        add_text_location_get_url: Optional[bool] = None,
        add_location_get_url: Optional[bool] = None,
        expiration: Optional[int] = None,
        **kwargs,
    ) -> dict:
        params = {}
        append_if_not_none(params, "add_text_location_get_url", add_text_location_get_url)
        append_if_not_none(params, "add_location_get_url", add_location_get_url)
        append_if_not_none(params, "expiration", expiration)
        resp = self.request("get", f"documents/{id}", params=params, **kwargs)
        if isinstance(resp, dict):
            return resp
        return resp.json()

    def upload_and_wait_document(
        self,
        fpath: Path,
        body_in: dp_schemas.UploadDocument,
        header_args_dict: Optional[dict] = None,
    ) -> dict:
        post_doc_resp = self.upload_document(fpath, body_in, header_args_dict=header_args_dict)
        return self.wait_for_document(post_doc_resp["document_id"])

    def upload_document(
        self,
        fpath: Path,
        body_in: dp_schemas.UploadDocument,
        header_args_dict: Optional[dict] = None,
    ) -> dict:
        location = self.get_document_location(fpath)
        post_doc_body = dp_schemas.PostDocumentBodyIn(name=fpath.name, location=location, **body_in.model_dump())
        resp = self.post_document(post_doc_body, header_args_dict=header_args_dict)
        if isinstance(resp, dict):
            return resp
        return resp.json()

    def wait_for_document(
        self,
        document_id: str,
        max_time: int = MAX_TIME,
        interval: float = INTERVAL,
        add_text_location_get_url: Optional[bool] = None,
    ) -> dict:
        start = time.time()
        while True:
            time.sleep(interval)
            doc_dict = self.get_document(document_id, return_json=True, raise_for_status=True, add_text_location_get_url=add_text_location_get_url)
            if doc_dict["status"] in enums.FINISHED_PROCESSING_STATUSES:
                break
            if time.time() - start > max_time:
                raise TimeoutError("Timeout reached")
        return doc_dict

    def get_document_location(self, fpath: Path) -> str:
        """Upload file to storage and return its location."""
        upld_url = self.post_documents_upload_url(fpath.name)
        bytes_data = fpath.read_bytes()

        # Determine content type based on file extension
        content_type = get_content_type_from_path(fpath)
        headers = {"Content-Type": content_type}

        resp_put = requests.put(upld_url["url"], data=bytes_data, headers=headers)
        resp_put.raise_for_status()
        return upld_url["location"]

    def post_documents_upload_url(self, name: str) -> dict:
        normalized_name = _normalize_filename(name)
        body = dp_schemas.DocumentUploadUrlPostBody(name=normalized_name)
        resp = self.request("post", "documents/upload_url", data=body.model_dump_json(exclude_none=True))
        if isinstance(resp, dict):
            return resp
        return resp.json()

    def post_document(
        self,
        body: dp_schemas.PostDocumentBodyIn,
        header_args_dict: Optional[dict] = None,
    ):
        return self.request(
            "post",
            "documents",
            data=body.model_dump_json(exclude_none=True),
            header_args=header_args_dict,
        )

    def get_docs_texts(self, doc_ids: List[str]) -> Dict[str, str]:
        """Get text for documents."""
        if not doc_ids:
            return {}

        doc_ids = list(set(doc_ids))  # Remove duplicates

        logger.info(f"Fetching texts for {len(doc_ids)} documents")
        docs = self.get_documents_by_ids(doc_ids)["Items"]

        # Check if we're already in an event loop
        try:
            existing_loop = asyncio.get_event_loop()
            if existing_loop.is_running():
                return self._fetch_docs_texts_sync(docs)
        except RuntimeError:
            pass

        # Create new event loop when no running loop exists
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        try:
            return loop.run_until_complete(self._fetch_docs_texts_async(docs))
        finally:
            # Proper cleanup
            try:
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()
                if not loop.is_running():
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            finally:
                loop.close()

    def _fetch_docs_texts_sync(self, docs: List[dict]) -> Dict[str, str]:
        """Synchronous version of document text fetching."""
        result = {}
        for doc in docs:
            try:
                if "text_location_get_url" not in doc:
                    result[doc["document_id"]] = "Erro ao obter a descrição da imagem"
                    continue

                url = doc["text_location_get_url"]
                doc_id = doc["document_id"]
                response = requests.get(url)
                response.raise_for_status()

                try:
                    result[doc_id] = response.json()
                except json.JSONDecodeError:
                    result[doc_id] = response.text
            except Exception as e:
                logger.error(f"Error getting doc {doc.get('document_id', 'unknown')}: {str(e)}")
                result[doc["document_id"]] = "Erro ao obter a descrição da imagem/audio"
        return result

    async def _fetch_docs_texts_async(self, docs: List[dict]) -> Dict[str, str]:
        """Fetch all document texts asynchronously with concurrency control."""
        async with aiohttp.ClientSession() as session:
            semaphore = asyncio.Semaphore(MAX_SIMULTANEOUS_REQUESTS)
            tasks = []

            for doc in docs:
                doc_id = doc.get("document_id", "unknown")

                if "text_location_get_url" not in doc:
                    if "document_id" in doc:
                        tasks.append(asyncio.create_task(asyncio.sleep(0, result=(doc["document_id"], "Erro ao obter a descrição da imagem/audio"))))
                    continue

                tasks.append(
                    self._fetch_single_doc_text(
                        session=session,
                        url=doc["text_location_get_url"],
                        doc_id=doc_id,
                        semaphore=semaphore,
                    )
                )

            results = await asyncio.gather(*tasks)
            return {doc_id: doc_str for doc_id, doc_str in results}

    async def _fetch_single_doc_text(
        self,
        session: aiohttp.ClientSession,
        url: str,
        doc_id: str,
        semaphore: asyncio.Semaphore,
    ) -> Tuple[str, str]:
        """Fetch a single document text with semaphore control."""
        async with semaphore:
            try:
                async with session.get(url) as response:
                    response.raise_for_status()
                    content = await response.read()
                    try:
                        doc_str = json.loads(content.decode("utf-8"))
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        doc_str = content.decode("utf-8")
                    return doc_id, doc_str
            except Exception as e:
                logger.error(f"Error getting media doc {doc_id}: {str(e)}")
                return doc_id, "Erro ao obter a descrição da imagem"

    def get_images_presigned_urls(self, locations: List[str]) -> List[str]:
        """Get presigned URLs for images in batches to avoid URL length limits."""
        batch_size = 10
        all_presigned_urls = []

        for i in range(0, len(locations), batch_size):
            batch = locations[i : i + batch_size]
            params = {"locations": batch}
            batch_urls = self.request("get", "images/presigned-urls", params=params, return_json=True)
            all_presigned_urls.extend(batch_urls)

        return all_presigned_urls

    def post_image(
        self,
        company_id: str,
        user_id: str,
        name: str,
        location: str,
        skip_processing: bool = False,
        header_args_dict: Optional[dict] = None,
    ):
        normalized_name = _normalize_filename(name)
        body = dp_schemas.ImageDocumentIn(
            company_id=company_id,
            user_id=user_id,
            name=normalized_name,
            location=location,
            skip_processing=skip_processing,
        )
        return self.request(
            "post",
            "images",
            data=body.model_dump_json(exclude_none=True),
            header_args=header_args_dict,
        )

    ###########################################################################
    # Backoffice API
    ###########################################################################

    def backoffice_api_get_document(self, document_id: str) -> dict:
        resp = self.request("get", f"backoffice_api/documents/{document_id}")
        if isinstance(resp, dict):
            return resp
        return resp.json()

    def backoffice_api_get_document_content(self, document_id: str) -> dict:
        resp = self.request("get", f"backoffice_api/documents/{document_id}/content")
        if isinstance(resp, dict):
            return resp
        return resp.json()

    def backoffice_api_get_document_ocr(self, document_id: str) -> dict:
        resp = self.request("get", f"backoffice_api/documents/{document_id}/ocr")
        if isinstance(resp, dict):
            return resp
        return resp.json()


def append_if_not_none(params: dict, key: str, value: Optional[Any]):
    if value is not None:
        if isinstance(value, dict):
            value = json.dumps(value)
        params[key] = value
