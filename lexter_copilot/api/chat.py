import uuid
from typing import List, Optional, Tuple

import boto3
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, HTTPException
from starlette import status

from lexter_copilot import enums, lexter_events, schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table, get_table
from lexter_copilot.core.router import LoggerRouteHandler, extract_headers
from lexter_copilot.core.security import check_auth
from lexter_copilot.crud import messages as m_crud
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.lexter_nlp_light.s3 import get_presigned_url_from_location
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput, StartProcessSkillInput, StartProcessSkillOutput
from lexter_copilot.services.claim_execution import crud as execution_crud
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import ClaimExecutionDB

router = APIRouter(route_class=LoggerRouteHandler)


assistant_table = get_assistant_table()


def process_skill_locally(input_: ProcessSkillInput, execution_id: str) -> StartProcessSkillOutput:
    """Process skill locally/synchronously."""
    logger.info("Processing skill locally")
    from lexter_copilot.logic.process_skill import process_skill_handler

    process_skill_handler(input_)
    response = StartProcessSkillOutput(
        execution_id=execution_id,
        status="COMPLETED",
        executionArn=None,  # No execution ARN for local processing
    )
    logger.info("Local processing completed successfully")
    return response


def handle_claim_execution_queue(claim_id: str, execution_id: str, input_: ProcessSkillInput) -> Optional[StartProcessSkillOutput]:
    """
    Handle claim execution queue logic.

    Returns StartProcessSkillOutput if execution should be queued, None if processing should continue.
    """
    logger.info(f"Processing claim execution queue for claim_id: {claim_id}")

    # Get all current executions for this claim
    current_executions = execution_crud.get_all_claim_executions_by_claim(table=assistant_table, claim_id=claim_id)

    # Check if there's already a running execution
    has_running_execution = any(execution.status == ClaimExecutionStatus.PROCESSING for execution in current_executions)

    # Create claim execution record
    execution_db = ClaimExecutionDB(
        claim_id=claim_id,
        execution_id=execution_id,
        status=ClaimExecutionStatus.ACCEPTED,
        input=input_,
    )
    try:
        execution_crud.insert_claim_execution(assistant_table, execution_db)
        logger.info(f"Created claim execution record: {execution_id} for claim {claim_id}")
    except Exception as e:
        logger.error(f"Failed to create claim execution record: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create claim execution record: {str(e)}")

    if has_running_execution:
        logger.info(f"Found running execution for claim {claim_id}, add to queue")
        return StartProcessSkillOutput(
            execution_id=execution_id,
            status="ACCEPTED",
            error=f"Another execution is already running for claim {claim_id}",
        )
    logger.info(f"No running execution found for claim {claim_id}, proceeding with normal processing")
    return None


@router.post(
    "/start_process_skill",
    tags=["Skill"],
    response_model=StartProcessSkillOutput,
)
def start_process_skill(
    body: StartProcessSkillInput,
    header_args: HeaderArgs = Depends(extract_headers),
    _=Depends(check_auth),
) -> StartProcessSkillOutput:
    logger.info("Received request")
    try:
        sfn_client = boto3.client("stepfunctions")

        execution_id = prepare_execution_id(header_args.request_id)
        input_ = ProcessSkillInput(
            **body.model_dump(),
            execution_id=execution_id,
            header_args=HeaderArgs(**header_args.model_dump()),
        )

        # Check if we should add a delay for Ask Docs to Client agent
        if should_delay_for_ask_docs_agent(input_) and not input_.initial_wait_seconds:
            input_.initial_wait_seconds = 240  # 4 minutes delay
            logger.info("Adding 240 second delay for Ask Docs to Client agent")

        logger.info(f"Prepared input. execution_id: {execution_id}")

        # Claim Execution Queue Logic
        claim_id = header_args.claim_id
        if claim_id:
            queue_response = handle_claim_execution_queue(claim_id, execution_id, input_)
            if queue_response:
                return queue_response

        if cfg.PROCESS_SKILL_LOCAL:
            return process_skill_locally(input_, execution_id)

        response = sfn_client.start_execution(
            name=execution_id,
            stateMachineArn=cfg.external_services.CHAT_WORKER_STT_MCH_ARN,
            input=input_.model_dump_json(exclude_none=True),
        )
        if response.get("executionArn"):
            logger.info(f"Successfully started execution for chat {response['executionArn']}")
            response = StartProcessSkillOutput(
                execution_id=execution_id,
                status="ACCEPTED",
                executionArn=response["executionArn"],
            )
            logger.info("Returning output")
        else:
            error_msg = "Failed to start execution"
            logger.error(error_msg)
            response = StartProcessSkillOutput(
                execution_id=execution_id,
                status="FAILED",
                error=error_msg,
            )
    except Exception as e:
        error_msg = f"Error while processing request. Error: {e}"
        logger.error(error_msg)
        response = StartProcessSkillOutput(
            execution_id=execution_id,
            status="FAILED",
            error=error_msg,
        )
    return response


def should_delay_for_ask_docs_agent(body: ProcessSkillInput) -> bool:
    """
    Determines if the request should be delayed based on whether the
    'Ask Docs to Client' agent will be used.

    Returns True if delay should be applied, False otherwise.
    """
    # Check if sleep is disabled by feature flag
    if feature_flags.SKIP_SLEEP_ENABLE in body.feature_flags:
        return False

    # Check if the subagent_name is explicitly set to "Ask Docs to Client"
    payload = body.payload or {}
    subagent_name = payload.get("subagent_name")

    if subagent_name == "Ask Docs to Client":
        return True

    # If no subagent name is provided, we can't predict reliably
    # The agent will determine this based on message history
    return False


@router.post(
    "/location_to_presigned_url",
    tags=["Skill"],
    response_model=schemas.LocationToPresignedUrlOutput,
    response_model_exclude_none=True,
)
def location_to_presigned_url(
    body: schemas.LocationToPresignedUrlInput,
    _=Depends(check_auth),
):
    logger.info("Received request")
    try:
        s3_client = boto3.client("s3")
        presigned_url = get_presigned_url_from_location(s3_client, body.location, expiration=60 * 60)
        output = schemas.LocationToPresignedUrlOutput(
            status="SUCCESS",
            presigned_url=presigned_url,
        )
        logger.info("Returning output")
    except Exception as e:
        error_msg = f"Error while processing request. Error: {e}"
        output = schemas.LocationToPresignedUrlOutput(
            status="FAILURE",
            error_message=error_msg,
        )
        logger.error(error_msg)
    return output


@router.post("/executions", tags=["Chat"], response_model=schemas.PostChatMessageResp)
@router.post("/chat_message", tags=["Chat"], response_model=schemas.PostChatMessageResp)
def post_chat_message(
    body: schemas.PostChatMessageBody,
    header_args: HeaderArgs = Depends(extract_headers),
    auth=Depends(check_auth),
):
    logger.info("Received request")
    try:
        sfn_client = boto3.client("stepfunctions")
        body = schemas.PostChatMessageBody.model_validate(body)
        body.header_args = HeaderArgs(**header_args.model_dump())
        logger.debug("header_args: %s", str(header_args.model_dump()))

        table = get_table()
        session_id, company_id, user_id, messages = get_session_fields_from_body(body)
        m_crud.try_upsert_session_and_messages(table, session_id, company_id, user_id, messages)
        logger.info("Inserted session and messages")

        # Check if we should add a delay for Ask Docs to Client agent
        if should_delay_for_ask_docs_agent_chat_message(body) and not body.initial_wait_seconds:
            body.initial_wait_seconds = 240  # 4 minutes delay
            logger.info("Adding 240 second delay for Ask Docs to Client agent")

        execution_id = prepare_execution_id(header_args.request_id)
        response = sfn_client.start_execution(
            name=execution_id,
            stateMachineArn=cfg.external_services.CHAT_WORKER_STT_MCH_ARN,
            input=body.model_dump_json(exclude_none=True),
        )
        if response.get("executionArn"):
            logger.info(f"Successfully started execution for chat {response['executionArn']}")
            response = schemas.PostChatMessageResp(execution_id=execution_id, status="ACCEPTED", executionArn=response["executionArn"])
            logger.info("Returning output")
        else:
            error_msg = "Failed to start execution"
            logger.error(error_msg)
            response = schemas.PostChatMessageResp(execution_id=execution_id, status="FAILED", error=error_msg)
    except Exception as e:
        error_msg = f"Error while processing request. Error: {e}"
        logger.error(error_msg)
        response = schemas.PostChatMessageResp(execution_id=execution_id, status="FAILED", error=error_msg)
    return response


def get_session_fields_from_body(
    body: schemas.PostChatMessageBody,
) -> Tuple[Optional[str], Optional[str], Optional[str], List[schemas.Message]]:
    session_id = body.header_args.session_id
    company_id = body.header_args.company_id
    user_id = body.header_args.user_id
    messages = body.messages
    return session_id, company_id, user_id, messages


def should_delay_for_ask_docs_agent_chat_message(body: schemas.PostChatMessageBody) -> bool:
    """
    Determines if the chat message request should be delayed based on whether the
    'Ask Docs to Client' agent will likely be used.

    Returns True if delay should be applied, False otherwise.
    """
    # Check if sleep is disabled by feature flag
    if feature_flags.SKIP_SLEEP_ENABLE in body.feature_flags:
        return False

    # For chat messages, we can't easily predict which agent will be used
    # without duplicating the agent selection logic. For now, we'll be conservative
    # and not add delays to chat messages unless there's a clear indicator.
    return False


@router.delete("/executions/{execution_id}", tags=["Chat"], response_model=schemas.DelStopExecutionResp)
def stop_execution(
    execution_id: str,
    header_args: HeaderArgs = Depends(extract_headers),
):
    logger.info("Received request")
    try:
        # send start event
        lexter_events.send_event(header_args, enums.Action.STOP_COPILOT_EXECUTION, enums.SubAction.START, external_id=execution_id)
        logger.info("start event sent")

        sfn_client = boto3.client("stepfunctions")

        execution_arn = prepare_execution_arn_from_id(execution_id)

        try:
            describe_response = sfn_client.describe_execution(executionArn=execution_arn)
            current_status = describe_response["status"]

            logger.info(f"Current execution status: {current_status}")

            if current_status in ["SUCCEEDED", "FAILED", "TIMED_OUT", "ABORTED"]:
                error_msg = f"Execution has already completed with status: {current_status}"
                logger.warning(error_msg)
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=error_msg)

            resp = sfn_client.stop_execution(executionArn=execution_arn)
            logger.info(f"Stopped execution '{execution_arn}'. Response: {resp}")

            # send end event
            lexter_events.send_event(header_args, enums.Action.STOP_COPILOT_EXECUTION, enums.SubAction.END, external_id=execution_id)
            logger.info("end event sent")

            response = schemas.DelStopExecutionResp(status="ACCEPTED")

        except sfn_client.exceptions.ExecutionDoesNotExist:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Execution not found")

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_msg = e.response["Error"]["Message"]
            logger.error(f"AWS client error: {error_code} - {error_msg}")
            if error_code == "ValidationException":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid execution ARN: {error_msg}")
            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"AWS client error: {error_msg}")

    except HTTPException as http_exc:
        raise http_exc

    except Exception as e:
        error_msg = f"Unexpected error while processing request: {str(e)}"
        logger.error(error_msg)
        raise HTTPException(status_code=500, detail=error_msg)

    return response


def prepare_execution_id(request_id: Optional[str]) -> str:
    execution_id = request_id or uuid.uuid4().hex
    return execution_id


def prepare_execution_arn_from_id(execution_id: str) -> str:
    execution_arn_preamble = cfg.external_services.CHAT_WORKER_STT_MCH_ARN.replace("stateMachine", "execution")
    execution_arn = f"{execution_arn_preamble}:{execution_id}"
    return execution_arn


if __name__ == "__main__":
    import os

    from lexter_copilot.agents.chat.legal_questions.schemas import AgentInput, AgentOutput
    from lexter_copilot.api_client import LexterCopilotApi
    from lexter_copilot.schemas.skills import StartProcessSkillInput, SuccessProcessSkillOutput

    # Set up API client
    api_url = os.getenv("LEXTER_COPILOT_API_URL", "http://localhost:8000")
    auth_token = os.getenv("LEXTER_COPILOT_AUTH_TOKEN", "test-token")
    lc_client = LexterCopilotApi(api_url=api_url, auth_token=auth_token)

    # Set up header args - using proper field names from samples
    header_args = HeaderArgs.model_validate(
        {
            "x-user-id": "test-user-789",
            "x-company-id": "test-company-456",
            "x-session-id": f"test-session-{uuid.uuid4().hex}",
            "x-request-id": f"test-request-{uuid.uuid4().hex}",
            "x-platform": "test-platform",
            "x-company-product": "test-product",
            "x-device": "test-device",
            "x-source": "test-source",
        }
    )

    # Use the legal question input from samples
    legal_question_input = {
        "question": "DA RESPONSABILIDADE CIVIL DA RÉ E DO DANO MORAL E MATERIAL SOFRIDO PELA AUTORA No presente caso, a Autora sofreu danos materiais e morais em decorrência de um procedimento estético mal sucedido realizado pela Ré. A responsabilidade civil da clínica odontológica é evidente, tendo em vista que o serviço não foi prestado com a qualidade esperada e causou prejuízos à saúde e à imagem profissional da Autora. Conforme dispõe o artigo 14 do Código de Defesa do Consumidor (Lei nº 8.078/90), o fornecedor de serviços responde, independentemente da existência de culpa, pela reparação dos danos causados aos consumidores por defeitos relativos à prestação dos serviços. No caso em tela, os defeitos no serviço são incontestáveis diante das lesões corporais sofridas pela Autora após a realização do procedimento estético na clínica da Ré. Ademais, segundo o artigo 186 do Código Civil (Lei nº 10.406/02), aquele que por ação ou omissão voluntária, negligência ou imprudência violar direito e causar dano a outrem ainda que exclusivamente moral comete ato ilícito. Neste sentido, resta claro que houve uma violação ao direito personalíssimo da integridade física da Autora bem como ao seu direito à imagem enquanto influenciadora digital. O artigo 927 do mesmo diploma legal reforça tal entendimento ao afirmar que aquele que por ato ilícito causar dano a outrem fica obrigado a repará-lo. Portanto é indubitável tanto o dever jurídico imposto à Ré para compensar os danos materiais quanto morais experimentados pela Autora quanto sua responsabilização pelos eventos adversos resultantes do tratamento estético inadequado. Por fim cabe mencionar também as disposições contidas nos artigos 948 e seguintes do Código Civil referentes às modalidades de indenizações cabíveis nestas circunstâncias incluindo aquelas relativas aos lucros cessantes pelo fato de Barbara ter perdido oportunidades comerciais valiosas além das consequências negativas sobre sua atividade laboral nas redes sociais especialmente no Instagram onde exerce grande parte de seu trabalho frente ao público-alvo comprometendo assim diretamente seus rendimentos habituais. Considerando o argumento apresentado, quais são os outros artigos legais que atendem ao contexto?",
        "area": "Responsabilidade Civil",
    }

    # Create skill input
    body = StartProcessSkillInput(
        skill_id="legal_questions",
        payload=AgentInput.model_validate(legal_question_input).model_dump(),
    )

    print(f"Starting legal question test with request_id: {header_args.get('x-request-id')}")

    # Execute the skill
    resp = lc_client.post_start_process_skill(body, header_args=header_args)

    if resp.executionArn:
        print(f"Execution started: {resp.executionArn}")

        # Wait for execution to complete
        output_dict = lc_client.wait_execution(resp.executionArn)

        # Validate output
        output = SuccessProcessSkillOutput.model_validate(output_dict)
        agent_output = AgentOutput.model_validate(output.payload)

        print("Test completed successfully!")
        print(f"Answer: {agent_output.answer}")
    else:
        print(f"Failed to start execution: {resp.status}")
        if hasattr(resp, "error"):
            print(f"Error: {resp.error}")
