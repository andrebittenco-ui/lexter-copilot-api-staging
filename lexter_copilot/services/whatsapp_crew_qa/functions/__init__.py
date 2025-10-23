"""QA analysis functions for WhatsApp crew quality assurance."""

import json
from typing import TypeVar

from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.schemas.base import BaseModel_, HeaderArgs
from lexter_copilot.schemas.whatsapp import SubAgent
from lexter_copilot.services.llm_invoke import invoke_llm
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_inappropriate_tone import ToneAnalysisResult, analyze_tone_and_communication
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_repetitive_responses import RepetitiveAnalysisResult, analyze_repetitive_responses
from lexter_copilot.services.whatsapp_crew_qa.functions.detect_unavailable_services import (
    UnavailableServicesAnalysisResult,
    analyze_unavailable_services,
)

T = TypeVar("T", bound=BaseModel_)


def invoke_qa_analysis_llm(
    agent: SubAgent,
    memory: AgentMemory,
    header_args: HeaderArgs,
    result_class: type[T],
) -> T:
    """Generic function to invoke LLM for QA analysis and parse the result."""
    response = invoke_llm(
        agent=agent,
        messages=[],
        current_agent_name=agent.name,
        current_agent_version=agent.version,
        feature_flags=[],
        header_args=header_args,
        request_id=header_args.request_id,
        skill_name="whatsapp_crew_qa",
        skill_version="1.0.0",
        memory=memory,
        replace_map={},
    )

    tool_calls = response.additional_kwargs.get("tool_calls")
    if not tool_calls:
        raise ValueError(f"Expected tool call response from {agent.name} agent")

    tool_call = tool_calls[0]
    function_call = tool_call["function"]
    json_args = json.loads(function_call["arguments"])
    return result_class.model_validate(json_args)


__all__ = [
    "analyze_repetitive_responses",
    "RepetitiveAnalysisResult",
    "analyze_unavailable_services",
    "UnavailableServicesAnalysisResult",
    "analyze_tone_and_communication",
    "ToneAnalysisResult",
    "invoke_qa_analysis_llm",
]
