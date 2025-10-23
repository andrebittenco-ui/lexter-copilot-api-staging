# Daily Conversation Metrics Report - Implementação

## Visão Geral da Arquitetura

O job seguirá o padrão estabelecido pelos jobs existentes no sistema, utilizando uma **arquitetura de dois estágios** para otimizar performance e confiabilidade:

### Estágio 1: Query do Data Lake (Athena)
- **AWS Athena** com **AWS Data Wrangler** para consultas eficientes
- **Filtros iniciais** por data e período para reduzir volume
- **Dataset candidato** com claims que podem ter atividade

### Estágio 2: Validação via API (LAAS Core)
- **Validação em tempo real** com dados precisos
- **Processamento otimizado** apenas do subset filtrado
- **Métricas confiáveis** baseadas em dados atualizados

### Tecnologias Utilizadas
- **Lambda Functions** para execução serverless
- **Step Functions** para orquestração (via jobs stack)
- **EventBridge** para agendamento (cron)
- **AWS Athena** para queries no data lake
- **AWS Data Wrangler** para processamento de dados
- **Docker** para containerização
- **CDK** para infraestrutura como código

## Etapa 1: Configuração e Deploy

### 1.1 Estrutura de Arquivos

```
lexter_copilot/jobs/daily_conversation_metrics/
├── Dockerfile.daily-conversation-metrics
├── lambda_handler.py
├── schemas.py
├── data_lake_queries.py           # NEW: Queries Athena para data lake
├── metrics_processor.py           # UPDATED: Processamento em dois estágios
├── report_generator.py
└── templates/
    └── report_template.html
```

### 1.2 Dockerfile

**Arquivo**: `lexter_copilot/jobs/daily_conversation_metrics/Dockerfile.daily-conversation-metrics`

```dockerfile
FROM amazon/aws-lambda-python:3.10
LABEL maintainer="lucas@lexter.ai"

RUN yes | yum groupinstall 'Development Tools'
RUN yes | yum install git mesa-libGL ffmpeg

ENV PYTHONPATH=./
RUN python -m pip install --upgrade pip

COPY ./requirements_main.txt ./requirements_main.txt
RUN pip install -r ./requirements_main.txt

# Adicionar dependências específicas para data lake e relatórios
RUN pip install jinja2 beautifulsoup4 plotly awswrangler pandas

COPY ./lexter_copilot ./lexter_copilot

CMD ["lexter_copilot.jobs.daily_conversation_metrics.lambda_handler.handler"]
```

### 1.3 Configuração no Jobs Stack

**Arquivo**: `cdk/stacks/jobs_stack.py`

A configuração já está preparada para carregar automaticamente novos jobs através do loop existente:

```python
# O loop já existente carregará o novo job automaticamente
for _, job_config in cfg.jobs.enabled_jobs.items():
    handlers_map[job_config.name] = shared.create_job_lambda(
        self, id_, job_config, unique_id, vpc, subnet, sg, role, environment, stage, ecr_repo
    )
```

### 1.4 Configuração Principal

**Arquivo**: `lexter_copilot/core/config.py`

Adicionar à classe `AppConfigJobs`:

```python
class AppConfigJobs(BaseModel):
    # ... existing jobs ...
    daily_conversation_metrics: Optional[JobConfig] = None

    # O método enabled_jobs já filtrará automaticamente
```

### 1.5 Configuração de Staging

**Arquivo**: `lexter_copilot/config_files/staging.yml`

```yaml
jobs:
  daily_conversation_metrics:
    name: "daily-conversation-metrics"
    output: "DailyConversationMetricsOutput"
    memory_size: 3008  # Mais memória para processamento Athena + relatórios
    timeout: 900      # 15 minutos
    step_function_timeout: 60
    cronjob_expressions:
      - "cron(0 12 * * ? *)"  # 9h Brasília = 12h UTC
    dockerfile_path: "lexter_copilot/jobs/daily_conversation_metrics/Dockerfile.daily-conversation-metrics"
    enabled: true
```

### 1.6 Configuração de Production

**Arquivo**: `lexter_copilot/config_files/production.yml`

```yaml
jobs:
  daily_conversation_metrics:
    name: "daily-conversation-metrics"
    output: "DailyConversationMetricsOutput"
    memory_size: 4096  # Mais memória em produção
    timeout: 900
    step_function_timeout: 60
    cronjob_expressions:
      - "cron(0 12 * * ? *)"  # 9h Brasília = 12h UTC
    dockerfile_path: "lexter_copilot/jobs/daily_conversation_metrics/Dockerfile.daily-conversation-metrics"
    enabled: true
```

## Etapa 2: Integração com Data Lake

### 2.1 Queries Athena para Data Lake

**Arquivo**: `lexter_copilot/jobs/daily_conversation_metrics/data_lake_queries.py`

```python
import awswrangler as wr
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.jobs.daily_conversation_metrics.schemas import DataLakeQueryResult


class DataLakeQueryService:
    """Service for querying data lake via Athena for conversation metrics."""

    def __init__(self, partner_id: str):
        self.partner_id = partner_id
        self.database = self._get_database_name()

    def _get_database_name(self) -> str:
        """Get appropriate database name based on environment."""
        if cfg.STAGE == "production":
            return "gold_data_eng_production"
        else:
            return "gold_data_eng_staging"

    def get_candidate_claims(self, target_date: str) -> List[DataLakeQueryResult]:
        """Get claims that potentially had activity on target date from data lake."""
        logger.info(f"Querying data lake for claims with activity on {target_date}")

        # Convert target date to timestamp range
        start_timestamp, end_timestamp = self._get_timestamp_range(target_date)

        query = f"""
        WITH claim_activity AS (
            SELECT DISTINCT
                c.id as claim_id,
                c.partner_id,
                c.stage,
                c.last_contact,
                c.last_received_message_at,
                c.last_sent_message_at,
                -- Get the most recent activity timestamp
                GREATEST(
                    COALESCE(c.last_contact, 0),
                    COALESCE(c.last_received_message_at, 0),
                    COALESCE(c.last_sent_message_at, 0)
                ) as last_activity_timestamp,
                -- Estimate message count (may be outdated)
                COALESCE(m.message_count, 0) as message_count_estimate
            FROM "lexter_laas_core"."claims" c
            LEFT JOIN (
                SELECT
                    claim_id,
                    COUNT(*) as message_count
                FROM "lexter_laas_core"."messages"
                WHERE created_at >= FROM_UNIXTIME({start_timestamp} / 1000.0)
                    AND created_at <= FROM_UNIXTIME({end_timestamp} / 1000.0)
                GROUP BY claim_id
            ) m ON c.id = m.claim_id
            WHERE c.partner_id = '{self.partner_id}'
                AND c.status = 'ACTIVE'
                AND c.ai_enabled = true
                -- Filter by activity in the target period
                AND (
                    c.last_contact >= {start_timestamp}
                    OR c.last_received_message_at >= {start_timestamp}
                    OR c.last_sent_message_at >= {start_timestamp}
                )
                AND (
                    c.last_contact <= {end_timestamp}
                    OR c.last_received_message_at <= {end_timestamp}
                    OR c.last_sent_message_at <= {end_timestamp}
                )
        )
        SELECT
            claim_id,
            partner_id,
            stage,
            last_activity_timestamp,
            message_count_estimate
        FROM claim_activity
        ORDER BY last_activity_timestamp DESC
        LIMIT 2000  -- Reasonable limit to avoid memory issues
        """

        try:
            df = wr.athena.read_sql_query(
                sql=query,
                database=self.database,
                ctas_approach=False
            )

            logger.info(f"Found {len(df)} candidate claims from data lake")

            # Convert to DataLakeQueryResult objects
            results = []
            for _, row in df.iterrows():
                results.append(DataLakeQueryResult(
                    claim_id=row['claim_id'],
                    partner_id=row['partner_id'],
                    last_activity_timestamp=int(row['last_activity_timestamp']),
                    message_count_estimate=int(row['message_count_estimate']),
                    stage=row.get('stage')
                ))

            return results

        except Exception as e:
            logger.error(f"Error querying data lake: {str(e)}")
            # Fallback to empty list - will be handled by API validation
            return []

    def get_conversation_summary_stats(self, target_date: str) -> Dict:
        """Get summary statistics for the target date from data lake."""
        logger.info(f"Getting summary stats for {target_date}")

        start_timestamp, end_timestamp = self._get_timestamp_range(target_date)

        query = f"""
        WITH daily_stats AS (
            SELECT
                COUNT(DISTINCT c.id) as total_claims,
                COUNT(DISTINCT m.id) as total_messages,
                COUNT(DISTINCT CASE WHEN m.sender = 'AI' THEN m.id END) as ai_messages,
                COUNT(DISTINCT CASE WHEN m.sender = 'APPLICANT' THEN m.id END) as user_messages,
                COUNT(DISTINCT CASE WHEN m.sender = 'USER' THEN m.id END) as lawyer_messages,
                COUNT(DISTINCT CASE WHEN m.type = 'TEXT' THEN m.id END) as text_messages,
                COUNT(DISTINCT CASE WHEN m.type = 'IMAGE' THEN m.id END) as image_messages,
                COUNT(DISTINCT CASE WHEN m.type = 'DOCUMENT' THEN m.id END) as document_messages
            FROM "lexter_laas_core"."claims" c
            LEFT JOIN "lexter_laas_core"."messages" m ON c.id = m.claim_id
            WHERE c.partner_id = '{self.partner_id}'
                AND c.status = 'ACTIVE'
                AND m.created_at >= FROM_UNIXTIME({start_timestamp} / 1000.0)
                AND m.created_at <= FROM_UNIXTIME({end_timestamp} / 1000.0)
        )
        SELECT * FROM daily_stats
        """

        try:
            df = wr.athena.read_sql_query(
                sql=query,
                database=self.database,
                ctas_approach=False
            )

            if df.empty:
                return {}

            return df.iloc[0].to_dict()

        except Exception as e:
            logger.error(f"Error getting summary stats: {str(e)}")
            return {}

    def _get_timestamp_range(self, date_str: str) -> tuple[int, int]:
        """Convert date string to timestamp range in milliseconds."""
        import pytz

        brazil_tz = pytz.timezone('America/Sao_Paulo')
        target_date = datetime.strptime(date_str, '%Y-%m-%d')
        brazil_date = brazil_tz.localize(target_date)

        start_utc = brazil_date.astimezone(pytz.UTC)
        end_utc = start_utc + timedelta(days=1)

        return int(start_utc.timestamp() * 1000), int(end_utc.timestamp() * 1000)
```

### 2.2 Schemas Atualizados

**Arquivo**: `lexter_copilot/jobs/daily_conversation_metrics/schemas.py`

```python
from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel

class MetricsJobInput(BaseModel):
    partner_id: str
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD

class DataLakeQueryResult(BaseModel):
    """Result from data lake query - may be outdated but serves as filter."""
    claim_id: str
    partner_id: str
    last_activity_timestamp: int
    message_count_estimate: int
    stage: Optional[str] = None

class ValidatedClaim(BaseModel):
    """Claim validated via API with real-time data."""
    claim_id: str
    partner_id: str
    stage: str
    total_messages: int
    messages_by_type: Dict[str, int]
    ai_messages: int
    user_messages: int
    lawyer_messages: int
    average_response_time: float
    first_message_time: int
    last_message_time: int
    validation_status: str  # 'validated', 'filtered_out', 'not_found'

class DataLakeStats(BaseModel):
    """Summary statistics from data lake."""
    total_claims: int
    total_messages: int
    ai_messages: int
    user_messages: int
    lawyer_messages: int
    text_messages: int
    image_messages: int
    document_messages: int

class ProcessingStats(BaseModel):
    """Statistics about the processing pipeline."""
    data_lake_candidates: int
    api_validated_claims: int
    filtered_out_claims: int
    not_found_claims: int
    processing_time_data_lake: float
    processing_time_api: float
    processing_time_total: float

class DailyReport(BaseModel):
    date: str
    partner_id: str
    total_active_conversations: int
    total_messages_exchanged: int
    messages_by_type: Dict[str, int]
    average_response_time: float
    conversations_by_stage: Dict[str, int]
    ai_vs_human_messages: Dict[str, int]
    hourly_distribution: Dict[str, int]
    response_time_distribution: Dict[str, int]
    top_active_conversations: List[str]

    # NEW: Processing statistics
    processing_stats: ProcessingStats
    data_lake_stats: Optional[DataLakeStats] = None
```

## Etapa 3: Processamento em Dois Estágios

### 3.1 Processador de Métricas Atualizado

**Arquivo**: `lexter_copilot/jobs/daily_conversation_metrics/metrics_processor.py`

```python
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pytz
from collections import defaultdict, Counter

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.claims import Claim
from lexter_copilot.external_services.laas_core.schemas.conversations import Message
from lexter_copilot.jobs.daily_conversation_metrics.data_lake_queries import DataLakeQueryService
from lexter_copilot.jobs.daily_conversation_metrics.schemas import (
    DataLakeQueryResult, ValidatedClaim, DailyReport, ProcessingStats, DataLakeStats
)


class MetricsProcessor:
    """Processes daily conversation metrics using two-stage approach."""

    def __init__(self, partner_id: str):
        self.partner_id = partner_id
        self.brazil_tz = pytz.timezone("America/Sao_Paulo")
        self.data_lake_service = DataLakeQueryService(partner_id)

    def process_daily_metrics(self, target_date: str) -> DailyReport:
        """Process metrics for a specific date using two-stage approach."""
        logger.info(f"Processing metrics for {target_date} using two-stage approach")

        processing_start_time = time.time()

        # Stage 1: Query data lake for candidate claims
        logger.info("STAGE 1: Querying data lake for candidate claims")
        data_lake_start_time = time.time()

        candidate_claims = self.data_lake_service.get_candidate_claims(target_date)
        data_lake_stats = self.data_lake_service.get_conversation_summary_stats(target_date)

        data_lake_time = time.time() - data_lake_start_time
        logger.info(f"Data lake query completed in {data_lake_time:.2f}s - Found {len(candidate_claims)} candidates")

        # Stage 2: Validate candidates via API
        logger.info("STAGE 2: Validating candidates via API")
        api_start_time = time.time()

        validated_claims = self._validate_claims_via_api(candidate_claims, target_date)

        api_time = time.time() - api_start_time
        total_time = time.time() - processing_start_time

        logger.info(f"API validation completed in {api_time:.2f}s - {len(validated_claims)} valid claims")

        # Generate processing statistics
        processing_stats = ProcessingStats(
            data_lake_candidates=len(candidate_claims),
            api_validated_claims=len([c for c in validated_claims if c.validation_status == 'validated']),
            filtered_out_claims=len([c for c in validated_claims if c.validation_status == 'filtered_out']),
            not_found_claims=len([c for c in validated_claims if c.validation_status == 'not_found']),
            processing_time_data_lake=data_lake_time,
            processing_time_api=api_time,
            processing_time_total=total_time
        )

        # Generate consolidated report
        daily_report = self._generate_daily_report(target_date, validated_claims, processing_stats)

        if data_lake_stats:
            daily_report.data_lake_stats = DataLakeStats(**data_lake_stats)

        return daily_report

    def _validate_claims_via_api(self, candidates: List[DataLakeQueryResult], target_date: str) -> List[ValidatedClaim]:
        """Validate candidate claims via API and get real-time data."""
        logger.info(f"Validating {len(candidates)} candidates via API")

        start_timestamp, end_timestamp = self._get_timestamp_range(target_date)
        validated_claims = []

        # Process in batches to avoid memory issues
        batch_size = 50
        for i in range(0, len(candidates), batch_size):
            batch = candidates[i:i+batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}/{(len(candidates)-1)//batch_size + 1}")

            for candidate in batch:
                try:
                    # Get claim via API
                    claim = laas_client.get_claim(candidate.claim_id)

                    # Validate if claim had activity in the target period
                    if not self._has_activity_in_period(claim, start_timestamp, end_timestamp):
                        validated_claims.append(ValidatedClaim(
                            claim_id=candidate.claim_id,
                            partner_id=candidate.partner_id,
                            stage=claim.stage,
                            total_messages=0,
                            messages_by_type={},
                            ai_messages=0,
                            user_messages=0,
                            lawyer_messages=0,
                            average_response_time=0,
                            first_message_time=0,
                            last_message_time=0,
                            validation_status='filtered_out'
                        ))
                        continue

                    # Get messages for the period
                    messages = self._get_messages_in_period(claim.id, start_timestamp, end_timestamp)

                    if not messages:
                        validated_claims.append(ValidatedClaim(
                            claim_id=candidate.claim_id,
                            partner_id=candidate.partner_id,
                            stage=claim.stage,
                            total_messages=0,
                            messages_by_type={},
                            ai_messages=0,
                            user_messages=0,
                            lawyer_messages=0,
                            average_response_time=0,
                            first_message_time=0,
                            last_message_time=0,
                            validation_status='filtered_out'
                        ))
                        continue

                    # Calculate metrics for this claim
                    metrics = self._calculate_claim_metrics(claim, messages)
                    metrics.validation_status = 'validated'
                    validated_claims.append(metrics)

                except Exception as e:
                    logger.error(f"Error validating claim {candidate.claim_id}: {str(e)}")
                    validated_claims.append(ValidatedClaim(
                        claim_id=candidate.claim_id,
                        partner_id=candidate.partner_id,
                        stage=candidate.stage or 'UNKNOWN',
                        total_messages=0,
                        messages_by_type={},
                        ai_messages=0,
                        user_messages=0,
                        lawyer_messages=0,
                        average_response_time=0,
                        first_message_time=0,
                        last_message_time=0,
                        validation_status='not_found'
                    ))

        logger.info(f"Validation completed: {len(validated_claims)} total, "
                   f"{len([c for c in validated_claims if c.validation_status == 'validated'])} validated")

        return validated_claims

    def _has_activity_in_period(self, claim: Claim, start_ts: int, end_ts: int) -> bool:
        """Check if claim had activity in the target period."""
        if not claim.last_message:
            return False

        return start_ts <= claim.last_message.timestamp <= end_ts

    def _get_messages_in_period(self, claim_id: str, start_ts: int, end_ts: int) -> List[Message]:
        """Get messages for a claim in the target period."""
        try:
            # Get all messages for the claim
            all_messages = laas_client.get_all_messages(claim_id, limit="100")

            # Filter by period
            period_messages = [
                msg for msg in all_messages
                if start_ts <= msg.timestamp <= end_ts
            ]

            return period_messages

        except Exception as e:
            logger.error(f"Error getting messages for claim {claim_id}: {str(e)}")
            return []

    def _calculate_claim_metrics(self, claim: Claim, messages: List[Message]) -> ValidatedClaim:
        """Calculate metrics for a specific claim."""
        # Count messages by type
        messages_by_type = Counter(msg.type for msg in messages)

        # Count messages by sender
        ai_messages = sum(1 for msg in messages if msg.sender == "AI")
        user_messages = sum(1 for msg in messages if msg.sender == "APPLICANT")
        lawyer_messages = sum(1 for msg in messages if msg.sender == "USER")

        # Calculate response times
        response_times = self._calculate_response_times(messages)
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0

        # Get time range
        timestamps = [msg.timestamp for msg in messages]
        first_message_time = min(timestamps) if timestamps else 0
        last_message_time = max(timestamps) if timestamps else 0

        return ValidatedClaim(
            claim_id=claim.id,
            partner_id=claim.partner_id,
            stage=claim.stage,
            total_messages=len(messages),
            messages_by_type=dict(messages_by_type),
            ai_messages=ai_messages,
            user_messages=user_messages,
            lawyer_messages=lawyer_messages,
            average_response_time=round(avg_response_time, 2),
            first_message_time=first_message_time,
            last_message_time=last_message_time,
            validation_status='validated'
        )

    def _calculate_response_times(self, messages: List[Message]) -> List[float]:
        """Calculate response times between messages."""
        response_times = []

        for i in range(1, len(messages)):
            prev_msg = messages[i-1]
            curr_msg = messages[i]

            # Calculate response time only between user/assistant
            if (prev_msg.role == "user" and curr_msg.role == "assistant") or \
               (prev_msg.role == "assistant" and curr_msg.role == "user"):

                time_diff = (curr_msg.timestamp - prev_msg.timestamp) / 1000 / 60  # em minutos
                response_times.append(time_diff)

        return response_times

    def _generate_daily_report(self, date: str, validated_claims: List[ValidatedClaim], processing_stats: ProcessingStats) -> DailyReport:
        """Generate consolidated daily report."""
        # Filter only successfully validated claims
        valid_claims = [c for c in validated_claims if c.validation_status == 'validated']

        if not valid_claims:
            return DailyReport(
                date=date,
                partner_id=self.partner_id,
                total_active_conversations=0,
                total_messages_exchanged=0,
                messages_by_type={},
                average_response_time=0,
                conversations_by_stage={},
                ai_vs_human_messages={},
                hourly_distribution={},
                response_time_distribution={},
                top_active_conversations=[],
                processing_stats=processing_stats
            )

        # Consolidate metrics
        total_messages = sum(claim.total_messages for claim in valid_claims)

        # Aggregate message types
        all_message_types = defaultdict(int)
        for claim in valid_claims:
            for msg_type, count in claim.messages_by_type.items():
                all_message_types[msg_type] += count

        # Aggregate by stage
        stages = Counter(claim.stage for claim in valid_claims)

        # Calculate average response time
        response_times = [claim.average_response_time for claim in valid_claims if claim.average_response_time > 0]
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0

        # AI vs Human messages
        total_ai = sum(claim.ai_messages for claim in valid_claims)
        total_user = sum(claim.user_messages for claim in valid_claims)
        total_lawyer = sum(claim.lawyer_messages for claim in valid_claims)

        # Top active conversations
        top_conversations = sorted(
            valid_claims,
            key=lambda x: x.total_messages,
            reverse=True
        )[:10]

        return DailyReport(
            date=date,
            partner_id=self.partner_id,
            total_active_conversations=len(valid_claims),
            total_messages_exchanged=total_messages,
            messages_by_type=dict(all_message_types),
            average_response_time=round(avg_response_time, 2),
            conversations_by_stage=dict(stages),
            ai_vs_human_messages={
                "AI": total_ai,
                "USER": total_user,
                "LAWYER": total_lawyer
            },
            hourly_distribution=self._calculate_hourly_distribution(valid_claims),
            response_time_distribution=self._calculate_response_time_distribution(response_times),
            top_active_conversations=[claim.claim_id for claim in top_conversations],
            processing_stats=processing_stats
        )

    def _calculate_hourly_distribution(self, claims: List[ValidatedClaim]) -> Dict[str, int]:
        """Calculate hourly distribution of messages."""
        # TODO: Implement hourly distribution logic
        return {}

    def _calculate_response_time_distribution(self, response_times: List[float]) -> Dict[str, int]:
        """Calculate response time distribution."""
        if not response_times:
            return {}

        # Categorize response times
        distribution = {
            "0-5min": 0,
            "5-15min": 0,
            "15-30min": 0,
            "30-60min": 0,
            "60min+": 0
        }

        for time in response_times:
            if time <= 5:
                distribution["0-5min"] += 1
            elif time <= 15:
                distribution["5-15min"] += 1
            elif time <= 30:
                distribution["15-30min"] += 1
            elif time <= 60:
                distribution["30-60min"] += 1
            else:
                distribution["60min+"] += 1

        return distribution

    def _get_timestamp_range(self, date_str: str) -> Tuple[int, int]:
        """Convert date string to timestamp range."""
        target_date = datetime.strptime(date_str, '%Y-%m-%d')
        brazil_date = self.brazil_tz.localize(target_date)

        start_utc = brazil_date.astimezone(pytz.UTC)
        end_utc = start_utc + timedelta(days=1)

        return int(start_utc.timestamp() * 1000), int(end_utc.timestamp() * 1000)
```

## Etapa 4: Lambda Handler Atualizado

### 4.1 Lambda Handler

**Arquivo**: `lexter_copilot/jobs/daily_conversation_metrics/lambda_handler.py`

```python
import json
from datetime import datetime, timedelta
from typing import Dict

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.jobs.daily_conversation_metrics.metrics_processor import MetricsProcessor
from lexter_copilot.jobs.daily_conversation_metrics.report_generator import ReportGenerator


def handler(event: Dict, context: Dict) -> Dict:
    """Lambda handler para geração de relatório diário de métricas."""
    logger.info("Iniciando job de métricas diárias de conversas")

    try:
        # Verificar feature flag
        if not get_feature_flag_bool(feature_flags.DAILY_CONVERSATION_METRICS):
            logger.info("Feature flag DAILY_CONVERSATION_METRICS desabilitada")
            return {
                "statusCode": 200,
                "body": json.dumps({"message": "Job desabilitado via feature flag", "feature_flag": feature_flags.DAILY_CONVERSATION_METRICS}),
            }

        # Determinar data alvo
        partner_id = event.get("partner_id") or cfg.DEFAULT_PARTNER_ID
        target_date = event.get("start_date") or _get_yesterday_date()

        logger.info(f"Processando métricas para {target_date} - Partner: {partner_id}")

        # Processar métricas com abordagem de dois estágios
        processor = MetricsProcessor(partner_id)
        daily_report = processor.process_daily_metrics(target_date)

        # Gerar relatório HTML
        generator = ReportGenerator()
        html_content = generator.generate_html_report(daily_report)

        # Enviar para documents pipeline e Slack
        report_url = generator.upload_and_share_report(html_content, daily_report)

        logger.info(f"Relatório gerado com sucesso: {report_url}")

        # Log processing statistics
        stats = daily_report.processing_stats
        logger.info(f"Processing Stats: {stats.data_lake_candidates} candidates -> {stats.api_validated_claims} validated "
                   f"(Data Lake: {stats.processing_time_data_lake:.2f}s, API: {stats.processing_time_api:.2f}s)")

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Relatório diário gerado com sucesso",
                    "date": target_date,
                    "report_url": report_url,
                    "metrics_summary": {
                        "total_conversations": daily_report.total_active_conversations,
                        "total_messages": daily_report.total_messages_exchanged,
                        "average_response_time": daily_report.average_response_time,
                    },
                    "processing_stats": {
                        "data_lake_candidates": stats.data_lake_candidates,
                        "api_validated_claims": stats.api_validated_claims,
                        "processing_time_total": stats.processing_time_total,
                        "efficiency_ratio": round(stats.api_validated_claims / stats.data_lake_candidates, 2) if stats.data_lake_candidates > 0 else 0
                    }
                }
            ),
        }

    except Exception as e:
        logger.error(f"Erro no job de métricas diárias: {str(e)}")
        return {"statusCode": 500, "body": json.dumps({"message": "Falha na geração do relatório", "error": str(e)})}


def _get_yesterday_date() -> str:
    """Retorna a data de ontem no formato YYYY-MM-DD."""
    yesterday = datetime.now() - timedelta(days=1)
    return yesterday.strftime("%Y-%m-%d")


if __name__ == "__main__":
    # Para teste local
    test_event = {"partner_id": cfg.DEFAULT_PARTNER_ID, "start_date": "2025-07-12"}
    result = handler(test_event, {})
    print(json.dumps(result, indent=2))
```

## Etapa 5: Geração de Relatório Atualizada

### 5.1 Template HTML com Estatísticas de Processamento

**Arquivo**: `lexter_copilot/jobs/daily_conversation_metrics/templates/report_template.html`

```html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório Diário - {{ report.date }}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f8f9fa; }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px 20px;
            text-align: center;
        }

        .header h1 { font-size: 2.5em; margin-bottom: 10px; }
        .header h2 { font-size: 1.8em; margin-bottom: 10px; color: #e0e0e0; }

        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }

        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }

        .metric-card {
            background: white;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
            text-align: center;
            transition: transform 0.3s ease;
        }

        .metric-card:hover { transform: translateY(-5px); }

        .metric-value {
            font-size: 3em;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 10px;
        }

        .metric-label {
            color: #666;
            font-size: 1.1em;
            font-weight: 500;
        }

        .processing-stats {
            background: white;
            padding: 30px;
            border-radius: 12px;
            margin: 30px 0;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }

        .processing-stats h3 {
            color: #333;
            margin-bottom: 20px;
            font-size: 1.5em;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
        }

        .stat-item {
            padding: 15px;
            border-left: 4px solid #667eea;
            background: #f8f9fa;
        }

        .stat-value {
            font-size: 1.5em;
            font-weight: bold;
            color: #667eea;
        }

        .stat-label {
            color: #666;
            font-size: 0.9em;
        }

        .chart-container {
            background: white;
            padding: 30px;
            border-radius: 12px;
            margin: 30px 0;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
        }

        .chart-container h3 {
            color: #333;
            margin-bottom: 20px;
            font-size: 1.5em;
        }

        .chart-wrapper {
            position: relative;
            height: 400px;
        }

        .efficiency-badge {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: bold;
            margin-left: 10px;
        }

        .efficiency-high { background: #d4edda; color: #155724; }
        .efficiency-medium { background: #fff3cd; color: #856404; }
        .efficiency-low { background: #f8d7da; color: #721c24; }

        .footer {
            text-align: center;
            color: #666;
            margin-top: 60px;
            padding: 20px;
        }

        @media (max-width: 768px) {
            .header h1 { font-size: 2em; }
            .header h2 { font-size: 1.4em; }
            .metric-value { font-size: 2.5em; }
            .container { padding: 10px; }
        }
    </style>
</head>
<body>
    <div class="header">
        <div class="container">
            <h1>📊 Relatório Diário de Conversas</h1>
            <h2>{{ report.date }}</h2>
            <p>Gerado em: {{ generated_at }}</p>
        </div>
    </div>

    <div class="container">
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-value">{{ report.total_active_conversations }}</div>
                <div class="metric-label">Conversas Ativas</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ report.total_messages_exchanged }}</div>
                <div class="metric-label">Mensagens Trocadas</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ "%.1f"|format(report.average_response_time) }}min</div>
                <div class="metric-label">Tempo Médio de Resposta</div>
            </div>
        </div>

        <div class="processing-stats">
            <h3>📈 Estatísticas de Processamento
                {% set efficiency = (report.processing_stats.api_validated_claims / report.processing_stats.data_lake_candidates) if report.processing_stats.data_lake_candidates > 0 else 0 %}
                {% if efficiency >= 0.4 %}
                    <span class="efficiency-badge efficiency-high">Alta Eficiência ({{ "%.0f"|format(efficiency*100) }}%)</span>
                {% elif efficiency >= 0.2 %}
                    <span class="efficiency-badge efficiency-medium">Média Eficiência ({{ "%.0f"|format(efficiency*100) }}%)</span>
                {% else %}
                    <span class="efficiency-badge efficiency-low">Baixa Eficiência ({{ "%.0f"|format(efficiency*100) }}%)</span>
                {% endif %}
            </h3>
            <div class="stats-grid">
                <div class="stat-item">
                    <div class="stat-value">{{ report.processing_stats.data_lake_candidates }}</div>
                    <div class="stat-label">Candidatos (Data Lake)</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{{ report.processing_stats.api_validated_claims }}</div>
                    <div class="stat-label">Validados (API)</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{{ report.processing_stats.filtered_out_claims }}</div>
                    <div class="stat-label">Filtrados</div>
                </div>
                <div class="stat-item">
                    <div class="stat-value">{{ "%.1f"|format(report.processing_stats.processing_time_total) }}s</div>
                    <div class="stat-label">Tempo Total</div>
                </div>
            </div>
        </div>

        <div class="chart-container">
            <h3>📱 Distribuição por Tipo de Mensagem</h3>
            <div class="chart-wrapper">
                <canvas id="messageTypesChart"></canvas>
            </div>
        </div>

        <div class="chart-container">
            <h3>⚖️ Conversas por Estágio</h3>
            <div class="chart-wrapper">
                <canvas id="stagesChart"></canvas>
            </div>
        </div>

        <div class="chart-container">
            <h3>🤖 Mensagens AI vs Humanas</h3>
            <div class="chart-wrapper">
                <canvas id="aiVsHumanChart"></canvas>
            </div>
        </div>

        {% if report.response_time_distribution %}
        <div class="chart-container">
            <h3>⏱️ Distribuição do Tempo de Resposta</h3>
            <div class="chart-wrapper">
                <canvas id="responseTimeChart"></canvas>
            </div>
        </div>
        {% endif %}
    </div>

    <div class="footer">
        <p>Relatório gerado automaticamente pelo Sistema Lexter</p>
        <p>Data: {{ report.date }} | Partner: {{ report.partner_id }}</p>
        <p>Processamento: {{ report.processing_stats.data_lake_candidates }} candidatos → {{ report.processing_stats.api_validated_claims }} validados</p>
    </div>

    <script>
        // Configuração global dos gráficos
        Chart.defaults.plugins.legend.position = 'bottom';
        Chart.defaults.plugins.legend.labels.padding = 20;

        // Gráfico de tipos de mensagem
        const messageTypesCtx = document.getElementById('messageTypesChart').getContext('2d');
        new Chart(messageTypesCtx, {
            type: 'doughnut',
            data: {
                labels: {{ charts_data.message_types.labels|tojson }},
                datasets: [{
                    data: {{ charts_data.message_types.data|tojson }},
                    backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });

        // Gráfico de estágios
        const stagesCtx = document.getElementById('stagesChart').getContext('2d');
        new Chart(stagesCtx, {
            type: 'bar',
            data: {
                labels: {{ charts_data.stages.labels|tojson }},
                datasets: [{
                    label: 'Conversas',
                    data: {{ charts_data.stages.data|tojson }},
                    backgroundColor: '#667eea',
                    borderColor: '#764ba2',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });

        // Gráfico AI vs Human
        const aiVsHumanCtx = document.getElementById('aiVsHumanChart').getContext('2d');
        new Chart(aiVsHumanCtx, {
            type: 'pie',
            data: {
                labels: {{ charts_data.ai_vs_human.labels|tojson }},
                datasets: [{
                    data: {{ charts_data.ai_vs_human.data|tojson }},
                    backgroundColor: ['#36A2EB', '#FF6384', '#FFCE56']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });

        // Gráfico de tempo de resposta (se disponível)
        {% if report.response_time_distribution %}
        const responseTimeCtx = document.getElementById('responseTimeChart').getContext('2d');
        new Chart(responseTimeCtx, {
            type: 'bar',
            data: {
                labels: {{ charts_data.response_time.labels|tojson }},
                datasets: [{
                    label: 'Mensagens',
                    data: {{ charts_data.response_time.data|tojson }},
                    backgroundColor: '#4BC0C0',
                    borderColor: '#36A2EB',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
        {% endif %}
    </script>
</body>
</html>
```

## Cronograma de Implementação

### Semana 1: Configuração Base
- **Dia 1-2**: Configuração do job (Dockerfile, configs, deploy)
- **Dia 3-4**: Implementação da estrutura base dos módulos
- **Dia 5**: Testes de infraestrutura e configuração

### Semana 2: Data Lake Integration
- **Dia 1-2**: Implementação do `data_lake_queries.py`
- **Dia 3-4**: Desenvolvimento de queries Athena otimizadas
- **Dia 5**: Testes e otimização de performance

### Semana 3: API Validation
- **Dia 1-2**: Implementação da validação via API
- **Dia 3-4**: Desenvolvimento do processamento em dois estágios
- **Dia 5**: Testes de integração e reconciliação

### Semana 4: Relatório e Distribuição
- **Dia 1-2**: Atualização do template com estatísticas
- **Dia 3-4**: Implementação da distribuição via Slack
- **Dia 5**: Testes end-to-end completos

### Semana 5: Produção e Monitoramento
- **Dia 1-2**: Deploy em produção e monitoramento
- **Dia 3-4**: Ajustes de performance e otimizações
- **Dia 5**: Documentação final e handover

## Arquitetura do Sistema

### Diagrama de Arquitetura de Dois Estágios
```mermaid
graph TB
    A[EventBridge Scheduler<br/>Daily at 9h Brasília] --> B[Lambda: Daily Conversation Metrics]
    B --> C[Stage 1: Data Lake Query]
    C --> D[AWS Athena<br/>gold_data_eng_production]
    D --> E[Candidate Claims<br/>~2000 → ~500 filtered]
    E --> F[Stage 2: API Validation]
    F --> G[LAAS Core API<br/>Real-time validation]
    G --> H[Validated Claims<br/>~500 → ~200 active]
    H --> I[Metrics Calculation<br/>Consolidated Report]
    I --> J[ReportGenerator<br/>HTML with Stats]
    J --> K[Documents Pipeline<br/>Upload HTML]
    K --> L[Slack Notification<br/>Report + Stats]

    M[Feature Flags<br/>LaunchDarkly] --> B
    N[AWS Secrets Manager<br/>API Keys] --> B
    O[CloudWatch Logs<br/>Monitoring] --> B

    style C fill:#e1f5fe
    style D fill:#fff3e0
    style F fill:#f3e5f5
    style G fill:#e8f5e8
    style I fill:#fff9c4
    style K fill:#ffebee
    style L fill:#e3f2fd
```

## Considerações Técnicas

### Performance Otimizada
- **Redução de 80-90%** no volume de dados processados via API
- **Queries paralelas** no data lake para múltiplos períodos
- **Cache eficiente** de resultados intermediários
- **Paginação otimizada** em ambos os estágios

### Confiabilidade
- **Dados em tempo real** para métricas críticas
- **Fallback gracioso** para discrepâncias entre data lake e API
- **Validação dupla** de critérios de atividade
- **Tratamento robusto** de erros em ambos os estágios

### Monitoramento Avançado
- **Logs detalhados** de cada etapa do processamento
- **Métricas de performance** separadas para data lake e API
- **Estatísticas de eficiência** do processo de filtragem
- **Alertas específicos** para discrepâncias de dados

### Escalabilidade
- **Processamento eficiente** mesmo com milhares de claims
- **Arquitetura preparada** para crescimento exponencial
- **Otimização automática** baseada em padrões históricos
- **Paralelização** de operações quando possível

## Benefícios da Implementação

### Eficiência Operacional
- **Redução significativa** no tempo de processamento
- **Menos chamadas à API** preserva recursos
- **Filtragem inteligente** reduz dados irrelevantes
- **Processamento direcionado** apenas para dados relevantes

### Qualidade dos Dados
- **Validação dupla** garante precisão
- **Dados em tempo real** para métricas críticas
- **Reconciliação automática** entre fontes
- **Tratamento de discrepâncias** transparente

### Observabilidade
- **Rastreamento completo** do pipeline de dados
- **Métricas de eficiência** para otimização contínua
- **Logs estruturados** para debugging
- **Alertas proativos** para problemas

## Próximos Passos

1. **Aprovação da Arquitetura**: Validar abordagem de dois estágios
2. **Setup do Ambiente**: Configurar branch e ambiente de desenvolvimento
3. **Implementação Iterativa**: Seguir cronograma por semanas
4. **Testes Contínuos**: Validar cada etapa antes de prosseguir
5. **Deploy Gradual**: Staging primeiro, depois produção com monitoramento
