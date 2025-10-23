# LLM Invoke Service

## Responsibility

The LLM Invoke Service provides functional utilities for making structured calls to LLMs (Large Language Models) with integrated context management. This service centralizes all LLM invocation logic and provides a clean functional interface for agents to interact with LLMs without creating circular dependencies.

## What it does

- **LLM Creation**: Creates and configures LLM instances based on agent specifications
- **Context Integration**: Seamlessly integrates multiple context sources:
  - **Memory Pieces**: Agent memory containing claim data, messages, configurations, etc.
  - **Knowledge Blocks**: Dynamic knowledge components that provide domain-specific information
  - **Support Documents**: Documents that will be sent alongside the response
  - **SubAgent Configuration**: Agent-specific settings like model, temperature, tools, etc.
- **Message Preparation**: Builds properly formatted message lists with system prompts, chat history, and context
- **Step Operations**: Tracks LLM invocations and tool executions via Step Operations
- **Error Handling**: Provides robust error handling and timeout management

## Key Features

### Functional Design
The service uses pure functions that are stateless and avoid circular imports by accepting all required context as parameters rather than depending on agent instance state.

### Template System
Supports a rich template system for dynamic content injection:
- `{{/memory/MEMORY_KEY}}` - Injects memory piece content
- `{{/kb/KNOWLEDGE_BLOCK_CODE}}` - Injects knowledge block content
- `{{current_date}}` - Injects current date
- `{{current_dynamic_status_by_stage}}` - Injects dynamic status
- Custom variables via `replace_map`

### Flexible Callback System
Uses callbacks for logging and alerting to avoid dependencies:
- `add_llm_step_operation_fn` - For logging LLM step operations
- `alert_blocks_and_docs_usage_fn` - For alerting about resource usage

## Usage

```python
from lexter_copilot.services.llm_invoke import invoke_llm

# Basic usage
response = invoke_llm(
    agent=my_agent,
    messages=conversation_messages,
    memory=agent_memory,
    current_agent_name="MyAgent",
    feature_flags=["flag1", "flag2"],
    header_args=request_headers,
    request_id="unique-request-id",
    skill_name="my_skill",
    skill_version="v1"
)

# With additional context
response = invoke_llm(
    agent=my_agent,
    messages=conversation_messages,
    memory=agent_memory,
    current_agent_name="MyAgent",
    feature_flags=["flag1", "flag2"],
    header_args=request_headers,
    request_id="unique-request-id",
    skill_name="my_skill",
    skill_version="v1",
    # Optional context
    selected_blocks=knowledge_blocks,
    support_docs=support_documents,
    change_instructions="Additional instructions",
    replace_map={"custom_var": "value"},
    # Optional callbacks
    add_llm_step_operation_fn=my_logging_function,
    alert_blocks_and_docs_usage_fn=my_alerting_function
)
```

## Avoiding Circular Imports

This service helps avoid circular imports by:

1. **No Agent Dependencies**: Does not import or depend on agent classes
2. **Parameter-Based**: All required data is passed as parameters
3. **Callback Pattern**: Uses callbacks for agent-specific operations like logging
4. **Minimal Imports**: Only imports essential dependencies (memory, knowledge blocks, support docs)

## Integration Points

### Memory System
Integrates with the memory system to inject contextual information:
- Claim data, message history, configurations
- Automatic template replacement for memory placeholders

### Knowledge Blocks
Dynamically includes relevant knowledge blocks:
- Domain-specific guidelines and procedures
- Examples and best practices
- Formatted for LLM consumption

### Support Documents
Manages support document context:
- Informs LLM about documents being sent
- Provides guidance on document usage
- Prevents unnecessary agent transfers when docs are being sent

### SubAgent Configuration
Respects agent-specific configurations:
- Model selection and parameters
- Tool binding and choices
- Complete prompt vs. instruction-based prompts

## Error Handling

The service provides comprehensive error handling:
- Tracks execution success/failure via Step Operations
- Propagates exceptions with proper context
- Maintains timeout controls
- Logs errors for debugging

This functional approach makes LLM invocations more maintainable, testable, and helps prevent circular import issues common in agent-based architectures.
