# Step Operation - Rastreamento de Execução do Assistente

## Escopo
- Rastreia todas as operações individuais durante a execução de uma mensagem do assistente
- Permite auditoria detalhada de chamadas LLM e execuções de tools
- Integração com Langfuse para observabilidade das operações de LLM
- Suporte a execuções aninhadas de tools que podem gerar múltiplas operações

## Estratégia de IDs
- Todos os IDs das entidades utilizam UUIDs padrão
- `message_id` referencia a mensagem pai do sistema de assistente
- `step_operation_id` identifica unicamente cada operação individual

## Esquema

| Entidade | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| StepOperation | "MESSAGE#{message_id}" | "STEP_OPERATION#{step_operation_id}" | "STEP_OPERATION" | "#{timestamp}" |

## Entidades

### StepOperationBase
Registro base para uma operação individual na execução:
- `step_operation_id`: Identificador único da operação (UUID)
- `message_id`: ID da mensagem pai que gerou esta operação (UUID)
- `current_agent_name`: Nome do agente executando a operação
- `timestamp`: Momento da execução da operação
- `type`: Tipo da operação (enum: "llm" ou "tool")

### LLMStepOperation
Operação específica para chamadas de LLM:
- Herda de `StepOperationBase` com `type: "llm"`
- `langfuse_url`: URL para rastreamento no Langfuse

### ToolStepOperation
Operação específica para execução de tools:
- Herda de `StepOperationBase` com `type: "tool"`
- `tool_name`: Nome da tool executada
- `tool_args`: Argumentos passados para a tool
- `tool_response`: Resposta retornada pela tool

## Padrões de Acesso Otimizados

1. **Buscar todas as operações de uma mensagem:**
   ```
   PK="MESSAGE#{message_id}"
   ```

2. **Buscar operação específica:**
   ```
   PK="MESSAGE#{message_id}" AND SK="STEP_OPERATION#{step_operation_id}"
   ```

3. **Buscar operações cronologicamente:**
   ```
   GSI1_PK="STEP_OPERATION" ORDER BY GSI1_SK
   ```

## Fluxo de Execução

### Caso Típico: Execução com Tool Call
```
Usuário: "Quero assinar contrato"

┌─ 1º LLM ─────────────────────────────┐
│ Agente de negociação - Memória       │ → StepOperation A
└──────────────────────────────────────┘

┌─ 2º LLM ─────────────────────────────┐
│ Agente de negociação - Main call     │ → StepOperation B
│ Resultado: tool call "gerar_contrato"│
└──────────────────────────────────────┘

┌─ Tool: gerar_contrato ───────────────┐
│ ┌─ 3º LLM ─────────────────────────┐ │
│ │ Planejar como gerar              │ │ metadata: step_operation_id = C
│ └──────────────────────────────────┘ │
│ ┌─ 4º LLM ─────────────────────────┐ │
│ │ Gerou string do contrato         │ │ metadata: step_operation_id = C
│ └──────────────────────────────────┘ │
│ Gera DOCX, faz upload, etc...        │
└───────────────────────────────────────┘ → StepOperation C
```

**Resultado:**
- 3 StepOperations (A, B, C)
- 4 registros no Langfuse com `metadata.step_operation_id` (A, B, C, C)

## Integração com Sistema Atual

### ThreadMessage Enhancement
- Campo `step_operations`: Lista de StepOperations executadas
- Mantém compatibilidade com estrutura atual
- Permite auditoria detalhada da execução

### Rastreamento Langfuse
- Todas as chamadas LLM incluem `step_operation_id` nos metadados
- Permite correlação entre logs de execução e observabilidade
- Facilita debugging de execuções complexas

## Regras de Negócio
- Toda operação LLM DEVE ter um StepOperation correspondente
- StepOperations de tools PODEM conter sub-operações LLM
- O `timestamp` determina a ordem de execução das operações
- Operações são sempre associadas a uma mensagem do assistente

## Estratégia de Paginação
- Operações por mensagem: máximo de 100 por página
- Ordem padrão: cronológica (primeira a última)
- Suporte para cursor-based pagination via timestamp

## Benefícios
- **Observabilidade**: Visão completa do processo de execução
- **Debugging**: Identificação precisa de falhas em operações específicas
- **Auditoria**: Rastreamento completo de todas as operações realizadas
- **Performance**: Análise de tempo de execução por operação
- **Compliance**: Registro detalhado para conformidade e auditoria

## Schemas Python

```python
from datetime import datetime
from typing import Dict, List, Literal, Union
from uuid import UUID
from pydantic import BaseModel

class ToolResponse(BaseModel):
    """Resposta de uma tool executada"""
    success: bool
    data: Dict
    error: Optional[str] = None

class StepOperationBase(BaseModel):
    """Classe base para todas as operações de step"""
    step_operation_id: UUID
    message_id: UUID
    current_agent_name: str
    timestamp: datetime
    type: str

class LLMStepOperation(StepOperationBase):
    """Operação para chamadas de LLM"""
    type: Literal["llm"] = "llm"
    langfuse_url: str

class ToolStepOperation(StepOperationBase):
    """Operação para execução de tools"""
    type: Literal["tool"] = "tool"
    tool_name: str
    tool_args: Dict
    tool_response: ToolResponse

# Union type para todas as operações
StepOperation = Union[LLMStepOperation, ToolStepOperation]

class ThreadMessageEnhanced(BaseModel):
    """ThreadMessage com suporte a StepOperations"""
    # ... campos existentes do ThreadMessage ...
    step_operations: List[StepOperation] = []
```

## Relacionamento com Entidades Existentes

### Estrutura no DynamoDB
```
assistant_table:
├── Thread
├── ThreadMessage
└── StepOperation (nova entidade)
```

### Integração com ThreadMessage
- ThreadMessage mantém lista de `step_operations` para compatibilidade
- StepOperations são armazenadas separadamente para otimização
- Relacionamento 1:N entre ThreadMessage e StepOperation

## Exemplo de Uso

```python
# Criação de StepOperations durante execução
async def process_message_with_step_tracking(message: ThreadMessage):
    step_operations = []

    # 1. LLM Step Operation
    llm_step = LLMStepOperation(
        step_operation_id=uuid4(),
        message_id=message.message_id,
        current_agent_name="negotiation_agent",
        timestamp=datetime.now(),
        langfuse_url="https://langfuse.com/trace/abc123"
    )
    step_operations.append(llm_step)

    # 2. Tool Step Operation
    tool_step = ToolStepOperation(
        step_operation_id=uuid4(),
        message_id=message.message_id,
        current_agent_name="contract_generator",
        timestamp=datetime.now(),
        tool_name="generate_contract",
        tool_args={"contract_type": "service", "parties": ["ClientA", "CompanyB"]},
        tool_response=ToolResponse(success=True, data={"contract_id": "CTR-001"})
    )
    step_operations.append(tool_step)

    # Armazenar step operations
    await store_step_operations(step_operations)
```

## Próximos Passos de Implementação

1. **Schemas**: Implementar schemas no módulo `laas_assistant`
2. **CRUD Operations**: Adicionar operações CRUD para StepOperation
3. **API Endpoints**: Criar endpoints para consulta de operações
4. **Integração Langfuse**: Modificar chamadas LLM para incluir metadados
5. **Migration**: Adicionar campo `step_operations` no ThreadMessage existente
