import base64
import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from lexter_copilot.auth import schemas as auth_schemas
from lexter_copilot.auth.middleware import LaasUserAuthMiddleware
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.router import LoggerRouteHandler
from lexter_copilot.core.security import check_auth
from lexter_copilot.schemas.base import DynamoDBResponse
from lexter_copilot.services.claim_configs import crud as config_crud
from lexter_copilot.services.claim_configs.logic import add_document_download_urls
from lexter_copilot.services.claim_configs.schemas import (
    ClaimConfig,
    ClaimConfigDB,
    UpdateAudioConfigRequest,
    UpdateCurrentAgentRequest,
    UpdatePrefersAudioRequest,
    UpdateVoiceConfigRequest,
)

# Hardcoded partner_id for all endpoints
PARTNER_ID = "my partner_id"

router = APIRouter(
    route_class=LoggerRouteHandler,
    tags=["Claim Config"],
)
auth_middleware = LaasUserAuthMiddleware()


def validate_auth_context(auth_context: auth_schemas.AuthorizedLaasUserContext) -> None:
    """Validate authentication context has required fields"""
    if not auth_context.user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid User ID")


@router.post(
    "/claim-config",
    response_model=ClaimConfig,
    status_code=status.HTTP_201_CREATED,
)
async def create_claim_config(
    request: Request,
    config: ClaimConfig,
    _=Depends(auth_middleware),
) -> ClaimConfig:
    """Create a new claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Convert ClaimConfig to ClaimConfigDB for database storage
        config_db = ClaimConfigDB(**config.model_dump())

        table = get_assistant_table()
        config_crud.insert_claim_config(table, config_db)

        return config
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating claim config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create claim config",
        )


@router.get(
    "/claim-configs",
    response_model=DynamoDBResponse,
    status_code=status.HTTP_200_OK,
)
async def get_all_claim_configs(
    request: Request,
    limit: int = Query(default=100, ge=1, le=1000),
    last_evaluated_key: Optional[str] = Query(default=None, description="Base64 encoded last evaluated key for pagination"),
    should_add_document_download_urls: bool = Query(default=True),
    search_term: Optional[str] = Query(default=None, description="Search term to filter by claim_id or current_agent_name"),
    sort_field: Optional[str] = Query(default=None, description="Field to sort by"),
    sort_direction: Optional[str] = Query(default=None, description="Sort direction: 'asc' or 'desc'"),
    _=Depends(auth_middleware),
) -> DynamoDBResponse:
    """Get all claim configs with pagination, search, and sorting"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Decode last_evaluated_key if provided
        decoded_key = None
        if last_evaluated_key:
            try:
                decoded_key = json.loads(base64.b64decode(last_evaluated_key).decode("utf-8"))
            except Exception:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid last_evaluated_key format")

        table = get_assistant_table()
        response = config_crud.get_claim_configs(
            table=table, limit=limit, last_evaluated_key=decoded_key, search_term=search_term, sort_field=sort_field, sort_direction=sort_direction
        )

        # Convert items to ClaimConfigDB models and optionally add download URLs
        configs = []
        for item in response.Items:
            config = ClaimConfigDB(**item)
            if should_add_document_download_urls:
                config = add_document_download_urls(config)
            configs.append(config.model_dump())

        return DynamoDBResponse(Items=configs, LastEvaluatedKey=response.LastEvaluatedKey)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting all claim configs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim configs",
        )


@router.get(
    "/partner-claim-configs",
    response_model=DynamoDBResponse,
    status_code=status.HTTP_200_OK,
)
async def get_claim_configs_by_partner(
    request: Request,
    limit: int = Query(default=100, ge=1, le=1000),
    should_add_document_download_urls: bool = Query(default=True),
    search_term: Optional[str] = Query(default=None, description="Search term to filter by claim_id or current_agent_name"),
    sort_field: Optional[str] = Query(default=None, description="Field to sort by"),
    sort_direction: Optional[str] = Query(default=None, description="Sort direction: 'asc' or 'desc'"),
    _=Depends(auth_middleware),
) -> DynamoDBResponse:
    """Get all claim configs for a partner with pagination, search, and sorting"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        response = config_crud.get_claim_configs_by_partner(
            table=table, partner_id=PARTNER_ID, limit=limit, search_term=search_term, sort_field=sort_field, sort_direction=sort_direction
        )

        # Convert items to ClaimConfigDB models and optionally add download URLs
        configs = []
        for item in response.Items:
            config = ClaimConfigDB(**item)
            if should_add_document_download_urls:
                config = add_document_download_urls(config)
            configs.append(config.model_dump())

        return DynamoDBResponse(Items=configs, LastEvaluatedKey=response.LastEvaluatedKey)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting claim configs for partner: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim configs",
        )


@router.get(
    "/claim-config/agents",
    response_model=List[str],
    status_code=status.HTTP_200_OK,
)
async def get_agents(
    request: Request,
    _=Depends(auth_middleware),
) -> List[str]:
    """Get all available agent names"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Hardcoded list of agents from constants.py
        agents = [
            "Front Desk",
            "Client Advocate",
            "Triage Agent",
            "Retry Contact",
            "Social Security Triage",
            "Audit Triage Completeness",
            "Audit Disqualification",
            "Maternity Allowance or Death Benefit Pension Triage",
            "Maternity Allowance Triage",
            "Death Benefit Pension Triage",
            "Case Summary Lawyer",
            "Smart Reply",
            "Ask Docs to Client",
            "Applicant Info Agent",
            "Contract Agent",
            "Signature Guide Agent",
            "Should Add Extra Memory",
            "Create Reliability Memory",
            "Create Conflict Resolution Memory",
            "Negotiation Agent",
            "Knowledge Block Selector",
            "Support Doc Selector",
        ]

        return agents
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting agents: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve agents",
        )


@router.get(
    "/claim-config/languages",
    response_model=List[str],
    status_code=status.HTTP_200_OK,
)
async def get_languages(
    request: Request,
    _=Depends(auth_middleware),
) -> List[str]:
    """Get all available language codes"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Supported language codes for Google Cloud Text-to-Speech
        languages = [
            "pt-BR",  # Portuguese (Brazil)
            "en-US",  # English (US)
            "es-ES",  # Spanish (Spain)
            "fr-FR",  # French (France)
            "de-DE",  # German (Germany)
        ]

        return languages
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting languages: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve languages",
        )


@router.get(
    "/claim-config/voices/{language_code}",
    response_model=List[str],
    status_code=status.HTTP_200_OK,
)
async def get_voices_by_language(
    request: Request,
    language_code: str,
    _=Depends(auth_middleware),
) -> List[str]:
    """Get available voice names for a specific language"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        # Voice names by language for Google Cloud Text-to-Speech
        voice_mapping = {
            "pt-BR": ["pt-BR-Standard-A", "pt-BR-Standard-B", "pt-BR-Standard-C", "pt-BR-Wavenet-A", "pt-BR-Wavenet-B"],
            "en-US": ["en-US-Standard-A", "en-US-Standard-B", "en-US-Standard-C", "en-US-Wavenet-A", "en-US-Wavenet-B"],
            "es-ES": ["es-ES-Standard-A", "es-ES-Standard-B", "es-ES-Standard-C", "es-ES-Wavenet-A", "es-ES-Wavenet-B"],
            "fr-FR": ["fr-FR-Standard-A", "fr-FR-Standard-B", "fr-FR-Standard-C", "fr-FR-Wavenet-A", "fr-FR-Wavenet-B"],
            "de-DE": ["de-DE-Standard-A", "de-DE-Standard-B", "de-DE-Standard-C", "de-DE-Wavenet-A", "de-DE-Wavenet-B"],
        }

        if language_code not in voice_mapping:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Language '{language_code}' not supported")

        return voice_mapping[language_code]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting voices for language {language_code}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve voices",
        )


@router.get(
    "/claim-config/{claim_id}",
    response_model=Optional[ClaimConfig],
    status_code=status.HTTP_200_OK,
)
async def get_claim_config(
    request: Request,
    claim_id: str,
    should_add_document_download_urls: bool = Query(default=True),
    _=Depends(auth_middleware),
) -> Optional[ClaimConfig]:
    """Get a claim config by claim ID"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        config = config_crud.get_claim_config(table, claim_id)
        if not config:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim config not found")
        if should_add_document_download_urls:
            config = add_document_download_urls(config)
        return config
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting claim config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim config",
        )


@router.patch(
    "/claim-config/{claim_id}",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def update_claim_config(
    request: Request,
    claim_id: str,
    update_data: dict,
    _=Depends(auth_middleware),
) -> bool:
    """Update a claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        return config_crud.update_claim_config(table, PARTNER_ID, claim_id, update_data)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating claim config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update claim config",
        )


@router.patch(
    "/claim-config/{claim_id}/current-agent",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def update_claim_config_current_agent(
    request: Request,
    claim_id: str,
    update_data: UpdateCurrentAgentRequest,
    _=Depends(auth_middleware),
) -> bool:
    """Update the current agent name for a claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        return config_crud.update_claim_config_current_agent(table, PARTNER_ID, claim_id, update_data.current_agent_name)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating claim config current agent: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update claim config current agent",
        )


@router.patch(
    "/claim-config/{claim_id}/prefers-audio",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def update_claim_config_prefers_audio(
    request: Request,
    claim_id: str,
    update_data: UpdatePrefersAudioRequest,
    _=Depends(auth_middleware),
) -> bool:
    """Update the prefers_audio setting for a claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        return config_crud.update_claim_config_prefers_audio(table, PARTNER_ID, claim_id, update_data.prefers_audio)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating claim config prefers audio: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update claim config prefers audio",
        )


@router.patch(
    "/claim-config/{claim_id}/voice-config",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def update_claim_config_voice_config(
    request: Request,
    claim_id: str,
    update_data: UpdateVoiceConfigRequest,
    _=Depends(auth_middleware),
) -> bool:
    """Update the voice configuration for a claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        voice_config_data = update_data.model_dump(exclude_none=True)
        return config_crud.update_claim_config_voice_config(table, PARTNER_ID, claim_id, voice_config_data)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating claim config voice config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update claim config voice config",
        )


@router.patch(
    "/claim-config/{claim_id}/audio-config",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def update_claim_config_audio_config(
    request: Request,
    claim_id: str,
    update_data: UpdateAudioConfigRequest,
    _=Depends(auth_middleware),
) -> bool:
    """Update the audio configuration for a claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        audio_config_data = update_data.model_dump(exclude_none=True)
        return config_crud.update_claim_config_audio_config(table, PARTNER_ID, claim_id, audio_config_data)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating claim config audio config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update claim config audio config",
        )


@router.delete(
    "/claim-config/{claim_id}",
    response_model=bool,
    status_code=status.HTTP_200_OK,
)
async def delete_claim_config(
    request: Request,
    claim_id: str,
    _=Depends(auth_middleware),
) -> bool:
    """Delete a claim config"""
    try:
        auth_context = request.state.auth_context
        validate_auth_context(auth_context)

        table = get_assistant_table()
        return config_crud.delete_claim_config(table, PARTNER_ID, claim_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting claim config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete claim config",
        )


# The following endpoint uses basic auth and is intended for internal services.
# It differs from the GET endpoint above, which uses JWT-based authentication
# to identify the user and retrieve the partner_id from the token.
@router.get(
    "/basic-auth/claim-config/{partner_id}/{claim_id}",
    response_model=Optional[ClaimConfig],
    status_code=status.HTTP_200_OK,
)
async def get_claim_config_basic_auth(
    partner_id: str,
    claim_id: str,
    should_add_document_download_urls: bool = Query(default=True),
    _=Depends(check_auth),
) -> Optional[ClaimConfig]:
    """Get a claim config by claim ID using basic auth"""
    try:
        table = get_assistant_table()
        config = config_crud.get_claim_config(table, claim_id, partner_id=partner_id)
        if not config:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim config not found")
        if should_add_document_download_urls:
            config = add_document_download_urls(config)
        return config
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting claim config: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve claim config",
        )
