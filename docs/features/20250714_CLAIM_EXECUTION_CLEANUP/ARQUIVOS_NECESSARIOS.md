# Arquivos Necessários - Claim Execution Cleanup Job

## Resumo da Entrega

Este documento lista todos os arquivos necessários para implementar o job de cleanup de claim executions, organizados por etapa de desenvolvimento.

## Etapa 1: Implementação Core

### 📁 Novos Arquivos - Core Job
```
lexter_copilot/jobs/claim_execution_cleanup/
├── __init__.py                                    # Inicialização do módulo
├── lambda_handler.py                              # Função principal do Lambda
├── schemas.py                                     # Modelos de dados do job
└── Dockerfile.claim-execution-cleanup             # Container para deployment
```

**Descrição:**
- **lambda_handler.py**: Contém a lógica principal do job, funções de detecção e marcação
- **schemas.py**: Define os modelos de resposta e status do job
- **Dockerfile**: Container baseado em Python 3.10 para deployment no Lambda

**Dependências:**
- `lexter_copilot.services.claim_execution.crud` (existente)
- `lexter_copilot.external_services.slack.send_message` (existente)
- `lexter_copilot.core.database` (existente)

## Etapa 2: Alertas e Monitoramento

### 📁 Melhorias em Arquivos Existentes
```
lexter_copilot/jobs/claim_execution_cleanup/
└── lambda_handler.py                              # Adicionar funções de métricas
```

**Funcionalidades adicionadas:**
- Função `_log_execution_metrics()` para logging detalhado
- Função `_validate_system_health()` para validação de saúde
- Melhorias no tratamento de erros
- Alertas mais detalhados no Slack

**Dependências adicionais:**
- `lexter_copilot.external_services.sns_alerts` (existente)

## Etapa 3: Configuração e Deploy

### 📁 Arquivos de Configuração
```
lexter_copilot/
├── core/
│   └── config.py                                  # Adicionar ClaimExecutionCleanupJobConfig
├── config_files/
│   ├── staging.yml                                # Configuração staging
│   └── production.yml                             # Configuração produção
└── cdk/stacks/
    └── jobs_stack.py                              # Configuração CDK (sem alteração)
```

**Alterações necessárias:**

#### config.py
```python
class ClaimExecutionCleanupJobConfig(JobConfig):
    max_processing_time_hours: int = 2
    auto_fail_stuck: bool = True
    alert_threshold: int = 1

class AppConfigJobs(BaseModel):
    # ... existentes ...
    claim_execution_cleanup: Optional[ClaimExecutionCleanupJobConfig] = None
```

#### staging.yml
```yaml
jobs:
  # ... existentes ...
  claim_execution_cleanup:
    name: "claim-execution-cleanup"
    output: "ClaimExecutionCleanupOutput"
    memory_size: 1024
    timeout: 300
    cronjob_expressions:
      - "cron(*/10 * * * ? *)"
    dockerfile_path: "lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup"
    enabled: true
    max_processing_time_hours: 2
    auto_fail_stuck: true
    alert_threshold: 1
```

#### production.yml
```yaml
jobs:
  # ... existentes ...
  claim_execution_cleanup:
    name: "claim-execution-cleanup"
    output: "ClaimExecutionCleanupOutput"
    memory_size: 1024
    timeout: 300
    cronjob_expressions:
      - "cron(*/15 * * * ? *)"  # Menos frequente em produção
    dockerfile_path: "lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup"
    enabled: true
    max_processing_time_hours: 2
    auto_fail_stuck: true
    alert_threshold: 1
```

## Etapa 4: Testes e Validação

### 📁 Arquivos de Teste
```
tests/
└── jobs/
    └── claim_execution_cleanup/
        ├── __init__.py
        ├── test_lambda_handler.py                 # Testes unitários principais
        ├── test_schemas.py                        # Testes dos modelos
        └── test_integration.py                    # Testes de integração
```

**Testes implementados:**
- Detecção de execuções presas
- Marcação como FAILED
- Envio de alertas Slack
- Tratamento de erros
- Validação de configurações

## Arquivos de Referência (Existentes)

### 📁 Arquivos Analisados para Padrões
Estes arquivos foram usados como referência para implementar o novo job:

```
lexter_copilot/
├── jobs/
│   ├── laas_fup_administrative_case_proceedings/
│   │   ├── Dockerfile.laas-fup-administrative-case-proceedings
│   │   ├── lambda_handler.py
│   │   └── schemas.py
│   └── claim_execution/
│       ├── Dockerfile.claim-execution
│       ├── lambda_handler.py
│       └── schemas.py
├── services/
│   └── claim_execution/
│       ├── crud.py
│       ├── enums.py
│       ├── schemas.py
│       └── api.py
├── external_services/
│   └── slack/
│       ├── send_message.py
│       └── schemas.py
├── core/
│   └── config.py
├── config_files/
│   ├── staging.yml
│   └── production.yml
└── cdk/stacks/
    └── jobs_stack.py
```

## Dependências do Sistema

### 📁 Serviços Existentes Utilizados
- `lexter_copilot.services.claim_execution.crud` - CRUD das execuções
- `lexter_copilot.external_services.slack.send_message` - Alertas Slack
- `lexter_copilot.core.database.get_assistant_table` - Acesso ao DynamoDB
- `lexter_copilot.core.config.cfg` - Configurações
- `lexter_copilot.core.app_logger.logger` - Logging
- `lexter_copilot.external_services.sns_alerts` - Alertas de erro

### 📁 Infraestrutura Necessária
- **DynamoDB**: Tabela `lexter-copilot-assistant-{environment}` (existente)
- **Lambda**: Runtime Python 3.10 (existente)
- **EventBridge**: Scheduling via cron (existente)
- **CloudWatch**: Logs e métricas (existente)
- **Slack**: Canal técnico para alertas (existente)

## Checklist de Implementação

### ✅ Etapa 1: Core (Crítico)
- [ ] Criar `lexter_copilot/jobs/claim_execution_cleanup/__init__.py`
- [ ] Implementar `lexter_copilot/jobs/claim_execution_cleanup/lambda_handler.py`
- [ ] Criar `lexter_copilot/jobs/claim_execution_cleanup/schemas.py`
- [ ] Criar `lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup`

### ✅ Etapa 2: Alertas (Importante)
- [ ] Adicionar métricas no `lambda_handler.py`
- [ ] Implementar validação de saúde do sistema
- [ ] Melhorar tratamento de erros
- [ ] Testar integração com Slack

### ✅ Etapa 3: Configuração (Crítico)
- [ ] Atualizar `lexter_copilot/core/config.py`
- [ ] Configurar `lexter_copilot/config_files/staging.yml`
- [ ] Configurar `lexter_copilot/config_files/production.yml`
- [ ] Verificar `cdk/stacks/jobs_stack.py` (sem alteração necessária)

### ✅ Etapa 4: Testes (Importante)
- [ ] Criar testes unitários
- [ ] Implementar testes de integração
- [ ] Validar em staging
- [ ] Documentar monitoramento

## Comandos de Deploy

```bash
# 1. Validar configurações
make validate-config

# 2. Build da imagem
make build-job JOB_NAME=claim-execution-cleanup

# 3. Deploy staging
make deploy-staging

# 4. Validar em staging
make test-staging-job JOB_NAME=claim-execution-cleanup

# 5. Deploy produção
make deploy-production
```

## Monitoramento Pós-Deploy

### 📊 Métricas a Acompanhar
- Execuções processadas por minuto
- Tempo médio de execução do job
- Número de execuções marcadas como FAILED
- Frequência de alertas Slack

### 🚨 Alertas a Configurar
- Job falhando consecutivamente
- Mais de 10 execuções presas por vez
- Tempo de execução > 2 minutos
- Falha na integração com Slack

---

**Total de arquivos novos:** 4
**Total de arquivos modificados:** 3
**Total de arquivos de teste:** 4
**Tempo estimado de implementação:** 2-3 dias
