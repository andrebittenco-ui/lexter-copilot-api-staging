# Job de Monitoramento de Claims Não Respondidas (LAAS)

## Objetivo

Criar um job automatizado que identifica claims que requerem atenção por não terem recebido resposta do agente nas últimas 2 horas, apesar de terem mensagens pendentes do requerente (APPLICANT).

## Contexto

### Problema
- Claims com IA habilitada podem não receber resposta automática por falhas técnicas ou limitações do sistema
- Requerentes ficam sem resposta, impactando a experiência do usuário
- Consultar diretamente a API do LAAS para todas as claims é lento e consome recursos desnecessariamente
- Operações bulk de API podem ser custosas e ineficientes
- Não há monitoramento proativo para identificar essas situações

### Solução Proposta
Job que executa periodicamente com abordagem híbrida:
1. **Pré-filtro via Data Lake**: Consulta SQL otimizada para identificar claims candidatas
2. **Validação via API Individual**: Verificação usando `get_claim()` apenas para claims pré-selecionadas
3. **Processamento**: Executa WhatsApp worker para claims validadas

## Esquema/Estrutura

### Abordagem Híbrida: Data Lake + API Individual

```python
# Fluxo do Job
1. Query Data Lake -> Claims candidatas (fast, bulk)
2. Validate via Individual API -> Claims reais (targeted, efficient)
3. Process Claims -> WhatsApp worker (targeted)
```

### Estrutura de Validação API

```python
# Validação individual por claim
for candidate in candidates:
    try:
        claim = laas_client.get_claim(candidate.claim_id)
        if is_claim_eligible(claim):
            eligible_claims.append(claim)
    except Exception as e:
        logger.error(f"Error fetching claim {candidate.claim_id}: {e}")
        continue
```

### Critérios de Elegibilidade

#### Pré-filtro (Data Lake)
```python
# Critérios para claims candidatas
- claim.status = 'ACTIVE'
- claim.ai_enabled = true
- claim.last_contact between (now - 7 days) and (now - 2 hours)
- partner.active = true
```

#### Validação Final (API Real-time)
```python
# Critérios para claim ser elegível
- claim.ai_enabled = True
- claim.last_message.sender = SenderType.APPLICANT
- claim.last_message.timestamp < (now - 2 hours)
- Não há mensagens de AI/USER após a última mensagem do APPLICANT
```

### Estrutura de Dados
```python
# Schema de input do agente
class AgentInput(BaseModel):
    partner_id: str
    claim_id: str
    last_message_timestamp: int
    hours_without_response: int

# Schema de resultado da consulta data lake
class DataLakeResult(BaseModel):
    partner_id: str
    claim_id: str
    stage: str
    ai_enabled: bool
    last_contact: str
    status: str
```

### Configuração do Job
```yaml
laas_unanswered_claims_monitoring:
  name: "laas-unanswered-claims-monitoring"
  output: "LaasUnansweredClaimsMonitoringOutput"
  memory_size: 1024
  timeout: 900
  cronjob_expressions:
    - "cron(*/30 * * * ? *)"  # A cada 30 minutos
  dockerfile_path: "lexter_copilot/jobs/laas_unanswered_claims_monitoring/Dockerfile.laas-unanswered-claims-monitoring"
  enabled: true
```

## Requisitos Funcionais

### 1. Pré-filtro via Data Lake
- Consultar tabelas do data lake para claims candidatas
- Aplicar filtros básicos (status, ai_enabled, timestamps)
- Filtrar por parceiros ativos
- Suportar diferentes ambientes (staging/production)

### 2. Validação via API Individual
- Para cada claim candidata, buscar dados via `get_claim()`
- Confirmar se última mensagem foi enviada pelo APPLICANT
- Verificar se passaram mais de 2 horas desde a última mensagem
- Confirmar que não há mensagens de resposta do agente
- Isolamento de falhas por claim individual

### 3. Processamento de Claims
- Para cada claim validada, disparar execução do WhatsApp chat worker
- Usar Step Functions para processar cada claim
- Aplicar delay inicial configurável (4 minutos por padrão)
- Registrar métricas de sucesso/falha

### 4. Monitoramento e Logs
- Registrar métricas de performance por etapa
- Contabilizar claims candidatas vs. validadas vs. processadas
- Logs detalhados para debugging
- Alertas em caso de falhas críticas

### 5. Feature Flag
- Controle via LaunchDarkly: `FUP_UNANSWERED_CLAIMS_MONITORING`
- Possibilidade de desabilitar o job sem redeploy

## Requisitos Não-Funcionais

### 2. Performance
- Redução de 80-90% no tempo de execução comparado à abordagem anterior
- Consulta data lake deve executar em < 5 segundos
- Validação API individual mais eficiente que bulk operations

### 2. Escalabilidade
- Suportar até 10.000 claims candidatas por execução
- Processar até 1.000 claims validadas por execução
- Suportar múltiplos parceiros simultaneamente

### 3. Confiabilidade
- Falhas na consulta data lake não devem interromper o job
- Dados do data lake podem estar até 1 hora defasados
- Validação API garante dados frescos

## Casos de Uso

### Caso 1: Claim com Mensagem Pendente (Via API Individual)
```
Cenário: Cliente enviou mensagem há 3 horas, identificada via data lake
1. Data Lake retorna claim_id: "claim_123" como candidata
2. API Individual busca dados: get_claim("claim_123")
3. API confirma: Última mensagem APPLICANT às 14:00 hoje
4. API confirma: Status IA habilitada, sem resposta do agente
5. Ação: Disparar WhatsApp worker para responder
```

### Caso 2: Claim False Positive (Filtrada pela API Individual)
```
Cenário: Data lake indica candidata, mas API mostra resposta recente
1. Data Lake retorna claim_id: "claim_456" como candidata
2. API Individual busca dados: get_claim("claim_456")
3. API valida: Última mensagem AI às 16:00 hoje
4. Ação: Ignorar (não elegível após validação)
```

### Caso 3: Claim com IA Desabilitada (Filtrada pelo Data Lake)
```
Cenário: Claim com IA desabilitada já é filtrada no data lake
1. Data Lake: Não retorna claim_id: "claim_789" (ai_enabled = false)
2. Ação: Ignorar (não candidata)
```

### Caso 4: Volume Alto de Claims (API Individual)
```
Cenário: 5.000 claims candidatas, 200 validadas, 50 processadas
1. Data Lake: Retorna 5.000 claims candidatas em 3 segundos
2. API Individual: Valida 5.000 claims sequencialmente em 25 segundos
3. Processamento: 50 claims elegíveis processadas em 10 segundos
4. Total: 40 segundos vs. 300+ segundos da abordagem anterior
```

## DOs e DON'Ts

### DOs ✅
1. **Usar data lake primeiro**: Sempre consultar data lake para pré-filtro
2. **Validar via API individual**: Usar `get_claim()` para cada candidata
3. **Verificar feature flag**: Sempre validar se o job está habilitado
4. **Logs de performance**: Registrar tempo por etapa (data lake, API individual, processamento)
5. **Usar paginação**: Implementar busca paginada para grandes volumes
6. **Aplicar delay**: Usar delay inicial para evitar conflitos
7. **Queries otimizadas**: Usar índices e filtros eficientes no SQL
8. **Fallback robusto**: Continuar execução mesmo com falhas individuais
9. **Error handling**: Isolar erros por claim individual

### DON'Ts ❌
1. **Não pular data lake**: Nunca consultar API diretamente sem pré-filtro
2. **Não usar bulk operations**: Evitar `get_all_claims()` para validação
3. **Não processar claims com IA desabilitada**: Filtrar no data lake
4. **Não usar hardcoded timeouts**: Configurar timeouts dinamicamente
5. **Não falhar silenciosamente**: Registrar todos os erros
6. **Não sobrecarregar API**: Usar individual calls com controle de fluxo
7. **Não ignorar stages**: Processar todas as claims ativas independente do stage
8. **Não executar sem feature flag**: Pular execução se desabilitada
9. **Não falhar todo job por uma claim**: Isolamento de erros

## Estrutura de Arquivos

### Novos Arquivos Necessários

```
lexter_copilot/jobs/laas_unanswered_claims_monitoring/
├── schemas.py                           # Estruturas de dados
├── lambda_handler.py                    # Lógica principal
├── data_lake_client.py                  # Cliente para consultas data lake
├── queries/                             # Consultas SQL
│   ├── unanswered_claims_staging.sql    # Query para staging
│   └── unanswered_claims_production.sql # Query para produção
└── Dockerfile.laas-unanswered-claims-monitoring
```

### Tabelas Data Lake Utilizadas

```yaml
# Tabelas principais
silver_mongo_legal_core_production:
  - claims              # Dados das claims
  - events              # Histórico de eventos

ftran_google_sheets:
  - partner             # Configurações de parceiros

# Ambiente staging
silver_mongo_legal_core_staging:
  - claims
  - events
```

## Roadmap/Próximos Passos

### Fase 1: Implementação Base
1. Criar estrutura de arquivos do job
2. Implementar cliente data lake
3. Criar queries SQL otimizadas
4. Implementar lógica de validação híbrida
5. Configurar deployment via CDK
6. Testes em staging

### Fase 2: Otimização
1. Otimizar queries SQL com índices
2. Implementar cache inteligente
3. Paralelizar validação API
4. Implementar métricas detalhadas
5. Adicionar alertas via SNS
6. Ajustar frequência de execução

### Fase 3: Monitoramento Avançado
1. Dashboard de métricas
2. Alertas proativos
3. Análise de padrões
4. Otimização de performance
5. Machine learning para predição

### Fase 4: Evolução
1. Predição de abandono
2. Personalização por parceiro
3. Integração com outros sistemas
4. Análise preditiva avançada

## Arquivos de Referência

### Templates e Padrões
- `lexter_copilot/agents/whatsapp_internal/laas_abandonment_classification/v1/`
  - Estrutura de queries SQL
  - Padrão de integração data lake + API
  - Configuração por ambiente
  - Função `_execute_query`

### Schemas e APIs
- `lexter_copilot/external_services/laas_core/schemas/claims.py`
- `lexter_copilot/external_services/laas_core/schemas/conversations.py`
- `lexter_copilot/external_services/laas_core/api_client.py`

### Configuração e Deployment
- `lexter_copilot/core/config.py`
- `lexter_copilot/config_files/staging.yml`
- `lexter_copilot/config_files/production.yml`
- `cdk/stacks/jobs_stack.py`

## Métricas e KPIs

### Métricas de Performance
- `data_lake_query_time`: Tempo para consultar data lake
- `individual_api_validation_time`: Tempo para validar via API individual
- `claims_candidate_ratio`: Candidatas vs. validadas
- `processing_success_rate`: Taxa de sucesso do processamento

### Métricas de Negócio
- `total_candidate_claims`: Claims retornadas pelo data lake
- `validated_claims`: Claims confirmadas via API individual
- `eligible_claims`: Claims que atendem todos os critérios
- `successful_executions`: Execuções bem-sucedidas
- `failed_executions`: Execuções com falha
- `individual_api_failures`: Falhas em calls individuais

### Alertas
- Query data lake > 10 segundos
- Taxa de validação < 10% (muitos false positives)
- Taxa de falha individual > 5%
- Volume de claims > 1000 (anomalia)
- Tempo médio por API individual > 500ms
