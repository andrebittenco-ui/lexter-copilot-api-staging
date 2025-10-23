import asyncio
import logging
import os
import zipfile

import boto3
import botocore.exceptions as boto3_exceptions
import yaml

from lexter_copilot.agents_v2.base import BaseAgent
from lexter_copilot.core.database import get_table
from lexter_copilot.crud import cases
from lexter_copilot.experiments.utils import try_get_execution_data
from lexter_copilot.schemas import cases as case_schemas


def generate_qa_report(
    request_id: str,
    bucket_name: str,
    s3_client: boto3.client,
) -> str:
    """Generate QA report for a given request_id."""
    logging.basicConfig(level=logging.DEBUG)
    logger = logging.getLogger(__name__)

    input_data, _ = try_get_execution_data(request_id)
    if not input_data:
        raise Exception(f"No input data found for request id: {request_id}")

    logger.debug(f"Input data retrieved: {input_data}")

    headers = input_data.header_args
    logger.debug(f"Headers: {headers}")

    table = get_table()
    case = cases.get_case(table, case_id=headers.request_id, load_documents=True, load_task_executions=True)

    if not case:
        raise Exception(f"No case found for request id: {request_id}")

    logger.debug(f"Case retrieved: {case}")

    qa_agent = BaseAgent(agent_location="pieces/agnostic_complaint/v12")
    qa_agent.load_configs(headers, case)
    logger.debug("QA Agent configs loaded")

    qa_tasks = load_qa_tasks()
    logger.debug(f"QA Tasks loaded: {qa_tasks}")

    try:
        asyncio.run(run_all_tasks(qa_agent, qa_tasks))
    except Exception as e:
        logger.error(f"Error running QA tasks: {str(e)}")
        raise

    results = {task.name: getattr(qa_agent.case, task.name, None) for task in qa_tasks}

    try:
        zip_filename = "results.zip"

        with zipfile.ZipFile(zip_filename, "w") as zipf:
            for key, value in results.items():
                if not value:
                    continue
                qa_result = value["0"]["output"]
                md_filename = f"/tmp/{key}.html"
                with open(md_filename, "w") as md_file:
                    md_file.write(qa_result)
                zipf.write(md_filename, os.path.basename(md_filename))
                logger.debug(f"Written and zipped result for task: {key}")

        object_key = f"/qa_results/{request_id}/results.zip"

        s3_client.upload_file(zip_filename, bucket_name, object_key)
        logger.debug(f"Uploaded results to S3 bucket: {bucket_name}")

        download_link = s3_client.generate_presigned_url("get_object", Params={"Bucket": bucket_name, "Key": object_key}, ExpiresIn=3600)
        return download_link

    except boto3_exceptions.ClientError as e:
        logger.error(f"S3 operation failed: {str(e)}")
        raise
    except IOError as e:
        logger.error(f"File operation failed: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        raise
    finally:
        # Cleanup temporary files
        if os.path.exists(zip_filename):
            os.remove(zip_filename)
        for task in qa_tasks:
            md_filename = f"/tmp/{task.name}.md"
            if os.path.exists(md_filename):
                os.remove(md_filename)


def load_qa_tasks() -> list:
    """Load QA tasks from tasks directory."""

    qa_tasks = list()

    tasks_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "tasks")
    for filename in os.listdir(tasks_path):
        if filename.endswith(".yaml") or filename.endswith(".yml"):
            with open(os.path.join(tasks_path, filename), "r") as file:
                task_config = yaml.safe_load(file)
                loaded_task = create_task_instance(task_config)
                qa_tasks.append(loaded_task)

    return qa_tasks


def create_task_instance(task_config: dict) -> case_schemas.BaseTask:
    task_name, task_data = next(iter(task_config.items()))

    task_data["name"] = task_name
    task_data["pos"] = 0
    task_data["overwrite"] = True

    if task_data.get("type") == "direct_prompt":
        task = case_schemas.DirectPromptTask.model_validate(task_data)
    elif task_data.get("type") == "agent_prompt":
        task = case_schemas.AgentPromptTask.model_validate(task_data)
    else:
        # Default to agent prompt
        task = case_schemas.AgentPromptTask.model_validate(task_data)

    return task


async def run_all_tasks(qa_agent: BaseAgent, qa_tasks):
    """Run all QA tasks."""

    tasks = [qa_agent.start_task(task) for task in qa_tasks]
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    generate_qa_report("441efc88-2956-45e9-8769-e855f58a9b6d")
