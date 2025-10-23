# Claim Execution Cleanup Job

## Visão Geral
Job automatizado para detectar e marcar execuções de claims presas no status `PROCESSING` há mais de 2 horas como `FAILED`, enviando alertas via Slack para a equipe técnica.

## Motivação
O sistema atual possui um job `claim_execution` que verifica execuções presas, mas essa funcionalidade está acoplada ao processamento principal. Este job dedicado permite:

- **Monitoramento contínuo** das execuções presas
- **Recuperação automática** marcando execuções como `FAILED`
- **Alertas proativos** via Slack para ação técnica
- **Frequência otimizada** (a cada 10-15 minutos)

## Funcionalidades

### 🔍 Detecção Automática
- Busca execuções em status `PROCESSING`
- Identifica execuções presas há mais de 2 horas
- Verifica timestamp das execuções

### 🔄 Recuperação Automática
- Marca execuções presas como `FAILED`
- Adiciona mensagem de erro descritiva
- Permite reprocessamento posterior

### 📢 Alertas Slack
- Notifica canal técnico sobre execuções presas
- Mostra detalhes de cada execução afetada
- Indica tempo que cada execução está presa

### 📊 Métricas e Logs
- Logs estruturados para debugging
- Contadores de execuções processadas
- Métricas de performance

## Arquitetura

### Componentes Principais
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Lambda Job    │───▶│   DynamoDB      │───▶│   Slack Alert   │
│   (Cleanup)     │    │   (Executions)  │    │   (Technical)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
        │                        │                        │
        ▼                        ▼                        ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  CloudWatch     │    │  Update Status  │    │  Team Action    │
│  Logs & Metrics │    │  PROCESSING→    │    │  Investigation  │
│                 │    │  FAILED         │    │  Required       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Fluxo de Execução
1. **Buscar** execuções em `PROCESSING`
2. **Filtrar** execuções antigas (> 2h)
3. **Marcar** como `FAILED` se habilitado
4. **Alertar** via Slack
5. **Retornar** resultado com métricas

## Configuração

### Scheduling
- **Staging**: A cada 10 minutos
- **Produção**: A cada 15 minutos
- **Timeout**: 5 minutos
- **Memory**: 1024 MB

### Parâmetros
```yaml
claim_execution_cleanup:
  max_processing_time_hours: 2    # Tempo limite para execução
  auto_fail_stuck: true           # Marcar como FAILED automaticamente
  alert_threshold: 1              # Alertar se > 1 execução presa
```

## Implementação

### Arquivos Necessários

#### Etapa 1: Core
- `lexter_copilot/jobs/claim_execution_cleanup/lambda_handler.py`
- `lexter_copilot/jobs/claim_execution_cleanup/schemas.py`
- `lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup`

#### Etapa 2: Alertas
- Integração com Slack
- Métricas CloudWatch
- Tratamento de erros

#### Etapa 3: Configuração
- `lexter_copilot/core/config.py`
- `lexter_copilot/config_files/staging.yml`
- `lexter_copilot/config_files/production.yml`

#### Etapa 4: Deploy
- `cdk/stacks/jobs_stack.py`
- Testes unitários
- Validação em staging

## Dependências

### Serviços Existentes
- `lexter_copilot.services.claim_execution.crud` - CRUD das execuções
- `lexter_copilot.external_services.slack.send_message` - Alertas Slack
- `lexter_copilot.core.database.get_assistant_table` - Acesso ao DynamoDB

### Infraestrutura
- **DynamoDB**: Tabela `lexter-copilot-assistant-{env}`
- **Lambda**: Runtime Python 3.10
- **CloudWatch**: Logs e métricas
- **EventBridge**: Scheduling via cron

## Monitoramento

### Métricas Chave
- Total de execuções em `PROCESSING`
- Número de execuções presas detectadas
- Execuções marcadas como `FAILED`
- Tempo de execução do job

### Alertas
- **Slack**: Execuções presas detectadas
- **SNS**: Falha do job
- **CloudWatch**: Métricas anômalas

### Logs
```
[INFO] Starting claim execution cleanup job
[INFO] Found 45 PROCESSING executions
[WARNING] Stuck execution detected: exec123 (stuck for 3h)
[INFO] Successfully marked 2 executions as FAILED
[INFO] Stuck execution alert sent successfully
```

## Validação

### Testes Unitários
- Detecção de execuções presas
- Marcação como `FAILED`
- Envio de alertas
- Tratamento de erros

### Testes de Integração
- Acesso ao DynamoDB
- Integração com Slack
- Métricas CloudWatch

### Validação em Staging
- Deploy e monitoramento por 24h
- Verificação de alertas
- Validação de performance

## Impacto

### Benefícios
- **Recuperação automática** de execuções presas
- **Redução de intervenção manual**
- **Monitoramento proativo**
- **Melhoria na confiabilidade** do sistema

### Riscos Mitigados
- Execuções presas indefinidamente
- Falta de visibilidade sobre problemas
- Sobrecarga da equipe técnica

## Próximos Passos

1. **Implementar** arquivos core (Etapa 1)
2. **Adicionar** alertas e métricas (Etapa 2)
3. **Configurar** deployment (Etapa 3)
4. **Testar** e validar (Etapa 4)
5. **Monitorar** em produção

## Documentação

- [📋 Requisitos Detalhados](./0_REQUISITOS.md)
- [🔧 Guia de Implementação](./1_IMPLEMENTACAO.md)

---

**Criado em:** 14 de julho de 2025
**Mantido por:** Equipe Lexter Copilot
**Status:** Em desenvolvimento
