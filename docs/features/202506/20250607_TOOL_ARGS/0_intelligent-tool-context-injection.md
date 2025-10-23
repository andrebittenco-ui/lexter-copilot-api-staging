# Intelligent Tool Context Injection

## Problem Statement

When working with LangChain tools, there's often a need to pass contextual data (like database connections, user sessions, configuration objects) to tool functions without exposing these parameters to the LLM for inference. The LLM should only see and provide arguments for business logic parameters, not infrastructure or context objects.

## Current Implementation Analysis

### Current Pattern
```python
# In agent execution
kwargs = {
    "claim": self.claim_mem.claim,
    "claim_config": self.claim_cfg_mem.claim_config,
    "current_agent": self.current_agent,
    "memory": self.memory,
}

# Tool argument preparation
if name in NO_ARGS_TOOL_NAMES:
    args = {"kwargs": kwargs}
else:
    args = json.loads(function_call["arguments"])
    args["kwargs"] = kwargs

# In tool definition
@tool
def escalate_to_lawyer(summary: str, **kwargs) -> ToolResult:
    """Escalate to lawyer with summary."""
    claim: Claim = kwargs.get("kwargs", {}).get("claim")
    # ... rest of implementation
```

### Issues with Current Approach
1. **Verbose extraction**: Every tool needs to extract context from nested kwargs
2. **Type safety**: No static type checking for context objects
3. **Documentation**: Context parameters aren't visible in function signatures
4. **Maintainability**: Changes to context structure require updates across all tools

## Better Approaches

### 1. Custom Args Schema (Recommended)

Use LangChain's `args_schema` parameter to explicitly define what the LLM sees:

```python
from pydantic import BaseModel, Field
from typing import Optional

class EscalateLawyerSchema(BaseModel):
    """Schema for escalate_to_lawyer tool - only LLM-visible parameters."""
    summary: str = Field(..., description="Explanation for escalation to lawyer")

# Context injection helper
class ToolContext:
    def __init__(self, claim, claim_config, current_agent, memory):
        self.claim = claim
        self.claim_config = claim_config
        self.current_agent = current_agent
        self.memory = memory

# Tool with explicit schema
@tool(args_schema=EscalateLawyerSchema)
def escalate_to_lawyer(summary: str, context: ToolContext) -> ToolResult:
    """Escalate to lawyer with summary."""
    # Direct access to typed context
    claim = context.claim
    claim_config = context.claim_config
    # ... implementation
```

### 2. Dependency Injection Pattern

Create a tool factory that injects dependencies:

```python
from functools import partial
from typing import Callable

class ToolFactory:
    def __init__(self, context: ToolContext):
        self.context = context

    def create_tool(self, tool_func: Callable) -> BaseTool:
        """Create tool with injected context."""

        # Create wrapper that injects context
        def wrapper(*args, **kwargs):
            return tool_func(*args, context=self.context, **kwargs)

        # Preserve original signature for LLM inference
        wrapper.__name__ = tool_func.__name__
        wrapper.__doc__ = tool_func.__doc__
        wrapper.__annotations__ = tool_func.__annotations__

        return tool(wrapper)

# Usage
def escalate_to_lawyer_impl(summary: str, context: ToolContext) -> ToolResult:
    """Escalate to lawyer with summary."""
    claim = context.claim
    # ... implementation

# Create tool with injected context
tool_factory = ToolFactory(context)
escalate_to_lawyer = tool_factory.create_tool(escalate_to_lawyer_impl)
```

### 3. Closure-Based Context Binding

Use closures to capture context at tool creation time:

```python
def create_tools_with_context(context: ToolContext) -> Dict[str, BaseTool]:
    """Create all tools with bound context."""

    @tool
    def escalate_to_lawyer(summary: str) -> ToolResult:
        """Escalate to lawyer with summary."""
        # Context available through closure
        claim = context.claim
        claim_config = context.claim_config
        # ... implementation

    @tool
    def register_applicant_info(applicant_info: dict) -> ToolResult:
        """Register applicant information."""
        claim = context.claim  # Available through closure
        # ... implementation

    return {
        "escalate_to_lawyer": escalate_to_lawyer,
        "register_applicant_info": register_applicant_info,
        # ... other tools
    }

# Usage in agent
tools_dict = create_tools_with_context(
    ToolContext(
        claim=self.claim_mem.claim,
        claim_config=self.claim_cfg_mem.claim_config,
        current_agent=self.current_agent,
        memory=self.memory
    )
)
```

### 4. Custom Tool Base Class

Create a base class that handles context injection:

```python
from abc import ABC, abstractmethod
from langchain_core.tools import StructuredTool

class ContextualTool(ABC):
    """Base class for tools that need context injection."""

    def __init__(self, context: ToolContext):
        self.context = context

    @abstractmethod
    def execute(self, **kwargs) -> ToolResult:
        """Execute tool logic with access to self.context."""
        pass

    def to_langchain_tool(self) -> BaseTool:
        """Convert to LangChain tool."""
        return StructuredTool.from_function(
            func=self.execute,
            name=self.__class__.__name__.lower().replace('tool', ''),
            description=self.__doc__ or f"{self.__class__.__name__} tool",
            args_schema=self.get_args_schema()
        )

    @abstractmethod
    def get_args_schema(self) -> BaseModel:
        """Return schema for LLM-visible parameters."""
        pass

class EscalateLawyerTool(ContextualTool):
    """Tool for escalating to lawyer."""

    def get_args_schema(self) -> BaseModel:
        class Schema(BaseModel):
            summary: str = Field(..., description="Escalation summary")
        return Schema

    def execute(self, summary: str) -> ToolResult:
        # Direct access to context
        claim = self.context.claim
        # ... implementation

# Usage
tools = [
    EscalateLawyerTool(context).to_langchain_tool(),
    RegisterApplicantTool(context).to_langchain_tool(),
    # ... other tools
]
```

## Implementation Recommendations

### Phase 1: Immediate Improvements
1. **Create ToolContext class**: Centralize context data structure
2. **Add type hints**: Improve IDE support and catch errors early
3. **Use args_schema**: Start with explicit schemas for new tools

### Phase 2: Systematic Refactor
1. **Choose primary pattern**: Recommend closure-based approach for simplicity
2. **Create tool factory**: Centralize tool creation with context injection
3. **Update existing tools**: Migrate incrementally

### Phase 3: Advanced Features
1. **Context validation**: Add runtime checks for required context
2. **Tool composition**: Support tools that depend on other tools
3. **Dynamic context**: Support context that changes during execution

## Example Migration

### Before (Current)
```python
@tool
def escalate_to_lawyer(summary: str, **kwargs) -> ToolResult:
    claim: Claim = kwargs.get("kwargs", {}).get("claim")
    claim_config: ClaimConfig = kwargs.get("kwargs", {}).get("claim_config")
    current_agent: SubAgent = kwargs.get("kwargs", {}).get("current_agent")
    # ... implementation
```

### After (Recommended)
```python
def create_escalate_to_lawyer_tool(context: ToolContext) -> BaseTool:
    @tool
    def escalate_to_lawyer(summary: str) -> ToolResult:
        """Escalate to lawyer with summary.

        Args:
            summary: Explanation for escalation to lawyer
        """
        # Clean, typed access to context
        claim = context.claim
        claim_config = context.claim_config
        current_agent = context.current_agent
        # ... implementation

    return escalate_to_lawyer
```

## Benefits of Improved Approach

1. **Type Safety**: Static type checking for context objects
2. **Cleaner Code**: No more nested kwargs extraction
3. **Better Documentation**: Context requirements are explicit
4. **Easier Testing**: Context can be easily mocked
5. **Performance**: No runtime dictionary lookups
6. **Maintainability**: Changes to context structure are centralized

## Considerations

- **Memory Usage**: Closure-based approach may retain references longer
- **Serialization**: Some patterns may complicate tool serialization
- **Backward Compatibility**: Migration needs to be carefully planned
- **Testing**: New patterns require updated test strategies

Choose the approach that best fits your team's preferences and existing codebase structure. The closure-based approach offers the best balance of simplicity and functionality for most use cases.
