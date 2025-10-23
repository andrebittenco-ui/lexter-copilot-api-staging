from datetime import datetime
from typing import Annotated, List, Optional

from pydantic import Field, model_validator

from lexter_copilot.external_services.laas_documents_pipeline.enums import DocumentStatus, DocumentType, Provider
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.schemas.base import BaseModel_, DynamoItem

DEFAULT_PR_PROVIDER = Provider.AWS


class PreProcessConfig(BaseModel_):
    deskew: Optional[bool] = None
    remove_watermarks: Optional[bool] = None


DEFAULT_PP_CONFIG = PreProcessConfig(deskew=True)


class OptionalFields(BaseModel_):
    # upload_metadata
    ext_client_id: Optional[str] = None
    ext_document_type: Optional[str] = None
    ext_product: Optional[str] = None
    ext_request_id: Optional[str] = None
    ext_claim_id: Optional[str] = None
    pr_provider: Optional[Provider] = DEFAULT_PR_PROVIDER

    # source_metadata
    cortex_document_id: Optional[str] = None
    document_folder_id: Optional[int] = None
    source: Optional[str] = None

    # content metadata
    type: Optional[DocumentType] = None
    size: Optional[int] = None
    count_pages: Optional[int] = None

    # pdf_handler_parse
    text_location: Optional[str] = None
    blocks_location: Optional[str] = None
    word_indices_map_location: Optional[str] = None

    # audio_handler_parse
    transcription_location: Optional[str] = None
    transcription_model: Optional[str] = None

    # image_handler_parse
    description_location: Optional[str] = None
    description_model: Optional[str] = None


class Document(DynamoItem, OptionalFields):
    document_id: str = Field(default_factory=get_uuid_str)
    partner_id: str
    user_id: Optional[str] = None

    name: str
    location: str
    status: DocumentStatus

    # Audit fields
    created_by: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_by: Optional[str] = None
    updated_at: Optional[datetime] = None
    is_deleted: bool = False
    deleted_by: Optional[str] = None
    deleted_at: Optional[datetime] = None


class PostDocumentBodyIn(OptionalFields):
    partner_id: str
    user_id: Optional[str] = None

    name: Annotated[str, Field(max_length=500)]
    location: str

    pp_config: Optional[PreProcessConfig] = PreProcessConfig(deskew=True)
    pr_provider: Provider = DEFAULT_PR_PROVIDER
    skip_processing: bool = False


class DocumentOcr(BaseModel_):
    page_image_locations: List[str]
    ocr_text_locations: List[str]
    page_widths: List[int]
    page_heights: List[int]
    thumbnail_location: str
    original_location: str


class DocumentOut(Document):
    location_get_url: Optional[str] = None
    text_location_get_url: Optional[str] = None


class DocumentUploadUrlPostBody(BaseModel_):
    name: str


class ImageDocumentIn(OptionalFields):
    partner_id: str
    user_id: Optional[str] = None
    name: str
    location: str
    skip_processing: bool = False


class UploadDocument(OptionalFields):
    partner_id: str
    user_id: str
    pr_provider: Provider = Provider.LLM_V1
    skip_processing: bool = False


# Audio-specific schemas
class AudioDocument(Document):
    text: Optional[str] = None


class AudioDocumentOut(AudioDocument):
    text_location_get_url: Optional[str] = None


class AudioDocumentIn(OptionalFields):
    partner_id: str
    user_id: Optional[str] = None
    name: str
    location: str
    skip_processing: bool = False
    claim_id: Optional[str] = None

    @model_validator(mode="before")
    def validate_partner_id(cls, values):
        """Ensure partner_id is present (using partner_id instead of deprecated company_id)"""
        if "partner_id" not in values:
            raise ValueError("'partner_id' must be present")
        return values


class TranscriptionRequest(BaseModel_):
    audio_url_list: List[str]
    model_name: str = "whisper"


class TranscriptionResponse(BaseModel_):
    success: bool
    transcriptions: Optional[List[str]] = None
    message: Optional[str] = None


class GetAudioDocuments(BaseModel_):
    Items: List[AudioDocumentOut]
