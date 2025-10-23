# Tool Args Schema Refactor - Requirements

## Current Pattern
```python
@tool
def escalate_to_lawyer(summary: str, **kwargs) -> ToolResult:
    claim: Claim = kwargs.get("kwargs", {}).get("claim")
    claim_config: ClaimConfig = kwargs.get("kwargs", {}).get("claim_config")
    current_agent: SubAgent = kwargs.get("kwargs", {}).get("current_agent")
    # ... implementation
```

## Target Pattern

### ToolContext (✅ COMPLETED in context.py)
```python
from typing import Optional
from pydantic import BaseModel
from lexter_copilot.agents.communication.laas_whatsapp_internal.schemas import SubAgent
from lexter_copilot.memory.base import AgentMemory
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.services.claim_configs.schemas import ClaimConfigDB

class ToolContext(BaseModel):
    """Context data passed to all tools for accessing shared state.

    This class centralizes all dependencies needed by tools, avoiding the need
    to pass complex kwargs structures. All external service models and
    configurations are accessible through this context.
    """

    claim: Claim = None
    claim_config: Optional[ClaimConfigDB] = None
    current_agent: SubAgent = None
    memory: AgentMemory = None
    execution_id: str
    partner_id: str
    claim_id: str

    class Config:
        arbitrary_types_allowed = True
```

### Tool Schemas (in tools.py)
```python
from pydantic import BaseModel, Field

class EscalateLawyerSchema(BaseModel):
    summary: str = Field(..., description="Explanation for escalation to lawyer")

class RegisterApplicantInfoSchema(BaseModel):
    applicant_info: dict = Field(..., description="User information dictionary")
```

### Tool Implementation (in tools.py)
```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.context import ToolContext

# Schema defined in same file
class EscalateLawyerSchema(BaseModel):
    summary: str = Field(..., description="Explanation for escalation to lawyer")

@tool(args_schema=EscalateLawyerSchema)
def escalate_to_lawyer(summary: str, context: ToolContext) -> ToolResult:
    claim = context.claim
    claim_config = context.claim_config
    current_agent = context.current_agent
    # ... implementation
    return ToolResult(...)
```

## Schemas Status

### ✅ COMPLETED: ToolContext moved to context.py

The ToolContext has been successfully moved to `lexter_copilot/agents/communication/laas_whatsapp_internal/context.py`:

#### ✅ COMPLETED: ToolContext Schema
```python
class ToolContext(BaseModel):
    """Context data passed to all tools for accessing shared state.

    This class centralizes all dependencies needed by tools, avoiding the need
    to pass complex kwargs structures. All external service models and
    configurations are accessible through this context.
    """

    claim: Claim = None
    claim_config: Optional[ClaimConfigDB] = None
    current_agent: SubAgent = None
    memory: AgentMemory = None
    execution_id: str
    partner_id: str
    claim_id: str

    class Config:
        arbitrary_types_allowed = True
```

### ✅ COMPLETED: Memory Constants in schemas.py

The following have been successfully moved to `lexter_copilot/agents/communication/laas_whatsapp_internal/schemas.py`:

#### ✅ COMPLETED: Tool Result Schemas
These classes are already in the shared schemas file:

```python
class ToolResultType(str, Enum):
    """Tipos de resultados possíveis para as tools."""
    AGENT_TRANSFER = "agent_transfer"
    SIMPLE_RESPONSE = "simple_response"
    NO_FURTHER_ACTION = "no_further_action"

class AgentTransferResult(BaseModel):
    """Resultado para transferência entre agentes."""
    agent_name: str = Field(..., description="Nome do agente para o qual transferir")
    formatted_message: Optional[str] = Field(None, description="Mensagem formatada para exibição")

class SimpleResponseResult(BaseModel):
    """Resultado simples com uma string."""
    message: str = Field(..., description="Mensagem de resposta")

class NoFurtherActionResult(BaseModel):
    """Resultado indicando que não há mais ações necessárias."""
    message: str = Field(..., description="Mensagem informativa sobre o que foi processado")

class ToolResult(BaseModel):
    """Modelo base para resultados de tools."""
    type: ToolResultType = Field(..., description="Tipo do resultado")
    content: Union[AgentTransferResult, SimpleResponseResult, NoFurtherActionResult] = Field(..., description="Conteúdo do resultado")
```

## Implementation Steps

### ✅ 1. COMPLETED: Add ToolContext to Context File
Location: `lexter_copilot/agents/communication/laas_whatsapp_internal/context.py`
- ✅ Add ToolContext Pydantic model with all external service dependencies
- ✅ Import proper dependencies: Claim, ClaimConfigDB, SubAgent, AgentMemory

### 2. Add Tool Schemas to Tools File
Location: `lexter_copilot/agents/communication/laas_whatsapp_internal/v1/tools.py`
- Add schema classes inside tools.py for each tool's parameters
- Follow naming: `{ToolName}Schema`
- Import ToolContext from context.py
- Import shared schemas from schemas.py

### 3. Update Tool Execution
Update `execute_tool_call` in `__init__.py`:
```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.context import ToolContext

def execute_tool_call(self, tool_calls: List[Dict[str, Any]]) -> ToolResult:
    tool_call = tool_calls[0]
    function_call = tool_call.get("function")
    name = function_call["name"]

    context = ToolContext(
        claim=self.claim_mem.claim,
        claim_config=self.claim_cfg_mem.claim_config,
        current_agent=self.current_agent,
        memory=self.memory,
        execution_id=self.execution_id,
        partner_id=self.partner_id,
        claim_id=self.claim_id,
    )

    llm_args = json.loads(function_call["arguments"]) if function_call["arguments"] != "{}" else {}

    tool = TOOLS_MAP.get(name)
    return tool(context=context, **llm_args)
```

### 4. Update Imports
Update imports in `__init__.py`:
```python
# Add import for ToolContext
from lexter_copilot.agents.communication.laas_whatsapp_internal.context import ToolContext

# Remove constants from bottom of file (lines 813-815) if they exist
# Add import from schemas for memory constants if needed
from lexter_copilot.agents.communication.laas_whatsapp_internal.schemas import (
    COMPANY_INFO,
    REQUESTER_INFO,
    LIST_DOCUMENTS_ASK
)
```

### 5. Migrate Tools
For each tool:
1. Create schema class in tools.py
2. Add `args_schema` to `@tool` decorator
3. Add `context: ToolContext` parameter
4. Remove kwargs extraction
5. Update tool imports to use ToolContext from context.py

## File Structure After Refactor
```
lexter_copilot/agents/communication/laas_whatsapp_internal/
├── context.py         # ✅ ToolContext with all external service dependencies
├── schemas.py         # ✅ Tool result classes, memory constants, SubAgent, etc.
└── v1/
    ├── tools.py       # Updated tool implementations with individual tool schemas
    └── __init__.py    # Updated context injection, imports from context.py
```

## Migration Example
```python
# Before
@tool
def escalate_to_lawyer(summary: str, **kwargs) -> ToolResult:
    claim: Claim = kwargs.get("kwargs", {}).get("claim")
    # ...

# After
from lexter_copilot.agents.communication.laas_whatsapp_internal.context import ToolContext

class EscalateLawyerSchema(BaseModel):
    summary: str = Field(..., description="Explanation for escalation to lawyer")

@tool(args_schema=EscalateLawyerSchema)
def escalate_to_lawyer(summary: str, context: ToolContext) -> ToolResult:
    claim = context.claim
    # ...
```

## Benefits of This Refactor

1. **Type Safety**: Explicit schema validation for all tool parameters
2. **Centralized Context**: All shared data accessible through ToolContext
3. **Clean Separation**:
   - ToolContext in context.py with external service dependencies
   - Shared schemas in schemas.py
   - Tool-specific schemas with tools
4. **Better Documentation**: Clear parameter descriptions via Pydantic Field
5. **Consistent Pattern**: All tools follow the same context injection pattern
6. **Easier Testing**: Mock ToolContext instead of complex kwargs structure
7. **Dependency Management**: External service imports centralized in context.py
