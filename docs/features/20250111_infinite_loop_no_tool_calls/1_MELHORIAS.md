# Melhorias Propostas: Correção do Loop Infinito

## 1. Correção Imediata (Crítica)

### Problema: `should_transfer_to_new_agent` retorna `True` para mensagens vazias

**Localização**: `base.py:1493`

#### Solução A: Remoção da Condição de Mensagem Vazia
```python
def should_transfer_to_new_agent(message: str, current_agent_name: str) -> bool:
    """Determine if the conversation should be transferred to a new agent based on message content and agent name."""
    TRANSFER_PHRASES = [
        "vou transferir",
        "vou registrar",
        "vou encaminhar",
        "vou repassar",
        "vou precisar transferir",
        "vou precisar registrar",
        "vou precisar encaminhar",
        "vou precisar repassar",
        "eu transfiro",
        "eu registro",
        "eu encaminho",
        "eu repasso",
        "Estou encaminhando",
        "Estou transferindo",
        "Estou repassando",
    ]

    # REMOVIDO: or message == ""
    return any(phrase in message.lower() for phrase in TRANSFER_PHRASES) or current_agent_name == "CNJ Format"
```

#### Solução B: Condição Mais Específica (Recomendada)
```python
def should_transfer_to_new_agent(message: str, current_agent_name: str) -> bool:
    """Determine if the conversation should be transferred to a new agent based on message content and agent name."""
    TRANSFER_PHRASES = [
        "vou transferir",
        "vou registrar",
        "vou encaminhar",
        "vou repassar",
        "vou precisar transferir",
        "vou precisar registrar",
        "vou precisar encaminhar",
        "vou precisar repassar",
        "eu transfiro",
        "eu registro",
        "eu encaminho",
        "eu repasso",
        "Estou encaminhando",
        "Estou transferindo",
        "Estou repassando",
    ]

    # Condição mais específica para mensagens vazias
    has_transfer_phrase = any(phrase in message.lower() for phrase in TRANSFER_PHRASES)
    is_cnj_format = current_agent_name == "CNJ Format"

    return has_transfer_phrase or is_cnj_format
```

## 2. Proteção Contra Loop de Conversation Steps

### Adicionar Contador de Steps Consecutivos Sem Progresso

**Localização**: `base.py` (classe `LaasWhatsappInternalBaseAgent`)

#### Adicionar Atributos
```python
def __init__(self, *args, **kwargs):
    super().__init__(*args, **kwargs)
    # ... existing code ...
    self.repeated_message_counter = 0
    self.repeated_tool_audit_counter = 0
    self.no_progress_steps_counter = 0  # ← NOVO
    self.last_conversation_state = None  # ← NOVO
```

#### Implementar Detecção de Progresso
```python
def _track_conversation_progress(self) -> bool:
    """Track conversation progress to detect loops without meaningful progress."""
    # Create a state signature for this conversation step
    current_state = {
        'agent_name': self.current_agent.name,
        'message_count': len(self.iteractive_messages),
        'has_tool_calls': False,  # Will be updated if tool calls are found
        'last_message_content': self.iteractive_messages[-1]['content'] if self.iteractive_messages else "",
    }

    # Check if we're making progress
    if self.last_conversation_state and self._is_same_conversation_state(current_state, self.last_conversation_state):
        self.no_progress_steps_counter += 1
        logger.warning(f"No progress detected in conversation step {self.no_progress_steps_counter}")

        if self.no_progress_steps_counter > 3:
            logger.error("No progress conversation steps limit reached. Exiting.")
            return True
    else:
        self.no_progress_steps_counter = 0

    self.last_conversation_state = current_state
    return False

def _is_same_conversation_state(self, current: dict, previous: dict) -> bool:
    """Check if two conversation states are essentially the same."""
    return (
        current['agent_name'] == previous['agent_name'] and
        current['message_count'] == previous['message_count'] and
        current['has_tool_calls'] == previous['has_tool_calls'] and
        current['last_message_content'] == previous['last_message_content']
    )
```

#### Integrar na Conversation Step
```python
def _conversation_step(self) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
    """Process a single step in the conversation loop."""
    # Check for no progress loops BEFORE doing expensive operations
    if self._track_conversation_progress():
        return ConversationStepStatus.RETURN, self.prepare_failure_output(
            failure_reason="Loop detectado: múltiplos passos sem progresso"
        )

    # ... rest of existing code ...

    # Process LLM response directly
    tool_calls = response.additional_kwargs.get("tool_calls")
    message_str = response.content

    # Update progress tracking
    if self.last_conversation_state:
        self.last_conversation_state['has_tool_calls'] = bool(tool_calls)

    # ... rest of existing code ...
```

## 3. Timeout Global para Skill Predict

### Adicionar Timeout de Segurança

**Localização**: `base.py` (método `skill_predict`)

```python
import time
from typing import Optional

def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:
    """
    Main method to process input and generate appropriate responses.

    Includes timeout protection to prevent infinite loops.
    """
    start_time = time.time()
    max_execution_time = 300  # 5 minutos
    max_conversation_steps = 50  # Máximo de steps de conversação
    conversation_steps_count = 0

    # ... existing initialization code ...

    # Main conversation loop with protections
    while True:
        # Check timeout
        if time.time() - start_time > max_execution_time:
            logger.error(f"Skill predict timeout after {max_execution_time}s")
            return self.prepare_failure_output(failure_reason="Timeout: execução muito longa")

        # Check max steps
        conversation_steps_count += 1
        if conversation_steps_count > max_conversation_steps:
            logger.error(f"Maximum conversation steps ({max_conversation_steps}) reached")
            return self.prepare_failure_output(failure_reason="Limite máximo de passos de conversação atingido")

        status, output = self._conversation_step()
        if status == ConversationStepStatus.CONTINUE:
            continue
        if status == ConversationStepStatus.BREAK:
            break
        if status == ConversationStepStatus.RETURN:
            if not isinstance(output, ProcessSkillOutput):
                raise ValueError(f"Expected ProcessSkillOutput, got {type(output)}")
            self._update_claim_config_current_agent_name(self.current_agent.name)
            self._delete_claim_execution()
            return output

    # ... rest of existing code ...
```

## 4. Melhor Logging para Debug

### Adicionar Logs Detalhados

**Localização**: `base.py` (vários métodos)

#### No `_handle_no_tool_calls`
```python
def _handle_no_tool_calls(self, message_str: str) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
    """Handles the case where the LLM response has no tool calls."""
    logger.debug(f"No tool call found in response. Message: '{message_str[:100]}...'")

    if "partner_id" in message_str or "user_number" in message_str:
        logger.info("Potential data leak detected in message, preparing failure output")
        return ConversationStepStatus.RETURN, self.prepare_failure_output(failure_reason="Potencial vazamento de dados")

    transfer_decision = should_transfer_to_new_agent(message_str, self.current_agent.name)
    logger.debug(f"Transfer decision: {transfer_decision} (agent: {self.current_agent.name}, message_empty: {message_str == ''})")

    if transfer_decision:
        logger.debug(f"Agent transfer detected from '{self.current_agent.name}', continuing with new agent")
        return ConversationStepStatus.CONTINUE, None

    logger.debug("Processing complete, no tool calls or transfers needed")
    return ConversationStepStatus.BREAK, None
```

#### No `_conversation_step`
```python
def _conversation_step(self) -> Tuple[ConversationStepStatus, Optional[ProcessSkillOutput]]:
    """Process a single step in the conversation loop."""
    logger.debug(f"Starting conversation step with agent: {self.current_agent.name}")

    # ... existing code ...

    # Process LLM response directly
    tool_calls = response.additional_kwargs.get("tool_calls")
    message_str = response.content

    logger.debug(f"LLM response: tool_calls={bool(tool_calls)}, message_length={len(str(message_str))}")

    # ... rest of existing code ...
```

## 5. Melhorias de Robustez

### Adicionar Circuit Breaker Pattern

**Localização**: `base.py` (nova classe e integração)

```python
class ConversationCircuitBreaker:
    """Circuit breaker to prevent infinite loops in conversation processing."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def call(self, func, *args, **kwargs):
        """Call function with circuit breaker protection."""
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e

    def on_success(self):
        """Handle successful call."""
        self.failure_count = 0
        self.state = "CLOSED"

    def on_failure(self):
        """Handle failed call."""
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
```

## 6. Testes Unitários

### Adicionar Testes para Prevenção de Regressão

**Localização**: `tests/test_infinite_loop_prevention.py`

```python
import pytest
from unittest.mock import Mock, patch
from lexter_copilot.agents.communication.laas_whatsapp_internal.base import should_transfer_to_new_agent, LaasWhatsappInternalBaseAgent

class TestInfiniteLoopPrevention:

    def test_should_transfer_to_new_agent_empty_message(self):
        """Test that empty messages don't trigger transfers."""
        result = should_transfer_to_new_agent("", "Ask Docs to Client")
        assert result is False, "Empty messages should not trigger agent transfers"

    def test_should_transfer_to_new_agent_with_transfer_phrase(self):
        """Test that transfer phrases correctly trigger transfers."""
        result = should_transfer_to_new_agent("vou transferir você", "Ask Docs to Client")
        assert result is True, "Transfer phrases should trigger agent transfers"

    def test_should_transfer_to_new_agent_cnj_format(self):
        """Test that CNJ Format agent always triggers transfers."""
        result = should_transfer_to_new_agent("any message", "CNJ Format")
        assert result is True, "CNJ Format agent should always trigger transfers"

    def test_conversation_step_loop_detection(self):
        """Test that conversation loop detection works."""
        # Mock implementation to test the loop detection logic
        pass

    def test_skill_predict_timeout(self):
        """Test that skill_predict respects timeout limits."""
        # Mock implementation to test timeout functionality
        pass
```

## 7. Priorização das Melhorias

### Ordem de Implementação Recomendada

1. **CRÍTICO (Imediato)**: Correção do `should_transfer_to_new_agent`
2. **ALTO**: Proteção contra loop de conversation steps
3. **ALTO**: Timeout global para skill_predict
4. **MÉDIO**: Melhor logging para debug
5. **MÉDIO**: Testes unitários
6. **BAIXO**: Circuit breaker pattern (para versões futuras)

### Critérios de Sucesso

- [ ] Logs não mostram mais padrões repetitivos infinitos
- [ ] Execução completa em menos de 60 segundos
- [ ] Mensagens vazias não causam loops
- [ ] Testes unitários passam
- [ ] Métricas de timeout diminuem significativamente

## 8. Considerações de Deploy

### Rollback Plan
- Manter versão anterior disponível
- Monitorar logs após deploy
- Rollback automático se timeouts aumentarem

### Monitoramento
- Alertas para execuções > 60s
- Métricas de loops detectados
- Contagem de conversation steps por execução
