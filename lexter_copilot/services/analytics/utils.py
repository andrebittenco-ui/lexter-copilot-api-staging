"""Analytics Service Utils - Utility functions for LLM invocation and data processing."""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from langchain_core.messages import BaseMessage

from lexter_copilot import schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.schemas.whatsapp import SubAgent


def prepare_analytics_extra_body(
    service_name: str = "analytics_service",
    agent_name: str = "analytics_agent",
    version: str = "1.0",
) -> Dict[str, Any]:
    """Prepare metadata for analytics LLM invocations."""

    agent_name_version = f"{service_name}-{version}"
    metadata_dict: Dict[str, Any] = {
        "trace_name": agent_name_version,
        "generation_name": agent_name,
        "generation_id": f"{datetime.now().strftime('%Y-%m-%d-%H-%M-%S.%f')} - {agent_name}",
        "tags": cfg.langfuse.tags.copy(),
    }
    metadata_dict["tags"] += [agent_name_version, f"service:{service_name}", f"version:{version}"]

    # Set a default user for analytics operations
    metadata_dict["trace_user_id"] = "analytics_system"
    metadata_dict["session_id"] = "analytics_session"
    metadata_dict["trace_metadata"] = {"subagent_name": agent_name}

    metadata = schemas.LiteLLMMetadata(**metadata_dict)
    return {"metadata": metadata.model_dump(exclude_none=True)}


def invoke_analytics_agent(
    agent: SubAgent,
    context: Dict[str, Any],
    question: Optional[str] = None,
    timeout: int = 60,
) -> BaseMessage:
    """
    Invoke a SubAgent for analytics operations.

    Args:
        agent: The SubAgent to invoke
        context: Context data for the agent
        question: Optional question for the agent
        timeout: Request timeout in seconds

    Returns:
        BaseMessage response from the LLM
    """
    logger.debug(f"Invoking analytics agent: {agent.name}")

    # Create LLM with agent configuration
    llm = create_chat_openai(
        model=agent.model,
        max_tokens=agent.max_tokens,
        temperature=agent.temperature,
    )

    # Bind tools if the agent has them
    llm_runnable = llm.bind_tools(agent.tools, tool_choice=agent.tool_choice) if agent.tools else llm

    # Prepare messages
    llm_messages = prepare_analytics_messages(agent, context, question)

    # Prepare extra body for observability
    extra_body = prepare_analytics_extra_body(
        service_name="analytics_service",
        agent_name=agent.name,
    )

    try:
        response = llm_runnable.invoke(
            input=llm_messages,
            extra_body=extra_body,
            timeout=timeout,
        )

        logger.debug(f"Analytics agent {agent.name} invoked successfully")
        return response

    except Exception as e:
        logger.error(f"Error invoking analytics agent {agent.name}: {e}")
        raise


def prepare_analytics_messages(
    agent: SubAgent,
    context: Dict[str, Any],
    question: Optional[str] = None,
) -> List[dict]:
    """
    Prepare LLM messages for analytics agents.

    Args:
        agent: The SubAgent being invoked
        context: Context data to include in the prompt
        question: Optional question to include

    Returns:
        List of formatted messages for the LLM
    """
    if agent.complete_prompt:
        # Use complete prompt format
        llm_messages = []
        for msg_template in agent.complete_prompt:
            msg = {"role": msg_template["role"], "content": msg_template["content"]}

            # Replace placeholders
            if question and "{{question}}" in msg["content"]:
                msg["content"] = msg["content"].replace("{{question}}", question)

            if "{{context}}" in msg["content"]:
                context_str = json.dumps(context, indent=2, default=str)
                msg["content"] = msg["content"].replace("{{context}}", context_str)

            # Replace other context placeholders
            for key, value in context.items():
                placeholder = "{{" + key + "}}"
                if placeholder in msg["content"]:
                    msg["content"] = msg["content"].replace(placeholder, str(value))

            llm_messages.append(msg)

        return llm_messages

    else:
        # Use instructions-based format
        system_prompt = agent.instructions

        # Replace placeholders in system prompt
        if "{{context}}" in system_prompt:
            context_str = json.dumps(context, indent=2, default=str)
            system_prompt = system_prompt.replace("{{context}}", context_str)

        for key, value in context.items():
            placeholder = "{{" + key + "}}"
            if placeholder in system_prompt:
                system_prompt = system_prompt.replace(placeholder, str(value))

        llm_messages = [{"role": "system", "content": system_prompt}]

        if question:
            llm_messages.append({"role": "user", "content": question})

        return llm_messages


def parse_agent_response(response: BaseMessage, expected_format: str = "json") -> Dict[str, Any]:
    """
    Parse agent response content into structured data.

    Args:
        response: BaseMessage response from LLM
        expected_format: Expected format of the response ('json')

    Returns:
        Parsed response data
    """
    content = str(response.content)

    if expected_format == "json":
        try:
            # Clean up common markdown formatting
            content = content.replace("```json", "").replace("```", "").strip()
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Response content: {content}")
            raise ValueError(f"Invalid JSON response from agent: {e}")

    return {"content": content}


def format_data_sample(data, max_rows: int = 5) -> str:
    """
    Format data sample for inclusion in prompts.

    Args:
        data: DataFrame or other data structure
        max_rows: Maximum number of rows to include

    Returns:
        Formatted string representation of data sample
    """
    try:
        if hasattr(data, "head"):
            # It's a DataFrame
            sample = data.head(max_rows)
            return sample.to_string()
        elif isinstance(data, list):
            # It's a list
            sample = data[:max_rows]
            return str(sample)
        else:
            # Other data types
            return str(data)[:500] + "..." if len(str(data)) > 500 else str(data)
    except Exception as e:
        logger.warning(f"Error formatting data sample: {e}")
        return "Data sample unavailable"


def format_data_statistics(data) -> str:
    """
    Format data statistics for inclusion in prompts.

    Args:
        data: DataFrame or other data structure

    Returns:
        Formatted string representation of data statistics
    """
    try:
        if hasattr(data, "describe"):
            # It's a DataFrame
            stats = data.describe()
            return stats.to_string()
        elif hasattr(data, "__len__"):
            # Has length
            return f"Length: {len(data)}"
        else:
            return "Statistics unavailable"
    except Exception as e:
        logger.warning(f"Error formatting data statistics: {e}")
        return "Statistics unavailable"
