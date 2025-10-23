# Claim Execution Cleanup Job

## Objetivo
Criar um job automatizado que identifica e marca como `FAILED` as execuções de claims que estão presas no status `PROCESSING` há mais de 2 horas, além de enviar alertas via Slack para notificar a equipe técnica sobre essas situações.

## Contexto
Atualmente, o sistema possui um job `claim_execution` que processa execuções enfileiradas e verifica execuções presas, mas essa funcionalidade está acoplada ao processamento principal. Precisamos de um job dedicado exclusivamente para o cleanup, que rode com mais frequência e seja mais focado na detecção e recuperação de execuções problemáticas.

### Problemas Identificados:
1. **Execuções presas**: Claims que ficam em `PROCESSING` indefinidamente por falhas no Step Function
2. **Falta de monitoramento**: Ausência de alertas específicos para execuções problemáticas
3. **Recuperação manual**: Necessidade de intervenção manual para marcar execuções como `FAILED`

## Esquema/Estrutura

### Tabela DynamoDB (Existente)
- **Tabela**: `lexter-copilot-assistant-{environment}`
- **Chave primária**: `PK` (claim_id) + `SK` (execution_id)
- **GSI1**: `GSI1_PK` (status) + `GSI1_SK` (timestamp)

### Estrutura de Dados
```python
class ClaimExecutionOut:
    claim_id: str
    execution_id: str
    status: ClaimExecutionStatus  # ACCEPTED, PROCESSING, COMPLETED, FAILED
    timestamp: datetime
    input: ProcessSkillInput
    error: Optional[str]
```

### Canais Slack
- **Canal principal**: `cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME`
- **Cor do alerta**: `red` (indica ação técnica necessária)

## Requisitos Funcionais

### 1. Detecção de Execuções Presas
- Buscar todas as execuções com status `PROCESSING`
- Verificar se o `timestamp` é anterior a 2 horas atrás
- Identificar execuções que estão "presas" no sistema

### 2. Marcação como Falha
- Atualizar o status das execuções presas para `FAILED`
- Adicionar mensagem de erro explicativa: `"Execution marked as FAILED due to being stuck in PROCESSING status for more than 2 hours"`
- Manter log detalhado de todas as atualizações

### 3. Notificação via Slack
- Enviar alerta para o canal técnico
- Incluir informações detalhadas sobre as execuções afetadas
- Mostrar tempo em que cada execução estava presa
- Incluir links para monitoramento quando possível

### 4. Logs e Monitoramento
- Log de início e fim do job
- Contadores de execuções processadas
- Tratamento de erros com alertas específicos

## Casos de Uso

### Caso 1: Execuções Presas Detectadas
```python
# Entrada: 3 execuções em PROCESSING há 3h, 4h e 5h
processing_executions = [
    ClaimExecutionOut(claim_id="claim1", execution_id="exec1", status="PROCESSING", timestamp=datetime(2025, 7, 14, 10, 0, 0)),
    ClaimExecutionOut(claim_id="claim2", execution_id="exec2", status="PROCESSING", timestamp=datetime(2025, 7, 14, 9, 0, 0)),
    ClaimExecutionOut(claim_id="claim3", execution_id="exec3", status="PROCESSING", timestamp=datetime(2025, 7, 14, 8, 0, 0)),
]

# Processamento: Todas são marcadas como FAILED
# Saída: Alerta Slack com detalhes das 3 execuções
```

### Caso 2: Nenhuma Execução Presa
```python
# Entrada: Execuções em PROCESSING há menos de 2h
processing_executions = [
    ClaimExecutionOut(claim_id="claim1", execution_id="exec1", status="PROCESSING", timestamp=datetime(2025, 7, 14, 13, 0, 0)),
]

# Processamento: Nenhuma ação necessária
# Saída: Log informativo apenas
```

### Caso 3: Erro no Processamento
```python
# Entrada: Falha ao acessar o DynamoDB
# Processamento: Exceção capturada
# Saída: Alerta de erro do job via SNS
```

## DOs e DON'Ts

### ✅ DOs
1. **Use as funções existentes** do `lexter_copilot.services.claim_execution.crud`
2. **Implemente rate limiting** para evitar sobrecarga do DynamoDB
3. **Use logs estruturados** com informações úteis para debugging
4. **Teste em staging** antes de habilitar em produção
5. **Siga o padrão de mensagens Slack** existente com `SlackMessage` e `SlackAttachment`
6. **Mantenha compatibilidade** com o job `claim_execution` existente
7. **Use transações** quando necessário para garantir consistência

### ❌ DON'Ts
1. **Não modifique** o job `claim_execution` existente
2. **Não faça queries** desnecessárias no DynamoDB
3. **Não envie alertas** para execuções que não estão realmente presas
4. **Não ignore tratamento de erros** - toda falha deve ser logada
5. **Não hardcode valores** - use configurações do `cfg`
6. **Não processe execuções** que já estão em `COMPLETED` ou `FAILED`
7. **Não execute** se não houver execuções para processar

## Roadmap/Próximos Passos

### Fase 1: Implementação Core (Etapa 1)
**Arquivos necessários:**
- `lexter_copilot/jobs/claim_execution_cleanup/lambda_handler.py`
- `lexter_copilot/jobs/claim_execution_cleanup/schemas.py`
- `lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup`

**Funcionalidades:**
- Estrutura básica do job
- Detecção de execuções presas
- Marcação como `FAILED`
- Logs básicos

### Fase 2: Alertas e Monitoramento (Etapa 2)
**Arquivos necessários:**
- Atualização do `lambda_handler.py` para incluir alertas Slack
- Configuração nos arquivos YML

**Funcionalidades:**
- Alertas Slack detalhados
- Métricas de performance
- Tratamento de erros robusto

### Fase 3: Configuração e Deploy (Etapa 3)
**Arquivos necessários:**
- Atualização do `lexter_copilot/core/config.py`
- Atualização do `lexter_copilot/config_files/staging.yml`
- Atualização do `lexter_copilot/config_files/production.yml`
- Atualização do `cdk/stacks/jobs_stack.py`

**Funcionalidades:**
- Configuração completa do job
- Agendamento via cron
- Deploy automático

### Fase 4: Testes e Validação (Etapa 4)
**Arquivos necessários:**
- Testes unitários
- Testes de integração
- Documentação de monitoramento

**Funcionalidades:**
- Validação em staging
- Monitoramento de performance
- Ajustes finais

### Configuração Proposta
```yaml
# staging.yml e production.yml
claim_execution_cleanup:
  name: "claim-execution-cleanup"
  output: "ClaimExecutionCleanupOutput"
  memory_size: 1024
  timeout: 300  # 5 minutos
  cronjob_expressions:
    - "cron(*/10 * * * ? *)"  # A cada 10 minutos
  dockerfile_path: "lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup"
  enabled: true
  max_processing_time_hours: 2
  auto_fail_stuck: true
```

## Dependências
- **Core**: `lexter_copilot.services.claim_execution.crud`
- **Slack**: `lexter_copilot.external_services.slack.send_message`
- **Database**: `lexter_copilot.core.database.get_assistant_table`
- **Config**: `lexter_copilot.core.config.cfg`
- **Logs**: `lexter_copilot.core.app_logger.logger`
