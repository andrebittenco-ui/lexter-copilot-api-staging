"""Core LLM Invoke Service for structured LLM invocations with context management."""
import random
import re
from copy import deepcopy
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from langchain_core.messages import BaseMessage

from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.lite_llm import create_chat_openai
from lexter_copilot.external_services.llm_load_balancer.schemas import LiteLLMMetadata
from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services import knowledge_blocks as kb
from lexter_copilot.services.support_docs import SupportDoc


def invoke_llm(
    agent: SubAgent,
    messages: List[dict],
    current_agent_name: str,
    current_agent_version: str,
    feature_flags: List[str],
    header_args: Any,
    request_id: str,
    skill_name: str,
    skill_version: str,
    memory: Optional[AgentMemory] = None,
    change_instructions: Optional[str] = None,
    extra_memory_msg: Optional[dict] = None,
    selected_blocks: Optional[List[kb.KnowledgeBlock]] = None,
    support_docs: Optional[List[SupportDoc]] = None,
    appended_messages: Optional[List[dict]] = None,
    replace_map: Optional[Dict[str, str]] = None,
    timeout: int = 60,
    # Callback functions for logging and alerting
    add_llm_step_operation_fn: Optional[Callable] = None,
    alert_blocks_and_docs_usage_fn: Optional[Callable] = None,
    claim: Optional[Claim] = None,
) -> BaseMessage:
    """Invoke the LLM with prepared messages and tools.

    This function handles:
    - LLM creation and configuration
    - Message preparation with system prompts, memory, knowledge blocks, and support docs
    - Execution history tracking
    - Step operation logging
    - Error handling and timeout management

    Args:
        agent: SubAgent configuration with model, tools, and instructions
        messages: List of conversation messages
        memory: Agent memory containing all memory pieces

        current_agent_name: Name of the current agent for logging
        feature_flags: List of enabled feature flags
        header_args: Request header arguments for tracing
        request_id: Unique request identifier for tracking
        skill_name: Name of the skill for trace identification
        skill_version: Version of the skill for trace identification
        change_instructions: Optional additional instructions
        extra_memory_msg: Optional extra memory message to append
        selected_blocks: Knowledge blocks to include in context
        support_docs: Support documents to include in context
        appended_messages: Additional messages to append
        replace_map: String replacements for template variables
        timeout: Request timeout in seconds
        add_llm_step_operation_fn: Callback for logging LLM step operations
        alert_blocks_and_docs_usage_fn: Callback for alerting about resource usage

    Returns:
        BaseMessage: Response from the LLM

    Raises:
        Exception: If LLM invocation fails
    """
    # Set defaults
    selected_blocks = selected_blocks or []
    support_docs = support_docs or []
    replace_map = replace_map or {}

    # Create and configure LLM
    llm = create_chat_openai(
        model=agent.model,
        max_tokens=agent.max_tokens,
        temperature=agent.temperature,
        feature_flags=feature_flags,
    )
    llm_runnable = llm.bind_tools(agent.tools, tool_choice=agent.tool_choice) if agent.tools else llm

    # Prepare messages for LLM
    llm_messages = _prepare_llm_messages(
        agent=agent,
        messages=messages,
        memory=memory,
        change_instructions=change_instructions,
        extra_memory_msg=extra_memory_msg,
        selected_blocks=selected_blocks,
        support_docs=support_docs,
        appended_messages=appended_messages,
        replace_map=replace_map,
    )

    try:
        # Prepare metadata for observability
        extra_body = None
        if header_args:
            skill_name_version = f"{skill_name}-{skill_version}"
            metadata_dict = {
                "trace_name": skill_name_version,
                "generation_name": f"{current_agent_name}-{current_agent_version}",
                "generation_id": f"{datetime.now().strftime('%Y-%m-%d-%H-%M-%S.%f')} - {current_agent_name}",
                "tags": cfg.langfuse.tags.copy() if cfg.langfuse.tags else [],
                "trace_user_id": header_args.user_id if header_args.user_id else "user_id_not_found",
            }

            # Add skill-specific tags following the pattern from utils.py
            metadata_dict["tags"] += [skill_name_version, f"agent:{skill_name}", f"version:{skill_version}"]

            if header_args.request_id:
                metadata_dict["trace_id"] = header_args.request_id

            if header_args.claim_id and header_args.partner_id:
                metadata_dict["session_id"] = f"{header_args.claim_id}-{header_args.partner_id}"

            if header_args.claim_id:
                metadata_dict["tags"].append(f"claim_id:{header_args.claim_id}")

            if header_args.partner_id:
                metadata_dict["tags"].append(f"partner_id:{header_args.partner_id}")

            if claim:
                metadata_dict["tags"].append(f"benefit:{claim.benefit}")
                metadata_dict["tags"].append(f"claim_stage:{claim.stage}")

            metadata_dict["trace_metadata"] = {"subagent_name": current_agent_name}
            if header_args.partner_id:
                metadata_dict["trace_metadata"]["partner_id"] = header_args.partner_id

            metadata = LiteLLMMetadata(**metadata_dict)
            extra_body = {"metadata": metadata.model_dump(exclude_none=True)}

        # Invoke LLM
        response = llm_runnable.invoke(
            input=llm_messages,
            extra_body=extra_body,
            timeout=timeout,
        )

        # Log step operation if callback provided
        if add_llm_step_operation_fn:
            add_llm_step_operation_fn(
                current_agent_name=current_agent_name,
                generation_name=agent.name,
                langfuse_url=urls.langfuse_trace(request_id),
                knowledge_blocks_codes=[block.code for block in selected_blocks],
                support_docs_codes=[doc.code for doc in support_docs],
            )

        # Alert about resource usage if callback provided
        if alert_blocks_and_docs_usage_fn:
            alert_blocks_and_docs_usage_fn(selected_blocks, support_docs)

        return response

    except Exception:
        raise


def _prepare_llm_messages(
    agent: SubAgent,
    messages: List[dict],
    memory: Optional[AgentMemory],
    change_instructions: Optional[str],
    extra_memory_msg: Optional[dict],
    selected_blocks: List[kb.KnowledgeBlock],
    support_docs: List[SupportDoc],
    appended_messages: Optional[List[dict]],
    replace_map: Dict[str, str],
) -> List[dict]:
    """Prepare LLM messages with system prompt and chat history."""
    if agent.complete_prompt:
        return _prepare_llm_messages_complete_prompt(
            agent=agent,
            memory=memory,
            change_instructions=change_instructions,
            extra_memory_msg=extra_memory_msg,
            selected_blocks=selected_blocks,
            support_docs=support_docs,
            appended_messages=appended_messages,
            replace_map=replace_map,
        )

    # Standard message preparation
    system_prompt = deepcopy(agent.instructions)

    # Apply change instructions
    if change_instructions:
        system_prompt += "\n\nInstruções adicionais do revisor: " + change_instructions

    # Replace current date placeholder
    system_prompt = system_prompt.replace("{{current_date}}", str(datetime.now().date()))

    # Replace memory placeholders
    if memory:
        system_prompt = memory.replace_memory_placeholders(system_prompt)

    # Replace knowledge blocks placeholders
    system_prompt = _replace_knowledge_blocks_placeholders(system_prompt)

    # Replace custom variables
    for key, value in replace_map.items():
        placeholder = "{{" + key + "}}"
        system_prompt = system_prompt.replace(placeholder, value)

    # Build message list
    llm_messages = [{"role": "system", "content": system_prompt}] + messages

    # Add extra memory message
    if extra_memory_msg:
        llm_messages.append(extra_memory_msg)

    # Add knowledge blocks message
    if selected_blocks:
        kb_llm_message = kb.format_knowledge_blocks_message(selected_blocks, role="system")
        llm_messages.insert(1, kb_llm_message)

    # Add support docs message
    support_docs_msg = _generate_support_docs_message(support_docs, agent)
    if support_docs_msg:
        llm_messages.append(support_docs_msg)

    # Add appended messages
    if appended_messages:
        llm_messages.extend(appended_messages)

    return llm_messages


def _prepare_llm_messages_complete_prompt(
    agent: SubAgent,
    memory: Optional[AgentMemory],
    change_instructions: Optional[str],
    extra_memory_msg: Optional[dict],
    selected_blocks: List[kb.KnowledgeBlock],
    support_docs: List[SupportDoc],
    appended_messages: Optional[List[dict]],
    replace_map: Dict[str, str],
) -> List[dict]:
    """Prepare LLM messages using complete prompt format."""
    llm_messages = deepcopy(agent.complete_prompt)

    # Add knowledge blocks at the beginning
    if selected_blocks:
        kb_llm_message = kb.format_knowledge_blocks_message(selected_blocks, role="system")
        llm_messages.insert(1, kb_llm_message)

    # Replace memory placeholders in all messages
    if memory:
        for llm_msg in llm_messages:
            llm_msg["content"] = memory.replace_memory_placeholders(llm_msg["content"])

    # Replace knowledge blocks placeholders in all messages
    for llm_msg in llm_messages:
        llm_msg["content"] = _replace_knowledge_blocks_placeholders(llm_msg["content"])

    # Replace custom variables in all messages
    for key, value in replace_map.items():
        placeholder = "{{" + key + "}}"
        for llm_msg in llm_messages:
            if placeholder in llm_msg["content"]:
                llm_msg["content"] = llm_msg["content"].replace(placeholder, value)

    # Apply change instructions to system message
    if change_instructions:
        sys_msg = llm_messages[0]
        sys_msg["content"] += "\n\nInstruções adicionais do revisor: " + change_instructions

    # Add extra memory message
    if extra_memory_msg:
        llm_messages.append(extra_memory_msg)

    # Add support docs message
    support_docs_msg = _generate_support_docs_message(support_docs, agent)
    if support_docs_msg:
        llm_messages.append(support_docs_msg)

    # Add appended messages
    if appended_messages:
        llm_messages.extend(appended_messages)

    return llm_messages


DEFAULT_NUM_EXAMPLES = 2
DEFAULT_TRIPLE_QUOTES = True


def _replace_knowledge_blocks_placeholders(content: str) -> str:
    """
    Replace knowledge block placeholders in text with actual content.

    Args:
        content: The text containing placeholders.
        num_examples: Number of examples to include from the block (default: 2).
        triple_quotes: If True, wrap block content in triple quotes.
    """
    kb_pattern = r"\{\{/kb/([^}]+)\}\}"
    matches = re.findall(kb_pattern, content)

    if not matches:
        return content

    for kb_code in matches:
        placeholder = "{{/kb/" + kb_code + "}}"
        kb_block = kb.get_one(kb_code)
        num_examples = DEFAULT_NUM_EXAMPLES
        triple_quotes = DEFAULT_TRIPLE_QUOTES

        if kb_block:
            block_content = f"{kb_block.name}:\n"
            if triple_quotes:
                block_content += "```\n"
            block_content += f"{kb_block.content}"
            if kb_block.examples:
                selected_examples = random.sample(kb_block.examples, min(len(kb_block.examples), num_examples))
                block_content += f"\nExemplos: {'; '.join(selected_examples)}"
            if triple_quotes:
                block_content += "\n```"
            replacement = block_content
            content = content.replace(placeholder, replacement)
        else:
            content = content.replace(placeholder, "")

    return content


def _generate_support_docs_message(support_docs: List[SupportDoc], agent: SubAgent) -> Optional[dict]:
    """Generate a developer message about support documents using the support docs service logic."""
    if not support_docs:
        return None

    # Import here to avoid circular imports
    from lexter_copilot.services.support_docs.logic import format_support_docs_message

    # Check if agent has transfer tools to add specific guidance
    has_transfer_tools = any("transfer_to" in tool.name for tool in (agent.tools or []))

    return format_support_docs_message(support_docs, has_transfer_tools=has_transfer_tools)
