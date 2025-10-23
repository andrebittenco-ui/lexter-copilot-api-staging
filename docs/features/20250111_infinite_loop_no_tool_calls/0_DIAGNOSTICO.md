# Diagnóstico: Loop Infinito no Sistema de Agentes LaaS WhatsApp

## Problema Identificado

O sistema está entrando em loop infinito durante o processamento de mensagens, especificamente quando o agente principal não gera tool calls e retorna uma mensagem vazia.

## Análise dos Logs

Os logs mostram um padrão repetitivo:
- `create_reliability_memory` sendo chamado repetidamente
- `create_conflict_resolution` sendo chamado repetidamente
- Seleção de knowledge blocks (`manejo_objecoes`, `superacao_objecoes`)
- Seleção de support docs (`how_to_emit_digital_work_card`)
- Múltiplas chamadas para LLM API

## Causa Raiz

### 1. Fluxo Normal Esperado
```python
# Em skill_predict()
while True:
    status, output = self._conversation_step()
    if status == ConversationStepStatus.BREAK:
        break  # Deveria sair do loop aqui
    if status == ConversationStepStatus.CONTINUE:
        continue  # Continua o loop
```

### 2. Problema na Função `should_transfer_to_new_agent`

```python
def should_transfer_to_new_agent(message: str, current_agent_name: str) -> bool:
    # ... transfer phrases ...
    return any(phrase in message.lower() for phrase in TRANSFER_PHRASES) or message == "" or current_agent_name == "CNJ Format"
                                                                              # ↑ PROBLEMA AQUI
```

**Problema**: A função retorna `True` quando `message == ""` (mensagem vazia).

### 3. Impacto no `_handle_no_tool_calls`

```python
def _handle_no_tool_calls(self, message_str: str) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
    # ... outros checks ...
    if should_transfer_to_new_agent(message_str, self.current_agent.name):
        logger.debug(f"Agent transfer detected from '{self.current_agent.name}', continuing with new agent")
        return ConversationStepStatus.CONTINUE, None  # ← CONTINUA O LOOP

    logger.debug("Processing complete, no tool calls or transfers needed")
    return ConversationStepStatus.BREAK, None  # ← NUNCA ALCANÇA AQUI
```

## Fluxo do Bug

1. **Conversation Step**: `_conversation_step()` é chamado
2. **Extra Memory**: `_generate_extra_message()` chama LLMs para criar memória
3. **Knowledge Blocks**: `_select_knowledge_blocks()` chama LLM para seleção
4. **Support Docs**: `select_relevant_support_docs()` chama LLM para seleção
5. **Main Agent Call**: Agente principal é chamado, mas não retorna tool calls
6. **Empty Message**: Resposta do LLM pode ser vazia ou conter apenas texto
7. **Wrong Transfer Logic**: `should_transfer_to_new_agent("")` retorna `True`
8. **Continue Loop**: `_handle_no_tool_calls()` retorna `CONTINUE` em vez de `BREAK`
9. **Infinite Loop**: Volta ao passo 1 e repete indefinidamente

## Falhas nos Mecanismos de Proteção

### 1. Proteção Existente (Não Efetiva)

```python
def _handle_repeated_message(self):
    """Handle repeated messages and return True if failure threshold is reached."""
    self.repeated_message_counter += 1
    if self.repeated_message_counter > 3:
        return True
    return False
```

**Por que não funciona**: Só se aplica a tool results, não a conversation steps sem progresso.

### 2. Proteção Existente (Não Efetiva)

```python
def _handle_repeated_tool_audit(self):
    """Handle repeated tool audit and return True if failure threshold is reached."""
    self.repeated_tool_audit_counter += 1
    if self.repeated_tool_audit_counter > 5:
        return True
    return False
```

**Por que não funciona**: Só se aplica a auditorias de tools, não a conversation steps repetitivos.

## Evidências no Log

- **11:30:43** - Início do loop
- **11:32:12** - Ainda rodando após ~90 segundos
- **Padrão Repetitivo**: Mesmas operações executadas dezenas de vezes
- **Agent**: "Ask Docs to Client" (confirmado nos logs)
- **Sem Tool Calls**: Não há evidência de tool calls sendo executados

## Impacto

- **Performance**: Uso excessivo de recursos e tokens LLM
- **Timeout**: Eventualmente causará timeout da função Lambda
- **Custo**: Dezenas de chamadas desnecessárias para LLMs
- **User Experience**: Cliente não recebe resposta

## Código Específico do Problema

### Localização do Bug
```python
# base.py:1493
def should_transfer_to_new_agent(message: str, current_agent_name: str) -> bool:
    # ...
    return any(phrase in message.lower() for phrase in TRANSFER_PHRASES) or message == "" or current_agent_name == "CNJ Format"
```

### Onde é Chamado
```python
# base.py:420
def _handle_no_tool_calls(self, message_str: str) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
    if should_transfer_to_new_agent(message_str, self.current_agent.name):
        return ConversationStepStatus.CONTINUE, None  # ← PROBLEMA
```

### Loop Principal
```python
# base.py:344
def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:
    # ...
    while True:
        status, output = self._conversation_step()
        if status == ConversationStepStatus.CONTINUE:
            continue  # ← LOOP INFINITO
        if status == ConversationStepStatus.BREAK:
            break  # ← NUNCA ALCANÇA
```
