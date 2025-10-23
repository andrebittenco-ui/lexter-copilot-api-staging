# Implementação do Claim Execution Cleanup Job

## Visão Geral
Este documento detalha a implementação técnica do job de cleanup para claim executions, incluindo todos os arquivos necessários, estrutura de código e configurações.

## Arquitetura do Job

### 1. Estrutura de Diretórios
```
lexter_copilot/
├── jobs/
│   └── claim_execution_cleanup/
│       ├── __init__.py
│       ├── lambda_handler.py          # Função principal do job
│       ├── schemas.py                  # Modelos de dados
│       └── Dockerfile.claim-execution-cleanup
├── core/
│   └── config.py                      # Configuração do job
└── config_files/
    ├── staging.yml                    # Config staging
    └── production.yml                 # Config produção
```

### 2. Fluxo de Execução
```mermaid
graph TD
    A[Lambda Handler] --> B[Buscar Execuções PROCESSING]
    B --> C{Existem execuções?}
    C -->|Não| D[Log: Nenhuma execução encontrada]
    C -->|Sim| E[Verificar se estão presas > 2h]
    E --> F{Existem presas?}
    F -->|Não| G[Log: Nenhuma execução presa]
    F -->|Sim| H[Marcar como FAILED]
    H --> I[Enviar alerta Slack]
    I --> J[Retornar resultado]
    D --> J
    G --> J
```

## Etapa 1: Implementação Core

### Arquivo: `lexter_copilot/jobs/claim_execution_cleanup/lambda_handler.py`

```python
import json
from datetime import datetime, timedelta
from typing import Dict, List

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.external_services.sns_alerts import send_error_alert
from lexter_copilot.jobs.claim_execution_cleanup.schemas import (
    CleanupJobResponse,
    CleanupResult,
    CleanupStatus,
    FailedJobResponse,
    SuccessJobResponse,
)
from lexter_copilot.services.claim_execution import crud
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import ClaimExecutionOut

assistant_table = get_assistant_table()


def handler(event: Dict, context: Dict) -> dict:
    """
    Job para detectar e marcar execuções de claims presas como FAILED.

    Args:
        event: Evento do Lambda
        context: Contexto do Lambda

    Returns:
        dict: Resultado do processamento
    """
    logger.info("Starting claim execution cleanup job")

    try:
        # Configurações do job
        max_processing_time_hours = getattr(cfg.jobs.claim_execution_cleanup, 'max_processing_time_hours', 2)
        auto_fail_stuck = getattr(cfg.jobs.claim_execution_cleanup, 'auto_fail_stuck', True)

        # Buscar execuções em PROCESSING
        processing_executions = crud.get_all_claim_executions_by_status(
            table=assistant_table,
            status=ClaimExecutionStatus.PROCESSING
        )

        logger.info(f"Found {len(processing_executions)} PROCESSING executions")

        if not processing_executions:
            result = CleanupResult(
                total_processing=0,
                total_stuck=0,
                total_marked_failed=0,
                status=CleanupStatus.NO_ACTION_NEEDED
            )
            return SuccessJobResponse(
                message="No PROCESSING executions found",
                result=result
            ).model_dump()

        # Identificar execuções presas
        stuck_executions = []
        for execution in processing_executions:
            if _is_execution_stuck(execution, max_processing_time_hours):
                stuck_executions.append(execution)

        logger.info(f"Found {len(stuck_executions)} stuck executions")

        if not stuck_executions:
            result = CleanupResult(
                total_processing=len(processing_executions),
                total_stuck=0,
                total_marked_failed=0,
                status=CleanupStatus.NO_ACTION_NEEDED
            )
            return SuccessJobResponse(
                message="No stuck executions found",
                result=result
            ).model_dump()

        # Marcar execuções presas como FAILED
        marked_failed_count = 0
        if auto_fail_stuck:
            marked_failed_count = _mark_stuck_executions_as_failed(stuck_executions)

        # Enviar alerta Slack
        _send_stuck_execution_alert(stuck_executions, auto_fail_stuck)

        # Preparar resultado
        result = CleanupResult(
            total_processing=len(processing_executions),
            total_stuck=len(stuck_executions),
            total_marked_failed=marked_failed_count,
            status=CleanupStatus.CLEANED if marked_failed_count > 0 else CleanupStatus.ALERTED
        )

        logger.info(f"Cleanup job completed successfully: {result}")

        return SuccessJobResponse(
            message="Claim execution cleanup completed successfully",
            result=result
        ).model_dump()

    except Exception as e:
        error_msg = f"Error in claim execution cleanup job: {str(e)}"
        logger.error(error_msg)
        _send_job_failure_alert(error_msg, event)

        return FailedJobResponse(
            message="Claim execution cleanup job failed",
            error_msg=error_msg
        ).model_dump()


def _is_execution_stuck(execution: ClaimExecutionOut, max_hours: int) -> bool:
    """
    Verifica se uma execução está presa há mais tempo que o permitido.

    Args:
        execution: Execução a ser verificada
        max_hours: Máximo de horas permitidas

    Returns:
        bool: True se estiver presa, False caso contrário
    """
    try:
        execution_time = execution.timestamp

        # Converter para datetime naive para comparação
        if hasattr(execution_time, "tzinfo") and execution_time.tzinfo is not None:
            execution_time = execution_time.replace(tzinfo=None)

        time_diff = datetime.now() - execution_time
        is_stuck = time_diff > timedelta(hours=max_hours)

        if is_stuck:
            hours_stuck = int(time_diff.total_seconds() / 3600)
            logger.warning(f"Stuck execution detected: {execution.execution_id} (stuck for {hours_stuck}h)")

        return is_stuck

    except Exception as e:
        logger.error(f"Error checking if execution is stuck: {str(e)}")
        return False


def _mark_stuck_executions_as_failed(stuck_executions: List[ClaimExecutionOut]) -> int:
    """
    Marca execuções presas como FAILED.

    Args:
        stuck_executions: Lista de execuções presas

    Returns:
        int: Número de execuções marcadas como FAILED
    """
    marked_count = 0
    error_message = "Execution marked as FAILED due to being stuck in PROCESSING status for more than 2 hours"

    try:
        for execution in stuck_executions:
            logger.info(f"Marking stuck execution as FAILED: claim_id={execution.claim_id}, execution_id={execution.execution_id}")

            success = crud.update_claim_execution_status(
                table=assistant_table,
                claim_id=execution.claim_id,
                execution_id=execution.execution_id,
                status=ClaimExecutionStatus.FAILED,
                error=error_message,
            )

            if success:
                marked_count += 1
                logger.info(f"Successfully marked execution as FAILED: {execution.execution_id}")
            else:
                logger.error(f"Failed to mark execution as FAILED: {execution.execution_id}")

        logger.info(f"Successfully marked {marked_count}/{len(stuck_executions)} executions as FAILED")
        return marked_count

    except Exception as e:
        logger.error(f"Error marking stuck executions as FAILED: {str(e)}")
        return marked_count


def _send_stuck_execution_alert(stuck_executions: List[ClaimExecutionOut], auto_fail_enabled: bool = False) -> None:
    """
    Envia alerta Slack sobre execuções presas.

    Args:
        stuck_executions: Lista de execuções presas
        auto_fail_enabled: Se as execuções foram marcadas como FAILED automaticamente
    """
    try:
        # Criar campos para cada execução presa (máximo 10)
        fields = []
        for execution in stuck_executions[:10]:
            execution_time = execution.timestamp

            # Converter para datetime naive para comparação
            if hasattr(execution_time, "tzinfo") and execution_time.tzinfo is not None:
                execution_time = execution_time.replace(tzinfo=None)

            time_diff = datetime.now() - execution_time
            hours_stuck = int(time_diff.total_seconds() / 3600)

            fields.append(
                SlackField(
                    title=f"Claim: {execution.claim_id}",
                    value=f"Execution ID: {execution.execution_id}\nStuck for: {hours_stuck}h",
                    short=True
                )
            )

        # Adicionar campo de resumo se houver mais de 10
        if len(stuck_executions) > 10:
            fields.append(
                SlackField(
                    title="Total Stuck Executions",
                    value=f"{len(stuck_executions)} executions stuck",
                    short=True
                )
            )

        # Adicionar status da ação automática
        if auto_fail_enabled:
            fields.append(
                SlackField(
                    title="🔄 Ação Automática",
                    value="Execuções foram marcadas como FAILED automaticamente",
                    short=False
                )
            )

        # Definir footer
        footer_text = "Verificar logs do Step Function para mais detalhes"
        if auto_fail_enabled:
            footer_text += " • Recuperação automática executada"

        # Criar mensagem Slack
        message = SlackMessage(
            text=f"🚨 {len(stuck_executions)} execuções presas em PROCESSING detectadas",
            attachments=[
                SlackAttachment(
                    color_name="red",
                    fallback=f"🚨 {len(stuck_executions)} execuções presas em PROCESSING detectadas",
                    fields=fields,
                    footer=footer_text,
                )
            ],
        )

        # Enviar mensagem
        success = send_slack_message(message, cfg.external_services.LIA_NEED_TECH_ACTION_SLACK_CHANNEL_NAME)

        if success:
            logger.info("Stuck execution alert sent successfully")
        else:
            logger.error("Failed to send stuck execution alert")

    except Exception as e:
        logger.error(f"Error sending stuck execution alert: {str(e)}")


def _send_job_failure_alert(error_msg: str, event: Dict) -> None:
    """
    Envia alerta de falha do job.

    Args:
        error_msg: Mensagem de erro
        event: Evento do Lambda
    """
    try:
        msg_dict = {
            "message": "Claim Execution Cleanup Job Failed",
            "service": "claim_execution_cleanup_job",
            "error": error_msg,
            "event": json.dumps(event),
        }
        send_error_alert(msg_dict)
        logger.info("Job failure alert sent successfully")

    except Exception as e:
        logger.error(f"Failed to send job failure alert: {str(e)}")


if __name__ == "__main__":
    # Para testes locais
    event = {}
    context = {}
    result = handler(event, context)
    print(json.dumps(result, indent=2))
```

### Arquivo: `lexter_copilot/jobs/claim_execution_cleanup/schemas.py`

```python
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class CleanupStatus(str, Enum):
    """Status do resultado do cleanup"""
    NO_ACTION_NEEDED = "no_action_needed"
    ALERTED = "alerted"
    CLEANED = "cleaned"


class CleanupResult(BaseModel):
    """Resultado do processamento do cleanup"""
    total_processing: int = Field(description="Total de execuções em PROCESSING encontradas")
    total_stuck: int = Field(description="Total de execuções presas detectadas")
    total_marked_failed: int = Field(description="Total de execuções marcadas como FAILED")
    status: CleanupStatus = Field(description="Status do resultado do cleanup")


class JobStatus(str, Enum):
    """Status geral do job"""
    SUCCESS = "success"
    ERROR = "error"


class CleanupJobResponse(BaseModel):
    """Resposta base do job de cleanup"""
    message: str
    result: Optional[CleanupResult] = None


class SuccessJobResponse(CleanupJobResponse):
    """Resposta de sucesso do job"""
    status: JobStatus = JobStatus.SUCCESS


class FailedJobResponse(CleanupJobResponse):
    """Resposta de falha do job"""
    status: JobStatus = JobStatus.ERROR
    error_msg: str
```

### Arquivo: `lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup`

```dockerfile
FROM amazon/aws-lambda-python:3.10
LABEL maintainer="lucas@lexter.ai"

RUN yes | yum groupinstall 'Development Tools'
RUN yes | yum install git mesa-libGL ffmpeg

ENV PYTHONPATH=./
RUN python -m pip install --upgrade pip

COPY ./requirements_main.txt ./requirements_main.txt
RUN pip install -r ./requirements_main.txt

COPY ./lexter_copilot ./lexter_copilot

CMD ["lexter_copilot.jobs.claim_execution_cleanup.lambda_handler.handler"]
```

### Arquivo: `lexter_copilot/jobs/claim_execution_cleanup/__init__.py`

```python
"""
Job para cleanup de execuções de claims presas.

Este job detecta execuções em status PROCESSING há mais de 2 horas
e as marca como FAILED, enviando alertas via Slack para a equipe técnica.
"""
```

## Etapa 2: Alertas e Monitoramento

### Melhorias no `lambda_handler.py`

**Adicionar métricas detalhadas:**
```python
def _log_execution_metrics(result: CleanupResult) -> None:
    """Log métricas detalhadas do job"""
    logger.info(f"Job metrics: {result.model_dump()}")

    if result.total_stuck > 0:
        logger.warning(f"Performance alert: {result.total_stuck} executions were stuck")

    if result.total_marked_failed > 0:
        logger.info(f"Recovery executed: {result.total_marked_failed} executions marked as FAILED")
```

**Adicionar validação de saúde:**
```python
def _validate_system_health() -> bool:
    """Valida se o sistema está saudável para executar o cleanup"""
    try:
        # Verificar se consegue acessar o DynamoDB
        test_executions = crud.get_claim_executions_by_status(
            table=assistant_table,
            status=ClaimExecutionStatus.PROCESSING,
            limit=1
        )
        return True
    except Exception as e:
        logger.error(f"System health check failed: {str(e)}")
        return False
```

## Etapa 3: Configuração e Deploy

### Arquivo: `lexter_copilot/core/config.py`

**Adicionar configuração para o job:**
```python
class ClaimExecutionCleanupJobConfig(JobConfig):
    """Configuração para o job de cleanup de execuções"""
    max_processing_time_hours: int = 2
    auto_fail_stuck: bool = True
    alert_threshold: int = 1  # Enviar alerta se > 1 execução presa
```

**Atualizar `AppConfigJobs`:**
```python
class AppConfigJobs(BaseModel):
    # ... campos existentes ...
    claim_execution_cleanup: Optional[ClaimExecutionCleanupJobConfig] = None
```

### Arquivo: `lexter_copilot/config_files/staging.yml`

```yaml
# Adicionar na seção jobs:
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
  alert_threshold: 1
```

### Arquivo: `lexter_copilot/config_files/production.yml`

```yaml
# Adicionar na seção jobs:
claim_execution_cleanup:
  name: "claim-execution-cleanup"
  output: "ClaimExecutionCleanupOutput"
  memory_size: 1024
  timeout: 300  # 5 minutos
  cronjob_expressions:
    - "cron(*/15 * * * ? *)"  # A cada 15 minutos em produção
  dockerfile_path: "lexter_copilot/jobs/claim_execution_cleanup/Dockerfile.claim-execution-cleanup"
  enabled: true
  max_processing_time_hours: 2
  auto_fail_stuck: true
  alert_threshold: 1
```

## Etapa 4: Testes e Validação

### Testes Unitários

```python
# tests/jobs/claim_execution_cleanup/test_lambda_handler.py
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from lexter_copilot.jobs.claim_execution_cleanup.lambda_handler import (
    handler,
    _is_execution_stuck,
    _mark_stuck_executions_as_failed,
)
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import ClaimExecutionOut


class TestClaimExecutionCleanup:

    def test_is_execution_stuck_true(self):
        """Test que execução há mais de 2h é considerada presa"""
        execution = ClaimExecutionOut(
            claim_id="test-claim",
            execution_id="test-exec",
            status=ClaimExecutionStatus.PROCESSING,
            timestamp=datetime.now() - timedelta(hours=3),
            input=Mock(),
        )

        assert _is_execution_stuck(execution, 2) is True

    def test_is_execution_stuck_false(self):
        """Test que execução há menos de 2h não é considerada presa"""
        execution = ClaimExecutionOut(
            claim_id="test-claim",
            execution_id="test-exec",
            status=ClaimExecutionStatus.PROCESSING,
            timestamp=datetime.now() - timedelta(hours=1),
            input=Mock(),
        )

        assert _is_execution_stuck(execution, 2) is False

    @patch('lexter_copilot.jobs.claim_execution_cleanup.lambda_handler.crud')
    def test_handler_no_processing_executions(self, mock_crud):
        """Test handler quando não há execuções em PROCESSING"""
        mock_crud.get_all_claim_executions_by_status.return_value = []

        result = handler({}, {})

        assert result["status"] == "success"
        assert result["result"]["total_processing"] == 0
        assert result["result"]["status"] == "no_action_needed"
```

### Validação em Staging

1. **Deploy em staging**
2. **Monitorar logs** por 24h
3. **Verificar alertas** Slack
4. **Validar métricas** de performance
5. **Testar recuperação** de execuções presas

### Monitoramento em Produção

1. **Métricas CloudWatch**:
   - Execuções por minuto
   - Tempo de execução
   - Erros e alertas

2. **Alertas personalizados**:
   - > 5 execuções presas por vez
   - Job falhando consecutivamente
   - Tempo de execução > 2 minutos

## Considerações de Performance

### Otimizações DynamoDB
- Usar `limit` nas queries para evitar timeout
- Implementar paginação se necessário
- Monitorar RCU/WCU usage

### Otimizações Lambda
- Memory size: 1024 MB (balanceamento custo x performance)
- Timeout: 5 minutos (suficiente para processar 1000+ execuções)
- Retry: 3 tentativas com backoff exponencial

### Monitoramento
- Logs estruturados para facilitar debugging
- Métricas customizadas no CloudWatch
- Alertas proativos baseados em thresholds

## Deployment

### Comandos para Deploy

```bash
# 1. Build da imagem
make build-job JOB_NAME=claim-execution-cleanup

# 2. Deploy staging
make deploy-staging

# 3. Deploy produção (após validação)
make deploy-production
```

### Checklist de Deploy

- [ ] Código revisado e testado
- [ ] Configurações validadas em staging
- [ ] Alertas Slack funcionando
- [ ] Métricas CloudWatch configuradas
- [ ] Documentação atualizada
- [ ] Rollback plan preparado
