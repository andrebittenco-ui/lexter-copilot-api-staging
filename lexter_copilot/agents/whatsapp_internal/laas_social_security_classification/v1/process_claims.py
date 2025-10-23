import os
import random
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

import awswrangler as wr
import boto3
import pandas as pd

from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import crud
from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1.schemas import AgentInput
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.core.step_functions import LambdaContext
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput

QUERIES_DIR = Path(AGENTS_BASE_DIR) / "whatsapp_internal/laas_social_security_classification/v1/queries"
assistant_table = get_assistant_table()
stp_func_client = boto3.client("stepfunctions")


def start_process_claims(overwrite: bool = False, max_n_claims: Optional[int] = None):
    # Get all companies that have abandoned claims
    to_process_claims = _get_claims_to_process()
    logger.info(f"Found {len(to_process_claims)} claims to process")

    # Limit number of claims if max_n_claims is specified
    if max_n_claims:
        to_process_claims = to_process_claims[:max_n_claims]
        logger.info(f"Processing only {len(to_process_claims)} claims due to max_n_claims limit")

    # Process each claim
    execution_ids = []
    # claim=to_process_claims[0]
    for claim in to_process_claims:
        agent_input = _prepare_agent_input_from_claim(claim)

        # Check if classification already exists
        existing_classification = crud.get_social_security_classification(assistant_table, agent_input.partner_id, agent_input.claim_id)

        if existing_classification and not overwrite:
            logger.info(f"Skipping already classified claim for {agent_input.claim_id}")
            continue

        stp_func_exec = _start_process_social_security_claim(agent_input)
        execution_ids.append(stp_func_exec)
        logger.info(f"Started processing claim for {agent_input.claim_id}")

    logger.info(f"Successfully started processing {len(execution_ids)} claims to social security classification")
    return execution_ids


def start_process_claims_locally(
    max_n_claims: Optional[int] = None,
    selected_claim_id: Optional[str] = None,
    shuffle: bool = False,
    overwrite: bool = False,
):
    # Get all companies that have claims to process social security classification
    to_process_claims = _get_claims_to_process()
    if shuffle:
        random.shuffle(to_process_claims)

    if max_n_claims and not selected_claim_id:
        to_process_claims = to_process_claims[:max_n_claims]
    logger.info(f"Found {len(to_process_claims)} claims to process")

    if selected_claim_id:
        to_process_claims = [c for c in to_process_claims if c["claim_id"] == selected_claim_id]
        logger.info(f"Found {len(to_process_claims)} claims to process for {selected_claim_id}")

    print([c["claim_id"] for c in to_process_claims])

    # Import agent here to avoid circular imports

    # Initialize the agent
    results = []

    # Process claims in parallel using ThreadPoolExecutor
    def process_claim(claim):
        from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1 import Agent

        try:
            agent_input = _prepare_agent_input_from_claim(claim)

            # Check if classification already exists
            existing_classification = crud.get_social_security_classification(assistant_table, agent_input.partner_id, agent_input.claim_id)

            if existing_classification and not overwrite:
                logger.info(f"Skipping already classified claim for {agent_input.claim_id}")
                return {"success": True, "claim_id": agent_input.claim_id, "result": "skipped"}

            process_input = _create_process_skill_input(agent_input)
            agent = Agent()
            result = agent.skill_predict(process_input)
            logger.info(f"Successfully processed claim for {agent_input.claim_id}")
            return {"success": True, "claim_id": agent_input.claim_id, "result": result}
        except Exception as e:
            logger.error(f"Failed to process claim for {claim['claim_id']}: {str(e)}")
            return {"success": False, "claim_id": claim["claim_id"], "error": str(e)}

    # Use ThreadPoolExecutor to process claims in parallel
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(process_claim, to_process_claims))

    # Count successes and failures
    successes = sum(1 for r in results if r["success"])
    failures = len(results) - successes

    logger.info(f"Successfully processed {successes} claims for social security classification")
    logger.info(f"Failed to process {failures} claims for social security classification")

    return results


def process_claims_with_handler_locally(
    max_n_claims: Optional[int] = None,
    selected_claim_id: Optional[str] = None,
    shuffle: bool = False,
    overwrite: bool = False,
):
    """Process claims using the chat_worker handler directly"""
    from lexter_copilot.handlers.chat_worker import handler
    from lexter_copilot.schemas.step_functions import BaseLambdaPayload

    # Get all companies that have claims to process social security classification
    to_process_claims = _get_claims_to_process()
    if shuffle:
        random.shuffle(to_process_claims)

    if max_n_claims and not selected_claim_id:
        to_process_claims = to_process_claims[:max_n_claims]
    logger.info(f"Found {len(to_process_claims)} claims to process")

    if selected_claim_id:
        to_process_claims = [c for c in to_process_claims if c["claim_id"] == selected_claim_id]
        logger.info(f"Found {len(to_process_claims)} claims to process for {selected_claim_id}")

    print([c["claim_id"] for c in to_process_claims])

    results = []

    # Process claims in parallel using ThreadPoolExecutor
    def process_claim(claim):
        try:
            agent_input = _prepare_agent_input_from_claim(claim)

            # Check if classification already exists
            existing_classification = crud.get_social_security_classification(assistant_table, agent_input.partner_id, agent_input.claim_id)

            if existing_classification and not overwrite:
                logger.info(f"Skipping already classified claim for {agent_input.claim_id}")
                return {"success": True, "claim_id": agent_input.claim_id, "result": "skipped"}

            process_input = _create_process_skill_input(agent_input)

            # Create execution_id
            execution_id = str(uuid.uuid4())

            # Create a mock context
            context = LambdaContext()
            context._aws_request_id = execution_id

            # Create the event payload using BaseLambdaPayload.create_dummy
            body = process_input.model_dump(exclude_none=True)
            body["input_type"] = "ProcessSkillInput"
            event = BaseLambdaPayload.create_dummy(body=body, execution_id=execution_id).model_dump()

            # Call the handler
            result = handler(event, context)
            logger.info(f"Successfully processed claim for {agent_input.claim_id}")
            return {"success": True, "claim_id": agent_input.claim_id, "result": result}
        except Exception as e:
            logger.error(f"Failed to process claim for {claim['claim_id']}: {str(e)}")
            return {"success": False, "claim_id": claim["claim_id"], "error": str(e)}

    # Use ThreadPoolExecutor to process claims in parallel
    with ThreadPoolExecutor(max_workers=5) as executor:
        results = list(executor.map(process_claim, to_process_claims))

    # Count successes and failures
    successes = sum(1 for r in results if r["success"])
    failures = len(results) - successes

    logger.info(f"Successfully processed {successes} claims for social security classification")
    logger.info(f"Failed to process {failures} claims for social security classification")

    return results


def _get_claims_to_process() -> List[dict]:
    """
    Gets all claims that need to be processed for social security classification
    """
    query_path = QUERIES_DIR / f"claims_to_process_{os.getenv('STAGE')}.sql"

    df = _execute_query(query_path)

    if df.empty:
        logger.info("No claims found to process social security classification")
        return []

    logger.info(f"Found {len(df)} claims to process social security classification")
    return df.to_dict("records")


def _prepare_agent_input_from_claim(claim: dict) -> AgentInput:
    """
    Prepares input for social security classification process
    """
    return AgentInput(
        partner_id=claim["partner_id"],
        claim_id=claim["claim_id"],
        # previous_lead_stage=claim["previous_lead_stage"].replace("_", " ") if claim["previous_lead_stage"] else None,
        # last_applicant_event_timestamp=claim["last_applicant_event_timestamp"],
        # should_update_claim_stage=False,
    )


def _create_process_skill_input(
    agent_input: AgentInput,
    execution_id: Optional[str] = None,
) -> ProcessSkillInput:
    """Creates a ProcessSkillInput from an AgentInput"""
    execution_id = execution_id or str(uuid.uuid4())
    return ProcessSkillInput(
        execution_id=execution_id,
        skill_id="laas_social_security_classification",
        payload=agent_input.model_dump(),
        header_args=HeaderArgs.model_validate(
            {
                "x-partner-id": agent_input.partner_id,
                "x-claim-id": agent_input.claim_id,
                "x-request-id": execution_id,
            }
        ),
    )


def _start_process_social_security_claim(agent_input: AgentInput):
    """Starts the social security classification process for a single claim"""
    input_ = _create_process_skill_input(agent_input)
    try:
        # Start step function execution
        response = stp_func_client.start_execution(
            name=input_.execution_id,
            stateMachineArn=cfg.external_services.CHAT_WORKER_STT_MCH_ARN,
            input=input_.model_dump_json(exclude_none=True),
        )
        logger.info(f"Started processing claim for {agent_input.claim_id}")
        return response["executionArn"]
    except Exception as e:
        logger.error(f"Failed to start process social security claim for {agent_input.claim_id}: {str(e)}")
        return None


def _execute_query(
    query_fpath: Path,
    params: Optional[Dict[str, Any]] = None,
    database: str = "gold_data_eng_production",
) -> pd.DataFrame:
    """
    Executes a SQL query from a file path
    """
    with open(query_fpath, "r") as f:
        query = f.read()

    if params:
        for key, value in params.items():
            query = query.replace(f"{{{{{key}}}}}", str(value))

    try:
        df = wr.athena.read_sql_query(sql=query, database=database, ctas_approach=False)
        return df
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        return pd.DataFrame()


if __name__ == "__main__":
    from lexter_copilot.agents.whatsapp_internal.laas_social_security_classification.v1.crud import export_social_security_classifications

    overwrite = False
    max_n_claims = None
    start_process_claims_locally(overwrite=overwrite, max_n_claims=max_n_claims)
    # start_process_claims(overwrite=overwrite, max_n_claims=max_n_claims)
    export_social_security_classifications(assistant_table)
