# Task Detection - Estratégias de Implementação

## Objetivo
Implementar detecção automática de tarefas baseada em mensagens, com duas abordagens: tempo real e batch.

## Abordagens

### 1. Detecção em Tempo Real (Per-Message)

**Funcionamento:**
- Executada a cada mensagem recebida, antes dos steps do agente
- Integrada no pipeline de processamento em `base.py`
- Similar ao avaliador de qualidade de documentos existente

**Implementação:**
```python
def _handle_task_detection(self) -> None:
    """Detectar e criar tasks baseadas na última mensagem do usuário."""

    if not self._should_run_task_detection():
        return

    try:
        task_result = self.task_detector.analyze_message(
            message=self.laas_messages_mem.last_user_message,
            claim_context=self.claim_mem.claim,
            agent_context=self.current_agent.name
        )

        if task_result.should_create_tasks:
            created_tasks = []
            for task_data in task_result.tasks_data:
                created_task = self.task_creator.create_task(task_data)
                created_tasks.append(created_task)

            # Informar o agente via appended message
            self._append_tasks_notification_to_agent(created_tasks)
            self._update_task_detection_tracking(task_result.detector_version, len(created_tasks))

    except Exception as e:
        logger.error(f"Error in task detection: {e}")

def _append_tasks_notification_to_agent(self, created_tasks: List[Task]) -> None:
    """Informar o agente sobre as tasks criadas via appended message."""
    if not created_tasks:
        return

    tasks_summary = []
    for task in created_tasks:
        tasks_summary.append(f"- {task.title} (ID: {task.id})")

    notification_message = f"""
SISTEMA: As seguintes tarefas foram criadas automaticamente baseadas na conversa:
{chr(10).join(tasks_summary)}

Você pode mencionar essas tarefas ao usuário se for relevante para o contexto da conversa.
"""

    self.appended_messages.append(
        LLMMessage(role="system", content=notification_message)
    )

def _should_run_task_detection(self) -> bool:
    """Verificar se deve executar task detection em tempo real."""
    if self.current_agent.task_detection_mode != "realtime":
        return False

    return self._needs_task_detection_processing()

def _needs_task_detection_processing(self) -> bool:
    """Verificar se claim precisa de processamento de task detection."""
    last_detection = self.claim_cfg_mem.claim_config.last_task_detection

    if not last_detection:
        return True

    # Verificar se há mensagens novas desde a última detecção
    if self.laas_messages_mem.last_user_message.id != last_detection.last_message_id:
        return True

    # Verificar se a versão do detector mudou
    if self.task_detector.version != last_detection.detector_version:
        return True

    return False

def _update_task_detection_tracking(self, detector_version: str, tasks_count: int = 0) -> None:
    """Atualizar tracking da execução de task detection."""
    tracking_data = TaskDetectionTracking(
        last_run_at=datetime.now(),
        last_message_id=self.laas_messages_mem.last_user_message.id,
        detector_version=detector_version,
        agent_name=self.current_agent.name,
        tasks_created_count=tasks_count
    )

    update_claim_config_task_detection_tracking(
        table=self.table,
        partner_id=self.partner_id,
        claim_id=self.claim_id,
        tracking_data=tracking_data
    )
```

**Vantagens:**
- ✅ **Imediatismo**: Tasks criadas instantaneamente quando gatilho é identificado
- ✅ **Contexto rico**: Agente informado sobre tasks criadas via appended messages
- ✅ **Feedback proativo**: "Fique tranquilo, vamos lembrá-lo sobre sua perícia"
- ✅ **Simplicidade**: Integração não-interruptiva no fluxo existente
- ✅ **Fluxo contínuo**: Não para o processamento principal do agente

**Desvantagens:**
- ❌ **Custo por mensagem**: Processamento LLM a cada mensagem
- ❌ **Latência**: Pode aumentar tempo de resposta
- ❌ **Duplicação**: Conversas longas podem gerar tasks duplicadas
- ❌ **Overhead**: Custoso para conversas com muitas trocas

### 2. Detecção em Batch (End-of-Day)

**Funcionamento:**
- Processo assíncrono executado periodicamente (diário/horário)
- Analisa claims com mensagens recentes usando `last_user_message_id`
- Processamento em lote otimizado

**Implementação:**
```python
class BatchTaskDetector:
    def process_daily_claims(self):
        """Processar claims com mensagens do dia."""
        claims_to_process = self._get_claims_with_new_messages()

        for claim in claims_to_process:
            conversation_context = self._build_conversation_context(claim)
            task_candidates = self._analyze_conversation_for_tasks(conversation_context)

            for task_candidate in task_candidates:
                if not self._task_already_exists(task_candidate):
                    self._create_task_async(task_candidate)
```

**Vantagens:**
- ✅ **Eficiência**: Processamento otimizado em lote
- ✅ **Economia**: Menor custo total de processamento
- ✅ **Contexto completo**: Analisa conversa inteira, não apenas última mensagem
- ✅ **Deduplicação**: Melhor prevenção de tasks duplicadas
- ✅ **Escalabilidade**: Não impacta performance do chat

**Desvantagens:**
- ❌ **Latência**: Tasks criadas com delay
- ❌ **Sem feedback imediato**: Agente não pode mencionar task criada
- ❌ **Complexidade**: Requer infraestrutura de processamento batch
- ❌ **Perda de contexto**: Agente não tem acesso à task durante conversa

### 3. Quando Usar Cada Abordagem

**Tempo Real:**
- Agentes críticos: triagem, negociação
- Padrões urgentes: perícias, documentos com prazo

**Batch:**
- Conversas longas ou complexas
- Reprocessamento com novas versões
- Análise completa de contexto

## Implementação

### Fases
1. **Tempo Real**: Integrar em `base.py` para agentes críticos
2. **Batch**: Processo assíncrono independente com tracking

### Integração em Base.py
```python
def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:
    self.initialize_conversation_context(input_)

    # Task detection antes do processamento principal
    # Não interrompe o fluxo - apenas informa o agente via appended messages
    self._handle_task_detection()

    # Continuar com fluxo normal...
```

### SubAgent Schema
```python
class SubAgent(BaseModel):
    # Existing fields...

    # Task Detection Mode
    task_detection_mode: Literal["disabled", "realtime", "batch"] = "disabled"
```

### ClaimConfig Schema
```python
class TaskDetectionTracking(BaseModel_):
    last_run_at: datetime
    last_message_id: str
    detector_version: str
    agent_name: str
    tasks_created_count: int

class ClaimConfig(BaseModel_):
    # Existing fields...
    last_task_detection: Optional[TaskDetectionTracking] = None
```

### ClaimConfig CRUD
```python
def update_claim_config_task_detection_tracking(
    table, partner_id: str, claim_id: str, tracking_data: TaskDetectionTracking
) -> bool:
    """Atualizar tracking da última execução de task detection."""
    update_data = {"last_task_detection": tracking_data.model_dump()}
    return update_claim_config(table, partner_id, claim_id, update_data)

def get_claims_needing_task_detection(
    table, detector_version: str, limit: int = 100
) -> List[ClaimConfigDB]:
    """Obter claims que precisam de processamento."""
    # Filtrar claims com:
    # - Nunca processados (last_task_detection IS NULL)
    # - Mensagens novas (last_message_id diferente)
    # - Versão antiga (detector_version diferente)
    pass
```

### Batch Helper
```python
class BatchTaskDetector:
    def __init__(self, detector_version: str):
        self.detector_version = detector_version

    def process_claims(self, force_rerun: bool = False):
        """Processar claims que precisam de task detection."""
        claims = get_claims_needing_task_detection(
            table, self.detector_version, force_rerun
        )

        for claim in claims:
            self._analyze_and_create_tasks(claim)
```

### Tool para Agentes
```python
@tool
def create_tasks(tasks: List[Dict[str, Any]]) -> ToolResult:
    """Criar múltiplas tasks baseadas na conversa."""
    created_tasks = [create_task_via_api(task) for task in tasks]

    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(f"Criadas {len(created_tasks)} tarefas")
    )
```

## Métricas

- **Tempo Real**: Latência < 2s, detecção > 85%
- **Batch**: Processamento < 1h, cobertura > 95%

## Tracking Inteligente

### Critérios de Reprocessamento
Claims são reprocessados quando:
1. Nunca foram processados
2. Têm mensagens novas (`last_message_id` diferente)
3. Nova versão do detector (`detector_version` diferente)

### Exemplo de Tracking
```python
{
    "last_task_detection": {
        "last_run_at": "2025-01-15T10:30:00Z",
        "last_message_id": "msg_12345",
        "detector_version": "v1.2.0",
        "agent_name": "social_security_triage_agent",
        "tasks_created_count": 2
    }
}
```

### Configuração por Agente
```python
agents_config = {
    "social_security_triage_agent": {
        "task_detection_mode": "realtime"  # Perícias são críticas
    },
    "front_desk": {
        "task_detection_mode": "batch"    # Análise completa
    },
    "client_advocate": {
        "task_detection_mode": "disabled" # Sem task detection
    }
}
```

## Resumo

- **Duas abordagens**: Tempo real (crítico) e Batch (completo)
- **Configuração simples**: `task_detection_mode` por agente
- **Tracking inteligente**: Evita reprocessamento desnecessário
- **Implementação paralela**: Sistemas independentes
