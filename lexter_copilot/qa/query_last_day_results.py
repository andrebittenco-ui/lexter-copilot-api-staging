import logging
import time
from datetime import datetime, timedelta

import boto3
import pandas as pd

from lexter_copilot.core.config import cfg

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def query_last_day_results():
    logger.info("Starting query_last_day_results function")

    # Initialize Athena client
    athena_client = boto3.client("athena")
    logger.debug("Initialized Athena client")

    # Get yesterday's date
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
    logger.info(f"Querying data for date: {yesterday}")

    query = f"""
    SELECT DISTINCT
        date AS date,
        json_extract(le.payload, '$.agent_name') AS agent_name,
        json_extract(le.payload, '$.agent_version') AS agent_version,
        le.session_id AS session_id,
        le.request_id AS request_id
    FROM "gold_lexter_events"."lexter_events_{cfg.STAGE}" AS le
    WHERE CAST(date as date) = CAST('{yesterday}' as date)
    """
    logger.debug(f"Query: {query}")

    # Execute the query
    try:
        response = athena_client.start_query_execution(
            QueryString=query, ResultConfiguration={"OutputLocation": f"s3://{cfg.ATHENA_QUERY_RESULTS_BUCKET}/"}
        )
        logger.info("Query execution started")
    except Exception as e:
        logger.error(f"Failed to start query execution: {str(e)}")
        raise

    # Get the query execution ID
    query_execution_id = response["QueryExecutionId"]
    logger.debug(f"Query execution ID: {query_execution_id}")

    # Wait for the query to complete
    start_time = datetime.now()
    while True:
        try:
            response = athena_client.get_query_execution(QueryExecutionId=query_execution_id)
            state = response["QueryExecution"]["Status"]["State"]
            if state == "SUCCEEDED":
                logger.info(f"Query execution finished successfully after {datetime.now() - start_time}")
                break
            elif state in ["FAILED", "CANCELLED"]:
                logger.error(f"Query execution {state.lower()} after {datetime.now() - start_time}")
                logger.error(f"Reason: {response['QueryExecution']['Status'].get('StateChangeReason', 'Unknown')}")
                raise Exception(f"Query execution {state.lower()}")
            else:
                logger.debug(f"Query still running. Current state: {state}. Time elapsed: {datetime.now() - start_time}")
                time.sleep(5)  # Wait for 5 seconds before checking again
        except Exception as e:
            logger.error(f"Error while checking query status: {str(e)}", exc_info=True)
            raise

    # If the query succeeded, fetch the results and create a dataframe
    if state == "SUCCEEDED":
        try:
            data = []
            next_token = None

            while True:
                if next_token:
                    results = athena_client.get_query_results(QueryExecutionId=query_execution_id, NextToken=next_token)
                else:
                    results = athena_client.get_query_results(QueryExecutionId=query_execution_id)

                for row in results["ResultSet"]["Rows"][1:]:  # Skip the header row
                    date = row["Data"][0].get("VarCharValue", "N/A")
                    agent_name = row["Data"][1].get("VarCharValue", "N/A")
                    agent_version = row["Data"][2].get("VarCharValue", "N/A")
                    session_id = row["Data"][3].get("VarCharValue", "N/A")
                    request_id = row["Data"][4].get("VarCharValue", "N/A")
                    data.append([date, agent_name, agent_version, session_id, request_id])

                if "NextToken" not in results:
                    break
                next_token = results["NextToken"]

            df = pd.DataFrame(data, columns=["Date", "Agent Name", "Agent Version", "Session ID", "Request ID"])
            logger.info(f"Created dataframe with {len(df)} rows for {yesterday}")
            logger.debug(f"Dataframe head:\n{df.head()}")
            return df
        except Exception as e:
            logger.error(f"Error while fetching query results or creating dataframe: {str(e)}")
            raise
    else:
        logger.error(f"Query failed with state: {state}")
        raise Exception(f"Query failed with state: {state}")


if __name__ == "__main__":
    logger.info("Script started")
    # Call the function to execute the query and get results
    result_df = query_last_day_results()
    logger.info("Script completed. Shape of the dataframe: %s", result_df.shape)
