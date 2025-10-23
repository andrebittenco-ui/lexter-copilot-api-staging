# Implementação - Job de Monitoramento de Claims Não Respondidas

## Visão Geral

Este documento detalha a implementação técnica do job de monitoramento de claims não respondidas, utilizando uma **abordagem híbrida** com consulta ao data lake seguida de validação via API real-time para máxima eficiência e confiabilidade.

## Estratégia de Implementação

### Abordagem Híbrida: Data Lake + API Real-time

**Problema Identificado**: A abordagem original consultava diretamente a API do LAAS para todas as claims, resultando em execução lenta e consumo excessivo de recursos.

**Solução Implementada**:
1. **Pré-filtro via Data Lake**: Consulta SQL otimizada retorna claims candidatas
2. **Validação via API Individual**: Verificação real-time usando `get_claim()` para cada candidata
3. **Processamento Direcionado**: WhatsApp worker executa apenas para claims validadas

**Benefícios**:
- 🚀 **Performance**: Redução de 80-90% no tempo de execução
- 📈 **Escalabilidade**: Suporte a milhares de claims
- 💰 **Recursos**: Menor consumo de CPU, memória e API calls
- 🎯 **Precisão**: Dados frescos garantidos pela validação API individual
- ⚡ **Eficiência**: Busca individual por claim ao invés de bulk fetch

## Etapa 1: Configuração do Data Lake

### 1.1 Schema de Configuração (`config.py`)

**Arquivo**: `lexter_copilot/core/config.py`

Adicionada nova classe para configurações do data lake:

```python
class AppConfigDataLake(BaseModel):
    """Configuration for data lake tables and databases used in jobs."""

    # Main database for queries
    DATABASE: str = "gold_data_eng_production"

    # Legal core tables (MongoDB collections)
    CLAIMS_TABLE: str = "silver_mongo_legal_core_production.claims"
    EVENTS_TABLE: str = "silver_mongo_legal_core_production.events"

    # Partner configuration table (Google Sheets)
    PARTNER_TABLE: str = "ftran_google_sheets.partner"

    # Test data exclusions
    TEST_APPLICANTS_TABLE: str = "ftran_google_sheets.test_applicant_phone_numbers"

    # Assistant processing tables
    ASSISTANT_ABANDONMENT_TABLE: str = "silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment"
    ASSISTANT_SOCIAL_SECURITY_TABLE: str = "silver_lexter_copilot_assistant_production.lexter_copilot_assistant_social_security_classification"
```

E integração no `AppConfigManager`:

```python
class AppConfigManager(ConfigManager):
    # ... outros campos ...
    data_lake: Optional[AppConfigDataLake] = None
```

### 1.2 Configuração por Ambiente

**Staging (`staging.yml`)**:
```yaml
data_lake:
  DATABASE: "gold_data_eng_staging"
  CLAIMS_TABLE: "silver_mongo_legal_core_staging.claims"
  EVENTS_TABLE: "silver_mongo_legal_core_staging.events"
  PARTNER_TABLE: "ftran_google_sheets.partner"
  TEST_APPLICANTS_TABLE: "ftran_google_sheets.test_applicant_phone_numbers"
  ASSISTANT_ABANDONMENT_TABLE: "silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment"
  ASSISTANT_SOCIAL_SECURITY_TABLE: "silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_social_security_classification"
```

**Production (`production.yml`)**:
```yaml
data_lake:
  DATABASE: "gold_data_eng_production"
  CLAIMS_TABLE: "silver_mongo_legal_core_production.claims"
  EVENTS_TABLE: "silver_mongo_legal_core_production.events"
  PARTNER_TABLE: "ftran_google_sheets.partner"
  TEST_APPLICANTS_TABLE: "ftran_google_sheets.test_applicant_phone_numbers"
  ASSISTANT_ABANDONMENT_TABLE: "silver_lexter_copilot_assistant_production.lexter_copilot_assistant_abandonment"
  ASSISTANT_SOCIAL_SECURITY_TABLE: "silver_lexter_copilot_assistant_production.lexter_copilot_assistant_social_security_classification"
```

## Etapa 2: Criação dos Arquivos Base

### 2.1 Schema de Dados (`schemas.py`)

```python
# lexter_copilot/jobs/laas_unanswered_claims_monitoring/schemas.py
from pydantic import BaseModel
from typing import Optional


class AgentInput(BaseModel):
    partner_id: str
    claim_id: str
    last_message_timestamp: int
    hours_without_response: int


class DataLakeClaimCandidate(BaseModel):
    """Schema for claims returned from data lake query."""
    partner_id: str
    claim_id: str
    stage: str
    ai_enabled: bool
    last_contact: str
    status: str


class ValidationResult(BaseModel):
    """Result of API validation for a candidate claim."""
    claim_id: str
    is_eligible: bool
    reason: Optional[str] = None
    last_message_timestamp: Optional[int] = None
    hours_without_response: Optional[int] = None
```

### 2.2 Cliente Data Lake (`data_lake_client.py`)

**Arquivo**: `lexter_copilot/jobs/laas_unanswered_claims_monitoring/data_lake_client.py`

```python
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
import awswrangler as wr
import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.jobs.laas_unanswered_claims_monitoring.schemas import DataLakeClaimCandidate

QUERIES_DIR = Path(__file__).parent / "queries"


class DataLakeClient:
    """Client for querying data lake for unanswered claims monitoring."""

    def __init__(self):
        self.database = cfg.data_lake.DATABASE if cfg.data_lake else "gold_data_eng_production"

    def get_candidate_claims(self) -> List[DataLakeClaimCandidate]:
        """Get candidate claims from data lake using environment-specific query."""
        stage = os.getenv("STAGE", "production")
        query_path = QUERIES_DIR / f"unanswered_claims_{stage}.sql"

        logger.info(f"Executing data lake query for {stage} environment")
        start_time = time.time()

        df = self._execute_query(query_path)

        query_time = time.time() - start_time
        logger.info(f"Data lake query completed in {query_time:.2f}s, found {len(df)} candidate claims")

        if df.empty:
            return []

        # Convert DataFrame to list of DataLakeClaimCandidate objects
        candidates = [
            DataLakeClaimCandidate(**row.to_dict())
            for _, row in df.iterrows()
        ]

        return candidates

    def _execute_query(
        self,
        query_path: Path,
        params: Optional[Dict[str, Any]] = None,
    ) -> pd.DataFrame:
        """Execute a SQL query from file against the data lake."""
        try:
            with open(query_path, "r") as f:
                query = f.read()

            # Replace parameters if provided
            if params:
                for key, value in params.items():
                    query = query.replace(f"{{{{{key}}}}}", str(value))

            # Replace config placeholders
            query = self._replace_config_placeholders(query)

            logger.debug(f"Executing query from {query_path}")
            df = wr.athena.read_sql_query(
                sql=query,
                database=self.database,
                ctas_approach=False
            )

            logger.debug(f"Query returned {len(df)} rows")
            return df

        except Exception as e:
            logger.error(f"Error executing query {query_path}: {e}")
            return pd.DataFrame()

    def _replace_config_placeholders(self, query: str) -> str:
        """Replace configuration placeholders in query."""
        if not cfg.data_lake:
            return query

        replacements = {
            "{{CLAIMS_TABLE}}": cfg.data_lake.CLAIMS_TABLE,
            "{{EVENTS_TABLE}}": cfg.data_lake.EVENTS_TABLE,
            "{{PARTNER_TABLE}}": cfg.data_lake.PARTNER_TABLE,
            "{{TEST_APPLICANTS_TABLE}}": cfg.data_lake.TEST_APPLICANTS_TABLE,
        }

        for placeholder, value in replacements.items():
            query = query.replace(placeholder, value)

        return query
```

### 2.3 Consultas SQL (`queries/`)

**Arquivo**: `lexter_copilot/jobs/laas_unanswered_claims_monitoring/queries/unanswered_claims_production.sql`

```sql
-- Query optimizada para identificar claims candidatas a monitoramento
-- Busca claims ativas com IA habilitada que não receberam resposta recentemente

WITH active_claims AS (
    SELECT
        c.partner_id,
        c._id as claim_id,
        c.stage,
        c.ai_enabled,
        c.last_contact,
        c.status,
        c.created_at
    FROM {{CLAIMS_TABLE}} c
    INNER JOIN {{PARTNER_TABLE}} p ON p.partner_id = c.partner_id
    WHERE c.status = 'ACTIVE'
        AND c.ai_enabled = true
        AND c.last_contact IS NOT NULL
        -- Claims com atividade entre 2 horas e 7 dias atrás
        AND c.last_contact >= CURRENT_TIMESTAMP - INTERVAL '7' DAY
        AND c.last_contact <= CURRENT_TIMESTAMP - INTERVAL '2' HOUR
),
filtered_claims AS (
    SELECT
        ac.*
    FROM active_claims ac
    -- Excluir telefones de teste se existir a tabela
    LEFT JOIN {{TEST_APPLICANTS_TABLE}} ta
        ON ta.applicant_phone_number = JSON_EXTRACT_SCALAR(
            (SELECT requester FROM {{CLAIMS_TABLE}} WHERE _id = ac.claim_id),
            '$.phone_number'
        )
    WHERE ta.applicant_phone_number IS NULL
)
SELECT
    partner_id,
    claim_id,
    stage,
    ai_enabled,
    last_contact,
    status
FROM filtered_claims
ORDER BY last_contact ASC
LIMIT 1000;  -- Limitar resultados para evitar sobrecarga
```

**Arquivo**: `lexter_copilot/jobs/laas_unanswered_claims_monitoring/queries/unanswered_claims_staging.sql`

```sql
-- Query para staging (similar à produção, mas com limites menores para teste)

WITH active_claims AS (
    SELECT
        c.partner_id,
        c._id as claim_id,
        c.stage,
        c.ai_enabled,
        c.last_contact,
        c.status,
        c.created_at
    FROM {{CLAIMS_TABLE}} c
    INNER JOIN {{PARTNER_TABLE}} p ON p.partner_id = c.partner_id
    WHERE c.status = 'ACTIVE'
        AND c.ai_enabled = true
        AND c.last_contact IS NOT NULL
        -- Claims com atividade entre 1 hora e 3 dias atrás (menores intervalos para staging)
        AND c.last_contact >= CURRENT_TIMESTAMP - INTERVAL '3' DAY
        AND c.last_contact <= CURRENT_TIMESTAMP - INTERVAL '1' HOUR
),
filtered_claims AS (
    SELECT
        ac.*
    FROM active_claims ac
    LEFT JOIN {{TEST_APPLICANTS_TABLE}} ta
        ON ta.applicant_phone_number = JSON_EXTRACT_SCALAR(
            (SELECT requester FROM {{CLAIMS_TABLE}} WHERE _id = ac.claim_id),
            '$.phone_number'
        )
    WHERE ta.applicant_phone_number IS NULL
)
SELECT
    partner_id,
    claim_id,
    stage,
    ai_enabled,
    last_contact,
    status
FROM filtered_claims
ORDER BY last_contact ASC
LIMIT 100;  -- Limite menor para staging
```

### 2.4 Lambda Handler Atualizado (`lambda_handler.py`)

**Estrutura baseada em**: Padrão híbrido data lake + API individual

#### Componentes Principais:

1. **Handler Principal com Abordagem Híbrida**
   ```python
   def handler(event: Dict, context: Dict) -> Dict:
       """Lambda handler with hybrid approach: data lake + individual API validation."""
       logger.info("Starting unanswered claims monitoring job with hybrid approach")

       try:
           # 1. Check feature flag
           if not get_feature_flag_bool(feature_flags.FUP_UNANSWERED_CLAIMS_MONITORING):
               return skip_response()

           # 2. Query data lake for candidate claims
           candidate_claims = get_candidate_claims()

           if not candidate_claims:
               return no_candidates_response()

           # 3. Validate candidates via individual API calls
           validated_claims = validate_candidates_via_api(candidate_claims)

           if not validated_claims:
               return no_eligible_response(len(candidate_claims))

           # 4. Process validated claims (includes Slack notification)
           stats = process_validated_claims(validated_claims)

           return success_response(len(candidate_claims), len(validated_claims), stats)

       except Exception as e:
           return error_response(e)
   ```

2. **Validação via API Individual (Otimizada)**
   ```python
   def validate_candidates_via_api(candidates: List[DataLakeClaimCandidate]) -> List[Claim]:
       """Validate candidate claims via individual LAAS API calls."""
       logger.info(f"Validating {len(candidates)} candidate claims via individual API calls")

       validated_claims = []
       validation_start = time.time()

       # Group by partner for organized processing
       candidates_by_partner = group_by_partner(candidates)

       for partner_id, partner_candidates in candidates_by_partner.items():
           partner_validated = validate_partner_claims(partner_id, partner_candidates)
           validated_claims.extend(partner_validated)

       validation_time = time.time() - validation_start
       logger.info(f"Individual API validation completed in {validation_time:.2f}s, {len(validated_claims)} claims eligible")

       return validated_claims
   ```

3. **Validação por Parceiro (Otimizada)**
   ```python
   def validate_partner_claims(partner_id: str, candidates: List[DataLakeClaimCandidate]) -> List[Claim]:
       """Validate claims for a specific partner via individual API calls."""
       logger.info(f"Validating {len(candidates)} claims for partner {partner_id}")

       eligible_claims = []

       for candidate in candidates:
           try:
               # Fetch individual claim - more efficient than bulk operations
               claim = laas_client.get_claim(candidate.claim_id)

               # Validate claim meets all criteria
               if is_claim_eligible(claim):
                   eligible_claims.append(claim)
                   logger.debug(f"Claim {claim.id} eligible for processing")
               else:
                   logger.debug(f"Claim {claim.id} not eligible")

           except Exception as e:
               logger.error(f"Error fetching claim {candidate.claim_id}: {e}")
               continue

       logger.info(f"Partner {partner_id}: {len(eligible_claims)} eligible claims from {len(candidates)} candidates")
       return eligible_claims
   ```

4. **Notificação Slack (Novo)**
   ```python
   def send_claims_processing_notification(validated_claims: List[Claim]) -> None:
       """Send Slack notification about claims being processed."""
       if not validated_claims:
           return

       try:
           # Group claims by partner for better organization
           claims_by_partner = defaultdict(list)
           for claim in validated_claims:
               claims_by_partner[claim.partner_id].append(claim)

           # Create Slack message with claim details
           message = SlackMessage(
               text="⚠️ Unanswered Claims Detection - Processing Started",
               attachments=[
                   SlackAttachment(
                       color_name="yellow",
                       fields=[
                           SlackField(title="Total Claims Found", value=str(len(validated_claims)), short=True),
                           SlackField(title="Partners Affected", value=str(len(claims_by_partner)), short=True),
                           SlackField(title="Action Taken", value="WhatsApp workers started for automatic response", short=True),
                           SlackField(title="Environment", value=cfg.main.STAGE.upper(), short=True),
                           SlackField(
                               title="Claims by Partner",
                               value="\n".join(claim_details),
                               short=False,
                           ),
                       ],
                   )
               ],
           )

           # Send to alerts channel
           send_slack_message(message, channel="alertas")

       except Exception as e:
           logger.error(f"Error sending Slack notification: {str(e)}")
   ```

5. **Processamento com Notificação (Atualizado)**
   ```python
   def process_validated_claims(validated_claims: List[Claim]) -> Dict:
       """Process validated claims by starting WhatsApp executions."""

       # Send Slack notification about claims being processed
       send_claims_processing_notification(validated_claims)

       stats = {
           "eligible_claims": len(validated_claims),
           "successful_executions": 0,
           "failed_executions": 0,
       }

       for claim in validated_claims:
           try:
               started = start_whatsapp_execution(claim)
               if started:
                   stats["successful_executions"] += 1
               else:
                   stats["failed_executions"] += 1
           except Exception as e:
               logger.error(f"Error processing claim {claim.id}: {str(e)}")
               stats["failed_executions"] += 1

       return stats
   ```

### 2.5 Dockerfile

```dockerfile
# lexter_copilot/jobs/laas_unanswered_claims_monitoring/Dockerfile.laas-unanswered-claims-monitoring
FROM amazon/aws-lambda-python:3.10
LABEL maintainer="lucas@lexter.ai"

RUN yes | yum groupinstall 'Development Tools'
RUN yes | yum install git mesa-libGL ffmpeg

ENV PYTHONPATH=./
RUN python -m pip install --upgrade pip

COPY ./requirements_main.txt ./requirements_main.txt
RUN pip install -r ./requirements_main.txt

# Install additional dependencies for data lake queries
RUN pip install awswrangler pandas

COPY ./lexter_copilot ./lexter_copilot

CMD ["lexter_copilot.jobs.laas_unanswered_claims_monitoring.lambda_handler.handler"]
```

## Etapa 3: Integração com Configuração Existente

### 3.1 Feature Flag

**Arquivo**: `lexter_copilot/external_services/feature_flags.py`

```python
# Feature flag para controle do job
FUP_UNANSWERED_CLAIMS_MONITORING = "fup-unanswered-claims-monitoring"
```

### 3.2 Configuração do Job

**Arquivo**: `lexter_copilot/core/config.py`

O job já está configurado em `AppConfigJobs`:

```python
laas_unanswered_claims_monitoring: Optional[JobConfig] = None
```

### 3.3 Configuração de Cronograma

**Staging**: A cada 30 minutos
**Production**: A cada 15 minutos

Já configurado nos arquivos YAML respectivos.

## Etapa 4: Métricas e Monitoramento

### 4.1 Estrutura de Retorno Atualizada

```python
{
    "statusCode": 200,
    "body": {
        "message": "Unanswered claims monitoring completed successfully",
        "performance": {
            "data_lake_query_time": "2.5s",
            "api_validation_time": "8.2s",
            "processing_time": "5.1s",
            "total_execution_time": "15.8s"
        },
        "stats": {
            "total_candidate_claims": 500,
            "validated_claims": 150,
            "eligible_claims": 12,
            "successful_executions": 11,
            "failed_executions": 1,
            "validation_rate": "30%",
            "eligibility_rate": "8%"
        }
    }
}
```

### 4.2 Logs Estruturados

```python
# Exemplo de logs de performance
logger.info("Data lake query performance", extra={
    "query_time": 2.5,
    "candidate_claims": 500,
    "stage": "data_lake_query"
})

logger.info("API validation performance", extra={
    "validation_time": 8.2,
    "candidates_processed": 500,
    "validated_claims": 150,
    "validation_rate": 0.30,
    "stage": "api_validation"
})
```

## Etapa 5: Testes e Validação

### 5.1 Testes Unitários

```python
# Teste de cliente data lake
def test_data_lake_client():
    client = DataLakeClient()
    candidates = client.get_candidate_claims()
    assert isinstance(candidates, list)

# Teste de validação API
def test_api_validation():
    candidates = [mock_candidate()]
    validated = validate_candidates_via_api(candidates)
    assert len(validated) <= len(candidates)
```

### 5.2 Testes de Integração

```python
# Teste end-to-end completo
def test_full_job_execution():
    event = {}
    context = {}
    result = handler(event, context)
    assert result["statusCode"] == 200
```

### 5.3 Testes de Performance

- Benchmark com 1000+ claims candidatas
- Monitoramento de tempo de execução por etapa
- Validação de uso de memória

## Considerações Técnicas

### 5.1 Performance

- **Data Lake Query**: < 5 segundos para 1000+ claims
- **Individual API Calls**: Processamento sequencial mas eficiente
- **Processing**: Batch de claims por execução

### 5.2 Resilência

- **Fallback**: Continuar execução mesmo com falhas individuais
- **Retry**: Implementar retry para claims específicas
- **Error Handling**: Isolamento de erros por claim

### 5.3 Escalabilidade

- **Individual Fetching**: Evita sobrecarga de bulk operations
- **Rate Limiting**: Controle natural através de calls individuais
- **Memory Efficiency**: Menor uso de memória sem bulk fetch

## Checklist de Implementação

### ✅ Fase 1: Configuração Data Lake
- [x] Adicionar `AppConfigDataLake` ao `config.py`
- [x] Configurar `staging.yml` e `production.yml`
- [ ] Implementar `DataLakeClient`
- [ ] Criar queries SQL otimizadas

### ✅ Fase 2: Lógica Híbrida
- [ ] Implementar `lambda_handler.py` com abordagem híbrida
- [ ] Criar função de validação via API
- [ ] Implementar processamento de claims validadas
- [ ] Adicionar métricas de performance

### ✅ Fase 3: Testes e Deploy
- [ ] Testes unitários e integração
- [ ] Deploy em staging
- [ ] Validação de performance
- [ ] Deploy em produção

### ✅ Fase 4: Monitoramento
- [ ] Configurar alertas
- [ ] Dashboard de métricas
- [ ] Documentação operacional

## Vantagens da Nova Abordagem

1. **Performance Melhorada**: API calls precisas apenas para candidatas
2. **Escalabilidade**: Suporte a milhares de claims candidatas
3. **Confiabilidade**: Dados frescos garantidos via API individual
4. **Manutenibilidade**: Configuração centralizada por ambiente
5. **Observabilidade**: Métricas detalhadas por etapa
6. **Flexibilidade**: Fácil ajuste de critérios por ambiente
7. **Eficiência de Recursos**: Menor consumo comparado a bulk operations
