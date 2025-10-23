# Sistema de Gestão Automática de Tarefas Integrado

## Objetivo
Implementar um sistema integrado de gestão de tarefas que opera em tempo real durante o processamento de mensagens. O sistema deve verificar, criar, atualizar e finalizar tarefas automaticamente antes da geração de cada resposta, utilizando o serviço de detecção de tarefas (`task_detection`) como base e integrando-se perfeitamente ao fluxo existente dos agentes WhatsApp.

## Contexto
Com o serviço de `task_detection` já implementado, precisamos de uma integração que:
1. **Execute em tempo real**: Processe tarefas a cada mensagem recebida, garantindo atualizações imediatas
2. **Integre ao fluxo atual**: Funcione como parte natural do `skill_predict` sem impactar performance
3. **Otimize inteligentemente**: Use estratégias por stage para evitar processamento desnecessário
4. **Influencie respostas**: Permita que tarefas ativas influenciem a geração de respostas do agente
5. **Gerencie ciclo completo**: Crie, atualize status, finalize e delete tarefas automaticamente
6. **Adicione comportamentos**: Injete "tarefas de comportamento" baseadas em triggers específicos

## Esquema/Estrutura

### 1. Fluxo Integrado de Execução
```mermaid
graph TD
    A[Nova Mensagem Recebida] --> B[skill_predict Iniciado]
    B --> C[🔄 Task Management Integration]
    C --> D[Aplicar Estratégia por Stage]
    D --> E{Deve Processar Tarefas?}
    E -->|Sim| F[Task Detection & Management]
    E -->|Não| G[Pular para Geração de Resposta]
    F --> H[Verificar Tarefas Existentes]
    H --> I[Criar/Atualizar/Finalizar Tarefas]
    I --> J[Selecionar Knowledge Blocks Relevantes]
    J --> K[Adicionar Tarefas de Comportamento]
    K --> L[Preparar Contexto com Tarefas]
    L --> G[Geração de Resposta pelo Agente]
    G --> M[Enviar Resposta]
    M --> N[Finalizar Execução]

    style C fill:#e1f5fe
    style F fill:#f3e5f5
    style L fill:#fff3e0
```

### 2. Estrutura de Estado de Processamento (DynamoDB)
```json
{
  "Table": "task-management-state",
  "Schema": {
    "claim_id": "string (PK)",
    "claim_stage": "string",
    "last_task_check_at": "datetime",
    "last_message_id": "string",
    "last_message_timestamp": "datetime",
    "processing_strategy": "CONSERVATIVE | MODERATE | AGGRESSIVE",
    "eligibility_score": "number",
    "tasks_created_count": "number",
    "tasks_updated_count": "number",
    "tasks_completed_count": "number",
    "skip_reason": "string",
    "behavior_tasks_active": "Array<string>",
    "last_behavior_trigger": "datetime",
    "processing_interval_hours": "number",
    "last_error": "string",
    "created_at": "datetime",
    "updated_at": "datetime"
  }
}
```

### 3. Tarefas de Comportamento (Behavior Tasks)
```json
{
  "BehaviorTaskConfig": {
    "trigger_type": "INTERVAL_MESSAGES | TIME_BASED | STATUS_CHANGE",
    "conditions": {
      "min_agent_messages": "number",
      "min_interval_hours": "number",
      "required_stage": "ClaimStage",
      "trigger_keywords": "Array<string>",
      "task_status_changes": "Array<string>"
    },
    "behavior": {
      "instructions": "string",
      "priority": "HIGH | MEDIUM | LOW",
      "duration_hours": "number",
      "knowledge_blocks_codes": "Array<string>",
      "support_docs_codes": "Array<string>"
    }
  }
}
```

#### Exemplos de Tarefas de Comportamento:
```yaml
# Lembrete de follow-up após perícia
pericia_followup:
  trigger_type: STATUS_CHANGE
  conditions:
    task_status_changes: ["PERICIA_AGENDADA_COMPLETED"]
  behavior:
    instructions: "Verificar com o cliente como foi a perícia e próximos passos"
    priority: HIGH
    duration_hours: 48
    knowledge_blocks_codes: ["pos_pericia_followup"]

# Checagem de documentos pendentes
docs_reminder:
  trigger_type: TIME_BASED
  conditions:
    min_interval_hours: 72
    required_stage: "DOCUMENTOS_PENDENTES"
  behavior:
    instructions: "Lembrar cliente sobre documentos pendentes amigavelmente"
    priority: MEDIUM
    duration_hours: 24
    support_docs_codes: ["document_checklist"]

# Acompanhamento de processos longos
processo_update:
  trigger_type: INTERVAL_MESSAGES
  conditions:
    min_agent_messages: 5
    min_interval_hours: 168  # 1 semana
  behavior:
    instructions: "Dar update proativo sobre andamento do processo"
    priority: LOW
    duration_hours: 12
    knowledge_blocks_codes: ["status_update_templates"]
```
```

### 3. Estratégias de Processamento por Stage

#### 3.1 Estratégia Conservadora (Claims Iniciais)
```json
{
  "strategy": "CONSERVATIVE",
  "applicable_stages": ["INICIAL", "CONTRATO_ASSINADO", "DOCUMENTOS_ENVIADOS"],
  "criteria": {
    "min_interval_hours": 48,
    "min_messages_threshold": 3,
    "message_keywords_required": ["perícia", "agendamento", "documento", "prazo"],
    "exclude_automated_messages": true,
    "priority_message_types": ["CLIENT_MESSAGE", "PARTNER_UPDATE"]
  },
  "rationale": "Claims iniciais precisam de estabilização antes de processamento automático"
}
```

#### 3.2 Estratégia Moderada (Claims em Andamento)
```json
{
  "strategy": "MODERATE",
  "applicable_stages": ["EM_ANDAMENTO", "AGUARDANDO_PERICIA", "DOCUMENTOS_PENDENTES"],
  "criteria": {
    "min_interval_hours": 24,
    "min_messages_threshold": 2,
    "message_keywords_optional": ["atualização", "status", "acompanhamento"],
    "include_system_messages": true,
    "priority_message_types": ["ALL"]
  },
  "rationale": "Claims ativos podem ser processados com mais frequência"
}
```

#### 3.3 Estratégia Agressiva (Claims Críticos)
```json
{
  "strategy": "AGGRESSIVE",
  "applicable_stages": ["PRAZO_CRITICO", "RECURSOS", "FINALIZACAO", "PAGAMENTO"],
  "criteria": {
    "min_interval_hours": 6,
    "min_messages_threshold": 1,
    "process_all_messages": true,
    "real_time_processing": true,
    "priority_message_types": ["ALL"],
    "escalation_alerts": true
  },
  "rationale": "Claims críticos requerem monitoramento contínuo"
}
```

### 4. Critérios de Elegibilidade Inteligentes

#### 4.1 Score de Elegibilidade
```python
def calculate_eligibility_score(claim: Claim) -> float:
    """Calcula score de 0-100 para determinar prioridade de processamento"""

    score = 0.0

    # Fator 1: Urgência por stage (0-40 pontos)
    stage_urgency = {
        "PRAZO_CRITICO": 40,
        "RECURSOS": 35,
        "FINALIZACAO": 30,
        "AGUARDANDO_PERICIA": 25,
        "EM_ANDAMENTO": 20,
        "DOCUMENTOS_PENDENTES": 15,
        "INICIAL": 10
    }
    score += stage_urgency.get(claim.stage, 0)

    # Fator 2: Tempo desde última atualização (0-20 pontos)
    hours_since_update = (now() - claim.last_message_at).total_hours
    if hours_since_update > 48: score += 20
    elif hours_since_update > 24: score += 15
    elif hours_since_update > 12: score += 10
    elif hours_since_update > 6: score += 5

    # Fator 3: Qualidade das mensagens (0-20 pontos)
    if has_high_priority_keywords(claim.recent_messages): score += 20
    elif has_medium_priority_keywords(claim.recent_messages): score += 10

    # Fator 4: Histórico de tasks criadas (0-10 pontos)
    if claim.successful_task_creation_rate > 0.8: score += 10
    elif claim.successful_task_creation_rate > 0.5: score += 5

    # Fator 5: Parceiro/Cliente premium (0-10 pontos)
    if claim.partner.is_premium: score += 10
    elif claim.partner.is_standard: score += 5

    return min(score, 100.0)
```

### 5. Estrutura de Relatório
```json
{
  "report_id": "string",
  "date": "YYYY-MM-DD",
  "execution_summary": {
    "total_claims_processed": "number",
    "total_tasks_created": "number",
    "success_rate": "percentage",
    "execution_time_seconds": "number"
  },
  "claims_summary": [
    {
      "claim_id": "string",
      "partner_name": "string",
      "tasks_created": "number",
      "task_types": ["PERICIA_AGENDADA", "DOCUMENTO_PENDENTE"],
      "processing_status": "SUCCESS | FAILED",
      "error_message": "string"
    }
  ],
  "task_types_breakdown": {
    "PERICIA_AGENDADA": "number",
    "DOCUMENTO_PENDENTE": "number",
    "RETORNO_CLIENTE": "number",
    "AGENDAMENTO_CONSULTA": "number",
    "PRAZO_RECURSO": "number",
    "ACOMPANHAMENTO_PROCESSO": "number"
  }
}
```

## Requisitos Funcionais

### 1. Integração em Tempo Real
1. **Execução Pré-Loop**: Executar antes do loop principal do `skill_predict`
2. **Performance Otimizada**: Não impactar significativamente o tempo de resposta (< 200ms)
3. **Fallback Gracioso**: Continuar funcionamento normal mesmo com falhas na gestão de tarefas
4. **Controle de Feature Flag**: Ativar/desativar sistema independentemente

### 2. Gestão Inteligente de Tarefas
1. **Verificação de Elegibilidade**: Determinar se deve processar tarefas baseado em:
   - Estratégia específica do stage do claim
   - Tempo desde último processamento (6h-48h)
   - Score de mudanças significativas nas mensagens
   - Estado atual das tarefas do claim
2. **Ciclo Completo de Gestão**:
   - **Criar**: Novas tarefas baseadas em detecção automática
   - **Atualizar**: Status de tarefas existentes (progresso, conclusão)
   - **Finalizar**: Tarefas completadas ou expiradas
   - **Deletar**: Tarefas obsoletas ou inválidas
3. **Integração com Task Detection**: Usar `task_detection` para análise de contexto

### 3. Tarefas de Comportamento
1. **Sistema de Triggers**: Ativar comportamentos baseado em:
   - Intervalos de mensagens (similar ao IntervalMessagesKnowledgeBlockConfig)
   - Mudanças de status de tarefas
   - Triggers temporais
   - Palavras-chave específicas
2. **Injeção de Contexto**: Adicionar instruções temporárias ao agente:
   - Knowledge blocks relevantes
   - Support docs específicos
   - Instruções comportamentais
   - Priorização de ações
3. **Duração Controlada**: Comportamentos com tempo de vida definido

### 4. Influência na Geração de Resposta
1. **Contexto Enriquecido**: Adicionar informações sobre tarefas ativas ao contexto do agente
2. **Knowledge Blocks Dinâmicos**: Selecionar blocos baseado no estado das tarefas
3. **Instruções Comportamentais**: Modificar temporariamente o comportamento do agente
4. **Priorização de Ações**: Influenciar o foco da resposta baseado em tarefas pendentes

## Casos de Uso

### Caso 1: Mensagem com Criação de Tarefa
```
14:30 - Cliente envia: "Consegui marcar perícia para 20/02"
14:30 - skill_predict iniciado
14:30 - Task Management verifica elegibilidade (Stage: AGUARDANDO_PERICIA → Estratégia MODERATE)
14:30 - Task Detection identifica nova tarefa
14:30 - Task criada: "Perícia INSS - 20/02/2025"
14:30 - Knowledge blocks de "preparação_pericia" adicionados
14:30 - Agente responde: "Ótimo! Criei um lembrete para sua perícia..."
```

### Caso 2: Trigger de Comportamento
```
Cliente: Stage EM_ANDAMENTO, sem mensagens há 5 dias
Nova mensagem: "Como está meu processo?"

Execução:
- Task Management detecta trigger "processo_update"
- Behavior Task ativa: "Dar update proativo sobre andamento"
- Knowledge blocks de "status_update_templates" injetados
- Agente prioriza dar informações detalhadas sobre progresso
- Resposta focada em atualizações proativas
```

### Caso 3: Atualização de Status de Tarefa
```
Cliente: "Fiz a perícia hoje de manhã, correu tudo bem"
14:45 - Task Management identifica conclusão de tarefa
14:45 - Tarefa "Perícia INSS" atualizada para COMPLETED
14:45 - Trigger "pericia_followup" ativado
14:45 - Behavior Task: "Verificar próximos passos pós-perícia"
14:45 - Knowledge blocks "pos_pericia_followup" adicionados
14:45 - Agente responde focando em próximas etapas
```

### Caso 4: Estratégia Conservadora (Claim Inicial)
```
Claim ID: 11111
Stage: INICIAL
Mensagem: "Documentos enviados por email"
Task Management: Score baixo + Strategy CONSERVATIVE

Ação:
- Pular processamento de tarefas (estratégia conservadora)
- Não executa task detection (otimização de custo)
- Agente continua com fluxo normal sem tarefas
- Log: "Skipped task processing - conservative strategy"
```

### Caso 5: Estratégia Agressiva (Claim Crítico)
```
Claim ID: 22222
Stage: PRAZO_CRITICO
Mensagem: "Preciso protocolar recurso urgente"
Task Management: Score alto + Strategy AGGRESSIVE

Ação:
- Processa tarefas imediatamente
- Task criada: "Protocolar recurso até 16/01"
- Behavior Task HIGH priority ativada
- Knowledge blocks urgentes injetados
- Agente responde com foco total na urgência
```

### Caso 6: Fallback Gracioso
```
15:20 - Mensagem recebida
15:20 - Task Management falha (timeout DynamoDB)
15:20 - Sistema continua com fluxo normal
15:20 - Log de erro enviado para monitoramento
15:20 - Agente responde normalmente sem context de tarefas
15:20 - Alert enviado para tech team
```

### Caso 7: Otimização de Performance
```
Mensagem: "Ok, obrigado"
Task Management:
- Score de mudança baixo (mensagem curta, sem contexto)
- Última verificação há 2h (dentro do intervalo mínimo)
- Estratégia MODERATE → skip

Resultado:
- Task processing pulado (< 50ms economia)
- Agente responde normalmente
- Economia de 70% em chamadas desnecessárias
```

## Arquitetura Integrada

### Estrutura de Arquivos
```
lexter_copilot/
├── agents/
│   └── communication/
│       └── laas_whatsapp_internal/
│           ├── base.py (MODIFICADO - integração task management)
│           └── task_management/ (NOVO)
│               ├── __init__.py
│               ├── task_manager.py
│               ├── behavior_task_manager.py
│               ├── strategy_selector.py
│               └── integration.py
├── services/
│   ├── task_detection/ (EXISTENTE)
│   └── task_management/ (NOVO)
│       ├── __init__.py
│       ├── task_lifecycle.py
│       ├── eligibility_calculator.py
│       └── behavior_triggers.py
└── external_services/
    └── dynamodb/
        └── task_management_state.py (NOVO)
```

### Integração com BaseAgent
```python
# Modificação no base.py - skill_predict method
def skill_predict(self, input_: ProcessSkillInput) -> ProcessSkillOutput:
    # ... existing code ...

    early_return = self.determine_initial_agent_and_check_validity()
    if early_return:
        self._finalize_execution_and_cleanup()
        return early_return

    self.update_audio_preferences_and_dynamic_status()

    # 🔄 NOVA INTEGRAÇÃO - Task Management
    self._execute_task_management_integration()

    # iteractive_messages is the history we will use to invoke the LLM
    self.iteractive_messages = deepcopy(self.laas_messages_mem.get_formatted_chat_history())
    # ... rest of existing code ...
```

### Componentes Principais

#### 1. Task Management Integration (agents/communication/laas_whatsapp_internal/task_management/integration.py)
```python
def execute_task_management_integration(agent: LaasWhatsappInternalBaseAgent) -> None:
    """Executa integração de gestão de tarefas antes do loop principal"""

    # Verificar feature flag
    if not agent.is_flag_enabled("TASK_MANAGEMENT_INTEGRATION"):
        return

    try:
        start_time = time.time()

        # Inicializar componentes
        task_manager = TaskManager(agent.claim_id, agent.partner_id)
        strategy_selector = StrategySelector()
        behavior_manager = BehaviorTaskManager()

        # Determinar estratégia baseada no stage
        strategy = strategy_selector.get_strategy_for_stage(agent.claim_mem.claim.stage)

        # Verificar elegibilidade para processamento
        if not strategy.should_process_tasks(agent.claim_mem, agent.laas_messages_mem):
            logger.debug(f"Skipping task processing - strategy: {strategy.name}")
            return

        # Executar gestão de tarefas
        task_result = task_manager.execute_task_lifecycle(
            claim_mem=agent.claim_mem,
            messages_mem=agent.laas_messages_mem,
            strategy=strategy
        )

        # Processar behavior tasks
        behavior_result = behavior_manager.process_behavior_triggers(
            claim_mem=agent.claim_mem,
            messages_mem=agent.laas_messages_mem,
            current_agent=agent.current_agent
        )

        # Integrar resultados ao contexto do agente
        agent.integrate_task_management_results(task_result, behavior_result)

        execution_time = time.time() - start_time
        logger.info(f"Task management executed in {execution_time:.3f}s")

    except Exception as e:
        logger.error(f"Task management integration failed: {e}")
        # Continuar execução normal - fallback gracioso
```

#### 2. Task Manager (agents/communication/laas_whatsapp_internal/task_management/task_manager.py)
```python
class TaskManager:
    """Gerenciador principal de tarefas integrado ao fluxo de mensagens"""

    def __init__(self, claim_id: str, partner_id: str):
        self.claim_id = claim_id
        self.partner_id = partner_id
        self.state_manager = TaskManagementStateManager()
        self.task_lifecycle = TaskLifecycleManager()

    def execute_task_lifecycle(
        self,
        claim_mem: mem.ClaimMemoryPiece,
        messages_mem: mem.LaasMessagesMemoryPiece,
        strategy: ProcessingStrategy
    ) -> TaskManagementResult:
        """Executa ciclo completo de gestão de tarefas para a mensagem atual"""

        result = TaskManagementResult(claim_id=self.claim_id)

        try:
            # 1. Carregar estado atual
            current_state = self.state_manager.get_claim_state(self.claim_id)

            # 2. Verificar tarefas existentes
            existing_tasks = self._get_existing_tasks()
            result.existing_tasks = existing_tasks

            # 3. Detectar e criar novas tarefas
            new_tasks = self._detect_and_create_tasks(claim_mem, messages_mem)
            result.created_tasks = new_tasks

            # 4. Atualizar status de tarefas existentes
            updated_tasks = self._update_task_statuses(existing_tasks, messages_mem)
            result.updated_tasks = updated_tasks

            # 5. Finalizar tarefas completadas
            completed_tasks = self._finalize_completed_tasks(existing_tasks, messages_mem)
            result.completed_tasks = completed_tasks

            # 6. Remover tarefas obsoletas
            deleted_tasks = self._cleanup_obsolete_tasks(existing_tasks)
            result.deleted_tasks = deleted_tasks

            # 7. Atualizar estado
            self._update_state(current_state, result, strategy)

            logger.info(f"Task lifecycle executed: {len(new_tasks)} created, {len(updated_tasks)} updated, {len(completed_tasks)} completed")

        except Exception as e:
            logger.error(f"Error in task lifecycle: {e}")
            result.error = str(e)

        return result

    def _detect_and_create_tasks(
        self,
        claim_mem: mem.ClaimMemoryPiece,
        messages_mem: mem.LaasMessagesMemoryPiece
    ) -> List[Task]:
        """Usa o serviço task_detection para identificar e criar novas tarefas"""

        from lexter_copilot.services.task_detection import detect_and_create_tasks

        try:
            # Chamar o serviço existente de detecção
            detection_result = detect_and_create_tasks(self.claim_id)

            # Filtrar apenas tarefas realmente novas
            new_tasks = [task for task in detection_result.tasks_created
                        if not self._task_already_exists(task)]

            return new_tasks

        except Exception as e:
            logger.error(f"Error in task detection: {e}")
            return []

    def _update_task_statuses(
        self,
        existing_tasks: List[Task],
        messages_mem: mem.LaasMessagesMemoryPiece
    ) -> List[Task]:
        """Atualiza status de tarefas baseado no contexto das mensagens"""

        updated_tasks = []
        recent_messages = messages_mem.last_user_messages

        for task in existing_tasks:
            new_status = self.task_lifecycle.determine_new_status(task, recent_messages)
            if new_status and new_status != task.status:
                task.status = new_status
                task.updated_at = datetime.now()
                updated_tasks.append(task)
                logger.debug(f"Updated task {task.id} status to {new_status}")

        return updated_tasks
```

#### 3. State Manager (jobs/task_orchestrator/state_manager.py)
```python
class StateManager:
    """Gerencia estado de processamento dos claims"""

    def __init__(self):
        self.table = TaskOrchestratorStateTable()

    def get_claim_state(self, claim_id: str) -> Optional[ClaimProcessingState]:
        """Busca estado atual do claim"""

    def should_process_claim(self, claim_id: str, last_message_timestamp: datetime) -> bool:
        """Determina se claim deve ser processado"""

    def update_processing_state(self, claim_id: str, result: ProcessingResult) -> None:
        """Atualiza estado após processamento"""

    def mark_as_processing(self, claim_ids: List[str]) -> None:
        """Marca claims como em processamento"""
```

#### 4. Claim Processor (services/task_orchestrator/claim_processor.py)
```python
class ClaimProcessor:
    """Processa claims individuais usando task_detection"""

    def __init__(self):
        from lexter_copilot.services.task_detection import detect_and_create_tasks
        self.detect_tasks = detect_and_create_tasks

    def process_claim(self, claim_id: str) -> ClaimProcessingResult:
        """Processa um claim específico"""

        try:
            # Usar serviço de detecção de tarefas
            detection_result = self.detect_tasks(claim_id)

            return ClaimProcessingResult(
                claim_id=claim_id,
                status="SUCCESS",
                tasks_created=len(detection_result.tasks_created),
                task_types=[task.type for task in detection_result.tasks_created]
            )

        except Exception as e:
            return ClaimProcessingResult(
                claim_id=claim_id,
                status="FAILED",
                error_message=str(e)
            )
```

#### 5. Strategy Manager (jobs/task_orchestrator/strategy_manager.py)
```python
class StrategyManager:
    """Gerencia estratégias de processamento por stage do claim"""

    def __init__(self):
        self.strategies = self._load_strategies()

    def _load_strategies(self) -> Dict[str, ProcessingStrategy]:
        """Carrega configurações de estratégias por stage"""
        return {
            "CONSERVATIVE": ProcessingStrategy(
                min_interval_hours=48,
                min_messages_threshold=3,
                min_eligibility_score=40,
                keywords_required=["perícia", "agendamento", "documento", "prazo"],
                exclude_automated=True
            ),
            "MODERATE": ProcessingStrategy(
                min_interval_hours=24,
                min_messages_threshold=2,
                min_eligibility_score=30,
                keywords_optional=["atualização", "status", "acompanhamento"],
                include_system_messages=True
            ),
            "AGGRESSIVE": ProcessingStrategy(
                min_interval_hours=6,
                min_messages_threshold=1,
                min_eligibility_score=20,
                process_all_messages=True,
                real_time_processing=True,
                escalation_alerts=True
            )
        }

    def get_strategy_for_stage(self, stage: str) -> ProcessingStrategy:
        """Determina estratégia baseada no stage do claim"""

        stage_strategy_mapping = {
            # Estratégia Conservadora
            "INICIAL": "CONSERVATIVE",
            "CONTRATO_ASSINADO": "CONSERVATIVE",
            "DOCUMENTOS_ENVIADOS": "CONSERVATIVE",

            # Estratégia Moderada
            "EM_ANDAMENTO": "MODERATE",
            "AGUARDANDO_PERICIA": "MODERATE",
            "DOCUMENTOS_PENDENTES": "MODERATE",

            # Estratégia Agressiva
            "PRAZO_CRITICO": "AGGRESSIVE",
            "RECURSOS": "AGGRESSIVE",
            "FINALIZACAO": "AGGRESSIVE",
            "PAGAMENTO": "AGGRESSIVE"
        }

        strategy_key = stage_strategy_mapping.get(stage, "MODERATE")
        return self.strategies[strategy_key]

    def should_process_claim(self, claim: Claim, strategy: ProcessingStrategy,
                           eligibility_score: float) -> bool:
        """Determina se claim deve ser processado baseado na estratégia"""

        # Verificar score mínimo de elegibilidade
        if eligibility_score < strategy.min_eligibility_score:
            return False

        # Verificar intervalo mínimo desde último processamento
        if not self._check_minimum_interval(claim, strategy):
            return False

        # Verificar threshold de mensagens
        if not self._check_message_threshold(claim, strategy):
            return False

        # Verificar qualidade das mensagens se necessário
        if strategy.keywords_required and not self._has_required_keywords(claim, strategy):
            return False

        return True

#### 6. Eligibility Calculator (jobs/task_orchestrator/eligibility_calculator.py)
```python
class EligibilityCalculator:
    """Calcula score de elegibilidade para processamento de claims"""

    def calculate_score(self, claim: Claim) -> float:
        """Calcula score de 0-100 para determinar prioridade de processamento"""

        score = 0.0

        # Fator 1: Urgência por stage (0-40 pontos)
        score += self._calculate_stage_urgency(claim.stage)

        # Fator 2: Tempo desde última atualização (0-20 pontos)
        score += self._calculate_time_factor(claim.last_message_at)

        # Fator 3: Qualidade das mensagens (0-20 pontos)
        score += self._calculate_message_quality(claim.recent_messages)

        # Fator 4: Histórico de tasks criadas (0-10 pontos)
        score += self._calculate_success_history(claim)

        # Fator 5: Parceiro/Cliente premium (0-10 pontos)
        score += self._calculate_partner_factor(claim.partner)

        return min(score, 100.0)

    def _calculate_stage_urgency(self, stage: str) -> float:
        """Calcula urgência baseada no stage (0-40 pontos)"""
        stage_urgency = {
            "PRAZO_CRITICO": 40,
            "RECURSOS": 35,
            "FINALIZACAO": 30,
            "PAGAMENTO": 28,
            "AGUARDANDO_PERICIA": 25,
            "EM_ANDAMENTO": 20,
            "DOCUMENTOS_PENDENTES": 15,
            "DOCUMENTOS_ENVIADOS": 12,
            "CONTRATO_ASSINADO": 10,
            "INICIAL": 5
        }
        return stage_urgency.get(stage, 10)

    def _calculate_message_quality(self, messages: List[Message]) -> float:
        """Avalia qualidade das mensagens recentes (0-20 pontos)"""

        high_priority_keywords = [
            "perícia", "agendamento", "prazo", "urgente", "recurso",
            "vencimento", "protocolo", "audiência", "sentença"
        ]

        medium_priority_keywords = [
            "documento", "atualização", "status", "acompanhamento",
            "retorno", "consulta", "análise"
        ]

        score = 0.0
        for message in messages[-5:]:  # Últimas 5 mensagens
            content = message.content.lower()

            if any(keyword in content for keyword in high_priority_keywords):
                score += 4  # Max 20 pontos
            elif any(keyword in content for keyword in medium_priority_keywords):
                score += 2  # Max 10 pontos

        return min(score, 20.0)

#### 3. Behavior Task Manager (agents/communication/laas_whatsapp_internal/task_management/behavior_task_manager.py)
```python
class BehaviorTaskManager:
    """Gerencia tarefas de comportamento baseadas em triggers específicos"""

    def __init__(self):
        self.behavior_configs = self._load_behavior_configs()
        self.trigger_processor = BehaviorTriggerProcessor()

    def process_behavior_triggers(
        self,
        claim_mem: mem.ClaimMemoryPiece,
        messages_mem: mem.LaasMessagesMemoryPiece,
        current_agent: SubAgent
    ) -> BehaviorTaskResult:
        """Processa triggers de comportamento e ativa behavior tasks se necessário"""

        result = BehaviorTaskResult()

        for config_name, config in self.behavior_configs.items():
            if self._should_trigger_behavior(config, claim_mem, messages_mem):
                behavior_task = self._create_behavior_task(config, current_agent)
                result.activated_behaviors.append(behavior_task)
                logger.info(f"Activated behavior task: {config_name}")

        return result

    def _should_trigger_behavior(
        self,
        config: BehaviorTaskConfig,
        claim_mem: mem.ClaimMemoryPiece,
        messages_mem: mem.LaasMessagesMemoryPiece
    ) -> bool:
        """Determina se um behavior deve ser ativado baseado nas condições"""

        if config.trigger_type == "INTERVAL_MESSAGES":
            return self._check_interval_messages_trigger(config, messages_mem)
        elif config.trigger_type == "TIME_BASED":
            return self._check_time_based_trigger(config, claim_mem)
        elif config.trigger_type == "STATUS_CHANGE":
            return self._check_status_change_trigger(config, claim_mem)

        return False

    def _create_behavior_task(
        self,
        config: BehaviorTaskConfig,
        current_agent: SubAgent
    ) -> BehaviorTask:
        """Cria uma behavior task ativa com duração específica"""

        return BehaviorTask(
            config_name=config.name,
            instructions=config.behavior.instructions,
            priority=config.behavior.priority,
            expires_at=datetime.now() + timedelta(hours=config.behavior.duration_hours),
            knowledge_blocks_codes=config.behavior.knowledge_blocks_codes,
            support_docs_codes=config.behavior.support_docs_codes,
            agent_name=current_agent.name
        )

    def integrate_behavior_to_agent_context(
        self,
        behavior_tasks: List[BehaviorTask],
        agent: LaasWhatsappInternalBaseAgent
    ) -> None:
        """Integra behavior tasks ativas ao contexto do agente"""

        if not behavior_tasks:
            return

        # Adicionar instruções comportamentais
        behavior_instructions = []
        for task in sorted(behavior_tasks, key=lambda x: x.priority):
            behavior_instructions.append(f"COMPORTAMENTO ATIVO: {task.instructions}")

        if behavior_instructions:
            behavior_message = {
                "role": "developer",
                "content": "INSTRUÇÕES COMPORTAMENTAIS TEMPORÁRIAS:\n" + "\n".join(behavior_instructions)
            }
            agent.appended_messages.append(behavior_message)

        # Adicionar knowledge blocks específicos
        behavior_kb_codes = []
        for task in behavior_tasks:
            behavior_kb_codes.extend(task.knowledge_blocks_codes)

        if behavior_kb_codes:
            behavior_blocks = kb.get_many(behavior_kb_codes)
            agent.extra_knowledge_blocks.extend(behavior_blocks)

        logger.info(f"Integrated {len(behavior_tasks)} behavior tasks to agent context")

#### 4. Base Agent Integration (agents/communication/laas_whatsapp_internal/base.py - modifications)
```python
class LaasWhatsappInternalBaseAgent(BaseAgent):
    def __init__(self, ...):
        # ... existing code ...
        self.extra_knowledge_blocks = []  # Para behavior tasks
        self.task_management_result = None
        self.behavior_task_result = None

    def _execute_task_management_integration(self) -> None:
        """Executa integração de gestão de tarefas (novo método)"""

        from .task_management.integration import execute_task_management_integration
        execute_task_management_integration(self)

    def integrate_task_management_results(
        self,
        task_result: TaskManagementResult,
        behavior_result: BehaviorTaskResult
    ) -> None:
        """Integra resultados da gestão de tarefas ao contexto do agente"""

        self.task_management_result = task_result
        self.behavior_task_result = behavior_result

        # Integrar behavior tasks ao contexto
        if behavior_result.activated_behaviors:
            BehaviorTaskManager().integrate_behavior_to_agent_context(
                behavior_result.activated_behaviors, self
            )

        # Adicionar informações de tarefas ao contexto se relevante
        if task_result.created_tasks or task_result.updated_tasks:
            self._add_task_context_to_memory(task_result)

    def _select_knowledge_blocks(self) -> List[kb.KnowledgeBlock]:
        """Modificação do método existente para incluir behavior tasks"""

        selected_blocks = []

        # Existing knowledge block selection logic...
        if self.current_agent.knowledge_blocks_codes:
            blocks_from_codes = self._select_knowledge_blocks_from_codes()
            selected_blocks.extend(blocks_from_codes)

        if self.current_agent.knowledge_blocks_configs:
            blocks_from_configs = self._select_knowledge_blocks_from_configs()
            selected_blocks.extend(blocks_from_configs)

        # 🔄 NOVO: Adicionar knowledge blocks de behavior tasks
        if self.extra_knowledge_blocks:
            selected_blocks.extend(self.extra_knowledge_blocks)
            logger.info(f"Added {len(self.extra_knowledge_blocks)} behavior task knowledge blocks")

        # Remove duplicates while preserving order
        seen_codes = set()
        unique_blocks = []
        for block in selected_blocks:
            if block.code not in seen_codes:
                seen_codes.add(block.code)
                unique_blocks.append(block)

        return unique_blocks

#### 5. Integration Report Generator
```python
class ReportGenerator:
    """Gera relatórios de execução"""

    def generate_execution_report(self, results: ExecutionResult) -> TaskOrchestratorReport:
        """Gera relatório completo da execução"""

        return TaskOrchestratorReport(
            report_id=str(uuid.uuid4()),
            date=datetime.now().strftime("%Y-%m-%d"),
            execution_summary=self._calculate_summary(results),
            claims_summary=self._generate_claims_summary(results),
            task_types_breakdown=self._calculate_task_breakdown(results)
        )

    def format_slack_message(self, report: TaskOrchestratorReport) -> SlackMessage:
        """Formata relatório para envio no Slack"""
```

### Integração com Sistemas Existentes

#### DynamoDB Tables
```python
# external_services/dynamodb/task_orchestrator_state.py
class TaskOrchestratorStateTable(DynamoDBTable):
    table_name = "task-orchestrator-state"

    def get_claim_state(self, claim_id: str) -> Optional[Dict]
    def upsert_claim_state(self, state: ClaimProcessingState) -> None
    def get_claims_with_new_messages(self, since: datetime) -> List[Dict]
```

#### Slack Integration
```python
# Reutilizar padrão do daily_conversation_metrics
from lexter_copilot.external_services.slack.client import SlackClient

def send_orchestrator_report(report: TaskOrchestratorReport):
    """Envia relatório para canais do Slack"""

    # Canal para legal ops
    slack_client.send_message(
        channel="#legal-ops-alerts",
        message=format_legal_ops_message(report)
    )

    # Canal para comercial
    slack_client.send_message(
        channel="#commercial-insights",
        message=format_commercial_message(report)
    )
```

## Otimização de Custos e Performance

### Estratégias de Redução de Custos
1. **Filtragem Inteligente**: Score de elegibilidade elimina 70-80% dos processamentos desnecessários
2. **Processamento Seletivo por Stage**: Claims iniciais processados com menor frequência
3. **Cache de Elegibilidade**: Evitar recálculos desnecessários por 6-12h
4. **Rate Limiting Inteligente**: Adaptar velocidade baseado na prioridade
5. **Batching Otimizado**: Agrupar claims similares para eficiência de API

### Métricas de Custo Esperadas
```
Cenário Base (sem otimização):
- 1000 claims elegíveis/dia × 100% processamento = 1000 chamadas task_detection
- Custo estimado: $500/dia

Cenário Otimizado (com estratégias):
- 1000 claims × 25% aprovados por elegibilidade = 250 chamadas task_detection
- Custo estimado: $125/dia
- **Economia: 75% (~ $275/dia ou $8.250/mês)**

Distribuição por Prioridade:
- Prioridade 1 (críticos): 50 claims × 100% processamento = 50 chamadas
- Prioridade 2 (médios): 150 claims × 60% processamento = 90 chamadas
- Prioridade 3 (baixos): 800 claims × 15% processamento = 120 chamadas
- Total: 260 chamadas (74% economia)
```

### Monitoramento de Custo-Benefício
```python
# Métricas de acompanhamento
cost_metrics = {
    "calls_saved_per_day": "number",
    "cost_savings_percentage": "percentage",
    "tasks_created_per_dollar": "ratio",
    "false_negative_rate": "percentage",  # Claims importantes pulados
    "optimization_effectiveness": "score"
}

# Alertas de qualidade
quality_alerts = {
    "eligibility_too_restrictive": "score < 20 and skip_rate > 90%",
    "missing_critical_tasks": "critical_stage_claims skipped > 5%",
    "strategy_misconfiguration": "aggressive_strategy skip_rate > 50%"
}
```

## DOs e DON'Ts

### DOs ✅
1. **Integrar naturalmente ao fluxo**: Executar como parte do skill_predict sem impactos perceptíveis
2. **Usar task_detection existente**: Reutilizar serviço já implementado e testado
3. **Implementar fallback gracioso**: Continuar funcionamento normal mesmo com falhas
4. **Otimizar performance**: Manter execução < 200ms para não impactar UX
5. **Aplicar estratégias por stage**: Otimizar processamento baseado no estágio do claim
6. **Usar behavior tasks inteligentemente**: Injetar comportamentos temporários relevantes
7. **Integrar com knowledge blocks**: Expandir sistema existente com contexto de tarefas
8. **Monitorar impacto**: Métricas de performance e efetividade
9. **Feature flag tudo**: Permitir ativação/desativação granular
10. **Seguir padrões existentes**: Integrar-se harmoniosamente com arquitetura atual

### DON'Ts ❌
1. **Não impactar tempo de resposta**: Evitar qualquer delay perceptível ao usuário
2. **Não quebrar fluxo normal**: Sistema deve ser transparente para o usuário
3. **Não criar dependências críticas**: Task management é enhancement, não requirement
4. **Não processar desnecessariamente**: Usar estratégias para otimizar quando executar
5. **Não ignorar erros**: Log tudo mas continue funcionamento normal
6. **Não duplicar lógica**: Reutilizar task_detection e outros serviços existentes
7. **Não hardcodar configs**: Usar configurações flexíveis e feature flags
8. **Não sobrecarregar agentes**: Injetar apenas contexto relevante
9. **Não criar loops infinitos**: Behavior tasks têm duração limitada
10. **Não afetar outros agentes**: Isolamento completo entre diferentes tipos de agente

## Roadmap/Próximos Passos

### Fase 1: Integração Base (Sprint 1)
- [ ] Criar estrutura de arquivos integrada no módulo agents
- [ ] Implementar tabela DynamoDB task-management-state
- [ ] Criar schemas e modelos de dados (TaskManagementResult, BehaviorTask)
- [ ] Implementar TaskManagementStateManager básico
- [ ] Adicionar hook `_execute_task_management_integration()` no BaseAgent
- [ ] Implementar feature flag TASK_MANAGEMENT_INTEGRATION

### Fase 2: Task Manager Core (Sprint 2)
- [ ] Implementar TaskManager com integração ao task_detection
- [ ] Criar TaskLifecycleManager para gestão de status
- [ ] Implementar StrategySelector para otimização por stage
- [ ] Adicionar fallback gracioso para falhas
- [ ] Implementar métricas de performance (< 200ms)

### Fase 3: Behavior Tasks (Sprint 3)
- [ ] Implementar BehaviorTaskManager com sistema de triggers
- [ ] Criar configs de comportamento (YAML)
- [ ] Implementar triggers: INTERVAL_MESSAGES, TIME_BASED, STATUS_CHANGE
- [ ] Integrar behavior tasks ao contexto do agente
- [ ] Adicionar injeção dinâmica de knowledge blocks

### Fase 4: Integração Avançada (Sprint 4)
- [ ] Modificar `_select_knowledge_blocks()` para incluir behavior tasks
- [ ] Implementar integração com appended_messages
- [ ] Criar sistema de priorização de behaviors (HIGH/MEDIUM/LOW)
- [ ] Adicionar duração temporal das behavior tasks
- [ ] Implementar limpeza automática de behaviors expirados

### Fase 5: Otimização e Monitoramento (Sprint 5)
- [ ] Implementar estratégias de elegibilidade por stage
- [ ] Adicionar métricas de economia de processamento
- [ ] Criar dashboard de task management performance
- [ ] Implementar alertas para falhas recorrentes
- [ ] Otimizar queries DynamoDB para performance

### Fase 6: Testes e Deploy (Sprint 6)
- [ ] Testes A/B com feature flag em subset de claims
- [ ] Validação de performance em ambiente staging
- [ ] Testes de integração com todos os agentes existentes
- [ ] Deploy gradual em produção (10% → 50% → 100%)
- [ ] Monitoramento de impacto na experiência do usuário
- [ ] Documentação completa para troubleshooting

## Considerações Técnicas

### Performance e Escalabilidade
- **Processamento paralelo**: Usar ThreadPoolExecutor para processar claims simultaneamente
- **Rate limiting**: Implementar controles para não sobrecarregar APIs
- **Timeout configurável**: Evitar execuções muito longas
- **Chunking inteligente**: Dividir processamento em chunks baseado na carga

### Monitoramento e Observabilidade
- **CloudWatch metrics**: Número de claims processados, tasks criadas, falhas
- **CloudWatch logs**: Logs estruturados para troubleshooting
- **Alertas**: Notificações para falhas críticas ou performance degradada
- **Dashboard**: Visibilidade em tempo real do sistema

### Configuração e Feature Flags
- **TASK_ORCHESTRATOR**: Liga/desliga o orquestrador completo
- **BATCH_SIZE**: Número de claims processados por batch
- **MIN_ELIGIBILITY_SCORE**: Score mínimo para processamento (padrão: 30)
- **STRATEGY_OVERRIDE**: Forçar estratégia específica (CONSERVATIVE/MODERATE/AGGRESSIVE)
- **COST_OPTIMIZATION_ENABLED**: Liga/desliga otimizações de custo
- **PROCESSING_STRATEGIES**: Configuração detalhada das estratégias por stage
- **SLACK_NOTIFICATIONS**: Controla envio de notificações
- **ESCALATION_ALERTS**: Alertas para claims críticos

### Configurações de Estratégias por Ambiente
```yaml
# production.yml
task_orchestrator:
  strategies:
    conservative:
      min_interval_hours: 48
      min_eligibility_score: 40
      cost_optimization: true
    moderate:
      min_interval_hours: 24
      min_eligibility_score: 30
      cost_optimization: true
    aggressive:
      min_interval_hours: 6
      min_eligibility_score: 20
      cost_optimization: false
      escalation_enabled: true

  thresholds:
    min_global_score: 30
    max_claims_per_execution: 500
    priority_1_limit: 50
    priority_2_limit: 150
    priority_3_limit: 300

# staging.yml
task_orchestrator:
  strategies:
    conservative:
      min_eligibility_score: 20  # Mais permissivo para testes
    moderate:
      min_eligibility_score: 15
    aggressive:
      min_eligibility_score: 10

  thresholds:
    min_global_score: 15
    max_claims_per_execution: 100
```

### Integração com Sistemas Legados
- **Compatibilidade**: Não afetar fluxos existentes de criação de tarefas
- **Observabilidade**: Logs detalhados para auditoria
- **Rollback**: Capacidade de desativar rapidamente se necessário
