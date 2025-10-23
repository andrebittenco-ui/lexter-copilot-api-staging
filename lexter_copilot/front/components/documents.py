import boto3
import streamlit as st

from lexter_copilot.external_services.clients import documents_pipeline_client as dp_client
from lexter_copilot.external_services.documents_pipeline.schemas import DocumentOut
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.utils import get_bucket_and_key

s3_client = boto3.client("s3")


def get_document(col: st, document_id: str) -> DocumentOut:
    document_resp = dp_client.get_document(document_id)
    if not document_resp:
        col.error("Documento não encontrado")
        col.stop()
    return DocumentOut(**document_resp)


def get_document_cortex(col: st, cortex_document_id: int) -> DocumentOut:
    print("cortex_document_id", cortex_document_id)
    document_resp = dp_client.get_documents(cortex_document_ids=[cortex_document_id], *{})
    document_resp = document_resp["Items"][0]
    if not document_resp:
        col.error("Documento não encontrado")
        col.stop()
    return DocumentOut(**document_resp)


def show_document_ui(col: st, document_id: str):
    document = get_document(col, document_id)

    with col.expander(f"Documento: {document.document_id}", expanded=True):
        col1, col2 = col.columns([1, 1])
        col1.write(f"**ID:** {document.document_id}")
        col1.write(f"**ID no Cortex:** {document.cortex_document_id}")
        col2.write(f"**Nome:** {document.name}")
        col2.write(f"**Data de Criação:** {document.created_at}")
        download_document_button(col, document)


def download_document_button(col: st, document: DocumentOut):
    doc_bytes = download_document(document.location)
    col.download_button(
        "⬇️ Baixar",
        doc_bytes,
        file_name=document.name,
        key=get_uuid_str(),
        use_container_width=True,
    )


def download_document(location: str) -> bytes:
    bucket, key = get_bucket_and_key(location)
    resp = s3_client.get_object(Bucket=bucket, Key=key)
    return resp["Body"].read()
