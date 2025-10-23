from typing import List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import documents_pipeline_client as dp_client
from lexter_copilot.external_services.documents_pipeline.schemas import DocumentOut


def get_documents(
    document_ids: Optional[List[str]] = None,
    cortex_document_ids: Optional[List[str]] = None,
) -> List[DocumentOut]:
    """Get documents from Documents Pipeline or Cortex.
    Returns list of DocumentOut with document data from given document_ids or cortex_document_ids."""
    if document_ids:
        docs = _fetch_documents_from_dp(document_ids)
    elif cortex_document_ids:
        docs = _fetch_documents_from_cortex(cortex_document_ids)
    else:
        raise ValueError("Either document_ids or cortex_document_ids must be provided")

    return docs


def _fetch_documents_from_dp(document_ids: List[str]) -> List[DocumentOut]:
    """Helper function to fetch multiple documents from Documents Pipeline."""
    logger.debug(f"Fetching {len(document_ids)} documents from Documents Pipeline")
    docs_dict = dp_client.get_documents_by_ids(ids=document_ids)
    docs_dict_map = {doc["document_id"]: doc for doc in docs_dict["Items"]}

    missing_docs = [doc_id for doc_id in document_ids if doc_id not in docs_dict_map]
    if missing_docs:
        error_msg = f"Documents not found in Documents Pipeline: {missing_docs}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    return [DocumentOut(**docs_dict_map[doc_id]) for doc_id in document_ids]


def _fetch_documents_from_cortex(cortex_document_ids: List[str]) -> List[DocumentOut]:
    """Helper function to fetch multiple documents from Cortex."""
    logger.debug(f"Fetching {len(cortex_document_ids)} documents from Cortex")
    cx_docs_dicts = []
    for cortex_document_id in cortex_document_ids:
        cx_doc_dict = dp_client.backoffice_api_get_document(cortex_document_id)
        cx_docs_dicts.append(cx_doc_dict)
    cx_docs_dicts_map = {str(cx_doc["id"]): cx_doc for cx_doc in cx_docs_dicts}
    dp_doc_ids = [cx_docs_dicts_map[cortex_doc_id].get("documents_pipeline_document_id") for cortex_doc_id in cortex_document_ids]

    if None in dp_doc_ids:
        error_msg = f"No documents_pipeline_document_id found for some cortex documents: {cortex_document_ids}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    logger.debug(f"Found {len(dp_doc_ids)} documents_pipeline_ids, fetching documents")
    return _fetch_documents_from_dp(dp_doc_ids)


def get_document(document_id: Optional[str], cortex_document_id: Optional[str]) -> DocumentOut:
    """Get document from Documents Pipeline or Cortex.
    Returns DocumentOut with document data from given document_id or cortex_document_id."""
    logger.info(f"Getting document with document_id={document_id}, cortex_document_id={cortex_document_id}")

    if document_id:
        return _fetch_document_from_dp(document_id)
    elif cortex_document_id:
        return _fetch_document_from_cortex(cortex_document_id)

    error_msg = "Either document_id or cortex_document_id must be provided"
    logger.error(error_msg)
    raise ValueError(error_msg)


def _fetch_document_from_dp(document_id: str) -> DocumentOut:
    """Helper function to fetch document from Documents Pipeline."""
    logger.debug(f"Fetching document directly with document_id={document_id}")
    doc_dict = dp_client.get_document(document_id, add_text_location_get_url=True, add_location_get_url=True)
    return DocumentOut(**doc_dict)


def _fetch_document_from_cortex(cortex_document_id: str) -> DocumentOut:
    """Helper function to fetch document via Cortex."""
    logger.debug(f"Fetching document from Cortex with cortex_document_id={cortex_document_id}")
    cortex_doc_dict = dp_client.backoffice_api_get_document(cortex_document_id)
    dp_doc_id = cortex_doc_dict.get("documents_pipeline_document_id")

    if not dp_doc_id:
        error_msg = f"No document_pipeline_document_id found for cortex_document_id: {cortex_document_id}"
        logger.error(error_msg)
        raise ValueError(error_msg)

    logger.debug(f"Found documents_pipeline_id={dp_doc_id}, fetching document")
    return _fetch_document_from_dp(dp_doc_id)


if __name__ == "__main__":
    document_id = "f07fe756a3af4cb896a196efaf7469e7"
    document_id = "dd67d1ebfa0944018b4ba0c35718a063"
    document_id = None
    cortex_document_id = None
    cortex_document_id = "62394"
    cortex_document_id = "62395"
    doc = get_document(document_id, cortex_document_id)
    doc.model_dump()

    document_ids = None
    document_ids = ["f07fe756a3af4cb896a196efaf7469e7", "dd67d1ebfa0944018b4ba0c35718a063"]
    cortex_document_ids = None
    cortex_document_ids = ["62394", "62395"]
    docs = get_documents(document_ids=document_ids, cortex_document_ids=cortex_document_ids)
    docs[0].model_dump()
