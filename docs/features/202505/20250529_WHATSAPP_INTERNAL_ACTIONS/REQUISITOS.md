# Arquitetura de Actions do WhatsApp Internal

## Objetivo
Definir a arquitetura de execução de ações pelo `Agent` durante o fluxo de conversação com controle granular e suporte a múltiplas ações por tool execution.

## Contexto Atual

### Comportamento Implementado
1. **Execução**: Tools retornam lista de ações que são executadas via LaaS Core API
2. **Tipos Suportados**:
   - `InvokeLawyerAction` - Escalação (composta)
   - `SendWhatsAppMessageAction` - Mensagem ao cliente (atômica)
   - `CaseSummaryAction` - Resumo de caso
   - `TicketSummaryAction` - Resumo de ticket
3. **Modelo**: `partner_id`/`claim_id` para identificação, integração via `laas_client`

## Definições

### Action
Operação concreta executada diretamente via LaaS Core API. Pode ser:
- **Atômica**: Operação única (ex: enviar mensagem)
- **Composta**: Múltiplas operações relacionadas (ex: escalação completa)

### Fluxo de Execução
```
Tool → List[Action] → Direct Execution (LaaS Core API)
```

## Tipos de Actions

| Action | Tipo | Execução | Componentes |
|--------|------|----------|-------------|
| `SendWhatsAppMessageAction` | Atômica | Direta | Mensagem WhatsApp |
| `InvokeLawyerAction` | Composta | Direta | Escalação + Mensagem + Notificação |
| `CaseSummaryAction` | Composta | Direta | Resumo estruturado de caso |
| `TicketSummaryAction` | Composta | Direta | Resumo de ticket com informações do requerente |

## Controle de Execução

### Retorno de Actions
```python
# Tools retornam lista de Actions diretamente
def some_tool() -> List[Action]:
    return [
        SendWhatsAppMessageAction(message="Primeira mensagem"),
        InvokeLawyerAction(reason="ESCALACAO", message="Segunda mensagem")
    ]
```

### Execução Direta
- **Todas** as ações executadas imediatamente via LaaS Core API
- Tools podem retornar múltiplas ações em uma única execução
- Cada ação é processada sequencialmente

## Fluxo Principal

```python
# Loop de conversação
while True:
    response = invoke_llm()

    if tool_calls:
        actions = execute_tool_call()

        # Processar cada ação retornada
        for action in actions:
            if isinstance(action, InvokeLawyerAction):
                return prepare_success_output(action=action)
            elif isinstance(action, SendWhatsAppMessageAction):
                # Processar mensagem para cliente
                process_whatsapp_action(action)
            # Continue para outros tipos de ação

        # Verificar se há ações que terminam o fluxo
        if should_terminate_flow(actions):
            return prepare_success_output(actions=actions)
    else:
        break

# Ações finais processadas via LaaS Core
return prepare_final_output(messages)
```

## Perguntas Técnicas

**❓ O que define uma Action?**
Operação executada diretamente no contexto do agente via LaaS Core API.

**❓ Action pode executar outras Actions?**
SIM. Actions compostas contêm múltiplas operações atômicas.

**❓ Como Tools geram Actions?**
```python
def tool() -> List[Action]:
    return [
        InvokeLawyerAction(reason="ESCALACAO", message="Escalando para advogado"),
        SendWhatsAppMessageAction(message="Mensagem adicional para cliente")
    ]
```

**❓ Loop pode chamar múltiplas Tools?**
NÃO. Cada loop executa exatamente uma tool.

**❓ Tool pode gerar múltiplas Actions?**
SIM. Cada tool pode retornar uma lista com múltiplas ações que são processadas sequencialmente.

## Implementação

### Arquivos Principais
- `v1/__init__.py` - Agent principal, `skill_predict()`, `prepare_*_output()`, processamento de lista de actions
- `v1/tools.py` - Tools que retornam `List[Action]` em vez de `ToolResult`
- `schemas.py` - Definições de Action (Union de todos os tipos de ação)
- `v1/memory/` - Sistema de memória para agentes (Step Operations substitui execution history)
- `external_services/laas_core/api_client.py` - Cliente LaaS Core

### Execução de Actions
```python
# Processamento de múltiplas actions
actions = execute_tool_call()
for action in actions:
    if isinstance(action, SendWhatsAppMessageAction):
        laas_client.send_message(
            claim_id=self.claim_id,
            type=MessageType.TEXT,
            body=action.message,
            agent_name=self.current_agent.name,
        )
    elif isinstance(action, InvokeLawyerAction):
        # Processar escalação para advogado
        handle_lawyer_action(action)
```

### Casos Especiais
- **Case Summary**: Pode retornar `InvokeLawyerAction` ou `SendWhatsAppMessageAction`
- **Agentes Padrão**: Geram `SendWhatsAppMessageAction` com áudio opcional

## Fluxo de Dados
```
Input → Agent → Tool → List[Action] → LaaS Core → Output
         ↑                                     ↓
         └─────────── Loop (se necessário) ────┘
```

## Alterações Necessárias

### 1. `v1/tools.py`
- **Mudança**: Alterar retorno de `ToolResult` para `List[Action]`
- **Impacto**: Todas as tools precisam ser refatoradas
- **Exemplo**:
```python
# Antes
def escalate_to_lawyer() -> ToolResult:
    return ToolResult(
        type=ToolResultType.LAWYER_ACTION,
        content=InvokeLawyerAction(...)
    )

# Depois
def escalate_to_lawyer() -> List[Action]:
    return [InvokeLawyerAction(...)]
```

### 2. `v1/__init__.py`
- **Mudança**: Atualizar `execute_tool_call()` e processamento de resultados
- **Impacto**: Loop principal precisa processar lista de actions
- **Exemplo**:
```python
# Antes
tool_result = self.execute_tool_call(tool_calls)
if tool_result.type == ToolResultType.LAWYER_ACTION:
    return prepare_success_output(action=tool_result.content)

# Depois
actions = self.execute_tool_call(tool_calls)
for action in actions:
    if isinstance(action, InvokeLawyerAction):
        return prepare_success_output(action=action)
```

### 3. `schemas.py`
- **Mudança**: Importar `Action` Union type em `tools.py`
- **Impacto**: Garantir que todos os tipos de Action estejam disponíveis
- **Exemplo**:
```python
# Em tools.py
from lexter_copilot.agents.communication.laas_whatsapp_internal.schemas import Action
```

### 4. `v1/memory/` - Sistema de Memória
- **Mudança**: Renomear de "tool execution" para "action execution"
- **Impacto**: Rastrear execuções de actions em vez de tools
- **Alterações**:
  - `ToolExecutionEvent` → `ActionExecutionEvent`
  - `add_tool_execution()` → `add_action_execution()`
  - Campos para rastrear tipo de action e resultado

### 5. Benefícios da Nova Arquitetura
- **Flexibilidade**: Tools podem retornar múltiplas ações
- **Simplicidade**: Elimina camada intermediária `ToolResult`
- **Extensibilidade**: Fácil adição de novos tipos de Action
- **Rastreabilidade**: Melhor histórico de execução de actions
