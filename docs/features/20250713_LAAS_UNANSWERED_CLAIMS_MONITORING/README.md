# Job de Monitoramento de Claims Não Respondidas - LAAS

## Visão Geral

Esta feature implementa um job automatizado para monitorar claims do sistema LAAS (Legal-as-a-Service) que não receberam resposta do agente nas últimas 2 horas, garantindo que nenhum cliente fique sem atendimento.

## Problema Resolvido

### Contexto
- Claims com IA habilitada podem falhar em responder automaticamente
- Requerentes ficam sem resposta, impactando negativamente a experiência
- Ausência de monitoramento proativo para identificar essas situações

### Solução
Job que executa a cada 30 minutos (staging) ou 15 minutos (produção) para:
- **Primeira etapa**: Consultar data lake para pré-filtrar claims candidatas
- **Segunda etapa**: Validar claims via API real-time para confirmar critérios
- **Terceira etapa**: Reativar o processamento automático via WhatsApp worker

## Arquitetura

```mermaid
graph TD
    A[Cron Job] --> B[Lambda Handler]
    B --> C{Feature Flag Enabled?}
    C -->|No| D[Skip Execution]
    C -->|Yes| E[Query Data Lake]
    E --> F[Filter Candidate Claims]
    F --> G[Validate via LAAS API]
    G --> H[Filter by Last Message = APPLICANT]
    H --> I[Verify Timestamp > 2h]
    I --> J[Confirm No Agent Response]
    J --> K[Start WhatsApp Execution]
    K --> L[Step Functions]
    L --> M[WhatsApp Chat Worker]
    M --> N[Response to Client]
```

## Estratégia de Otimização

### Abordagem Híbrida: Data Lake + API Real-time

**Problema Original**: Consultar diretamente a API do LAAS para todas as claims é lento e consome recursos desnecessariamente.

**Solução Implementada**:
1. **Pré-filtro via Data Lake**: Consulta SQL otimizada para identificar claims candidatas
2. **Validação via API**: Verificação real-time apenas para claims pré-selecionadas
3. **Processamento Eficiente**: Redução significativa do número de chamadas à API

### Benefícios
- ✅ **Performance**: Redução de 80-90% no tempo de execução
- ✅ **Escalabilidade**: Suporta grandes volumes de claims
- ✅ **Recursos**: Menor consumo de CPU e memória
- ✅ **Confiabilidade**: Dados frescos via validação API

## Estrutura de Arquivos

### Documentação
- `0_REQUISITOS.md` - Especificações completas e casos de uso
- `1_IMPLEMENTACAO.md` - Detalhes técnicos e código
- `README.md` - Visão geral (este arquivo)

### Implementação
```
lexter_copilot/jobs/laas_unanswered_claims_monitoring/
├── schemas.py                          # Estruturas de dados
├── lambda_handler.py                   # Lógica principal
├── queries/                            # Consultas SQL do data lake
│   ├── unanswered_claims_staging.sql   # Query para staging
│   └── unanswered_claims_production.sql # Query para produção
├── data_lake_client.py                 # Cliente para consultas data lake
└── Dockerfile.laas-unanswered-claims-monitoring
```

### Configuração
```
lexter_copilot/
├── core/config.py                      # Configuração do job
├── config_files/
│   ├── staging.yml                     # Config staging
│   └── production.yml                  # Config produção
└── external_services/feature_flags.py  # Feature flag
```

## Fluxo de Execução

1. **Ativação**: Cron job executa conforme cronograma
2. **Validação**: Verifica se feature flag está habilitada
3. **Pré-filtro**: Consulta data lake para claims candidatas
4. **Validação**: Confirma critérios via API real-time
5. **Processamento**: Executa WhatsApp worker para claims validadas
6. **Métricas**: Registra resultados e estatísticas

## Critérios de Elegibilidade

### Pré-filtro (Data Lake)
- Claims ativas com IA habilitada
- Última atividade entre 2 horas e 7 dias
- Filtros por stage e status

### Validação Final (API Real-time)
- ✅ `ai_enabled = True`
- ✅ `last_message.sender = APPLICANT`
- ✅ `last_message.timestamp < (now - 2 hours)`
- ✅ Não há mensagens de AI/USER após a última do APPLICANT

## Consultas Data Lake

### Tabelas Utilizadas
- `silver_mongo_legal_core_production.claims` - Dados das claims
- `silver_mongo_legal_core_production.events` - Eventos e timestamps
- `ftran_google_sheets.partner` - Configurações de parceiros

### Exemplo de Query (Produção)
```sql
SELECT
    c.partner_id,
    c._id as claim_id,
    c.stage,
    c.ai_enabled,
    c.last_contact
FROM silver_mongo_legal_core_production.claims c
INNER JOIN ftran_google_sheets.partner p ON p.partner_id = c.partner_id
WHERE c.status = 'ACTIVE'
    AND c.ai_enabled = true
    AND c.last_contact >= CURRENT_TIMESTAMP - INTERVAL '7' DAY
    AND c.last_contact <= CURRENT_TIMESTAMP - INTERVAL '2' HOUR
```

## Configuração

### Staging
- **Frequência**: A cada 30 minutos (`cron(*/30 * * * ? *)`)
- **Timeout**: 900 segundos
- **Memória**: 1024 MB
- **Database**: `gold_data_eng_staging`

### Produção
- **Frequência**: A cada 15 minutos (`cron(*/15 * * * ? *)`)
- **Timeout**: 900 segundos
- **Memória**: 1024 MB
- **Database**: `gold_data_eng_production`

## Métricas

O job retorna estatísticas detalhadas:
```json
{
  "total_candidate_claims": 500,
  "validated_claims": 150,
  "eligible_claims": 12,
  "successful_executions": 11,
  "failed_executions": 1,
  "performance": {
    "data_lake_query_time": "2.5s",
    "api_validation_time": "8.2s",
    "total_execution_time": "45.1s"
  }
}
```

## Monitoramento

### Logs
- Logs estruturados em CloudWatch
- Métricas de performance por etapa
- Informações detalhadas por claim processada
- Erros e exceções capturados

### Alertas
- Integração com SNS para falhas críticas
- Alertas para alta taxa de falhas
- Notificações para volume anômalo de claims
- Monitoramento de performance das queries

## Dependências

### APIs Externas
- **LAAS Core API**: Validação de claims e mensagens
- **Step Functions**: Execução do WhatsApp worker
- **LaunchDarkly**: Controle de feature flags

### Serviços AWS
- **Lambda**: Execução do job
- **EventBridge**: Agendamento via cron
- **CloudWatch**: Logs e métricas
- **SNS**: Alertas e notificações
- **Athena**: Consultas ao data lake
- **Glue**: Catálogo de dados

## Desenvolvimento

### Pré-requisitos
- Python 3.10+
- AWS CLI configurado
- CDK instalado
- Acesso ao ambiente staging/produção
- Permissões para Athena e Glue

### Deploy
```bash
# Deploy automático via CDK
cdk deploy lexter-copilot-api-staging
```

### Testes
```bash
# Testes unitários
pytest lexter_copilot/jobs/laas_unanswered_claims_monitoring/

# Teste manual
python -m lexter_copilot.jobs.laas_unanswered_claims_monitoring.lambda_handler

# Teste de query data lake
python -m lexter_copilot.jobs.laas_unanswered_claims_monitoring.data_lake_client
```

## Arquivos de Referência

### Implementação Similar
- `lexter_copilot/agents/whatsapp_internal/laas_abandonment_classification/v1/`
  - Padrão de consultas SQL
  - Integração data lake + API
  - Estrutura de queries por ambiente

### Schemas e APIs
- `lexter_copilot/external_services/laas_core/schemas/claims.py`
- `lexter_copilot/external_services/laas_core/schemas/conversations.py`
- `lexter_copilot/external_services/laas_core/api_client.py`

### Infraestrutura
- `cdk/stacks/jobs_stack.py`
- `lexter_copilot/core/config.py`
- `lexter_copilot/config_files/staging.yml`

## Roadmap

### Versão 1.0 (Atual)
- ✅ Implementação básica com data lake
- ✅ Deploy automático
- ✅ Monitoramento básico

### Versão 1.1 (Próxima)
- 🔄 Otimização de queries SQL
- 🔄 Cache inteligente
- 🔄 Métricas avançadas

### Versão 2.0 (Futuro)
- 📋 Dashboard dedicado
- 📋 Análise preditiva
- 📋 Configuração dinâmica
- 📋 Machine Learning para predição

## Suporte

Para dúvidas ou problemas:
- **Documentação**: Consulte `0_REQUISITOS.md` e `1_IMPLEMENTACAO.md`
- **Logs**: CloudWatch Logs do job
- **Queries**: Athena Query History
- **Monitoramento**: Dashboard de métricas
- **Equipe**: Time de desenvolvimento Lexter
