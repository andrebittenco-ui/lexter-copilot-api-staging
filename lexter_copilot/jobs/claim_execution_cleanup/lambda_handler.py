import json
from datetime import datetime, timedelta
from typing import Dict, List

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import ClaimExecutionCleanupJobConfig, cfg
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services import urls
from lexter_copilot.external_services.slack.schemas import SlackAttachment, SlackField, SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.external_services.sns_alerts import send_error_alert
from lexter_copilot.jobs.claim_execution_cleanup.schemas import CleanupResult, CleanupStatus, FailedJobResponse, SuccessJobResponse
from lexter_copilot.services.claim_execution import crud
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus
from lexter_copilot.services.claim_execution.schemas import ClaimExecutionOut
from lexter_copilot.simple_utils import flatten_multiline_text

assistant_table = get_assistant_table()
assert cfg.jobs is not None and cfg.jobs.claim_execution_cleanup is not None, "Claim execution cleanup job config is not set"
cleanup_cfg: ClaimExecutionCleanupJobConfig = cfg.jobs.claim_execution_cleanup


def handler(event: Dict, context: Dict) -> dict:
    """
    Job para detectar e marcar execuções de claims presas como FAILED.

    Args:
        event: Evento do Lambda
        context: Contexto do Lambda

    Returns:
        dict: Resultado do processamento
    """
    logger.info(
        f"Starting claim execution cleanup job - Max processing time: {cleanup_cfg.max_processing_time_hours}h, Auto-fail enabled: {cleanup_cfg.auto_fail_stuck}"
    )

    try:
        # Buscar execuções em PROCESSING
        processing_executions = crud.get_all_claim_executions_by_status(table=assistant_table, status=ClaimExecutionStatus.PROCESSING)

        logger.info(f"Found {len(processing_executions)} PROCESSING executions")

        if not processing_executions:
            result = CleanupResult(total_processing=0, total_stuck=0, total_marked_failed=0, status=CleanupStatus.NO_ACTION_NEEDED)
            return SuccessJobResponse(message="No PROCESSING executions found", result=result).model_dump()

        # Identificar execuções presas
        stuck_executions = []
        for execution in processing_executions:
            if _is_execution_stuck(execution, cleanup_cfg.max_processing_time_hours):
                stuck_executions.append(execution)

        logger.info(f"Found {len(stuck_executions)} stuck executions")

        if not stuck_executions:
            result = CleanupResult(
                total_processing=len(processing_executions), total_stuck=0, total_marked_failed=0, status=CleanupStatus.NO_ACTION_NEEDED
            )
            return SuccessJobResponse(message="No stuck executions found", result=result).model_dump()

        # Marcar execuções presas como FAILED
        marked_failed_count = 0
        if cleanup_cfg.auto_fail_stuck:
            marked_failed_count = _mark_stuck_executions_as_failed(stuck_executions)

        # Enviar alerta Slack
        _send_stuck_execution_alert(stuck_executions, cleanup_cfg.auto_fail_stuck)

        # Preparar resultado
        result = CleanupResult(
            total_processing=len(processing_executions),
            total_stuck=len(stuck_executions),
            total_marked_failed=marked_failed_count,
            status=CleanupStatus.CLEANED if marked_failed_count > 0 else CleanupStatus.ALERTED,
        )

        logger.info(f"Cleanup job completed successfully: {result}")

        return SuccessJobResponse(message="Claim execution cleanup completed successfully", result=result).model_dump()

    except Exception as e:
        error_msg = f"Error in claim execution cleanup job: {str(e)}"
        logger.error(f"{error_msg} - Max processing time: {cleanup_cfg.max_processing_time_hours}h, Auto-fail enabled: {cleanup_cfg.auto_fail_stuck}")
        _send_job_failure_alert(error_msg, event)

        return FailedJobResponse(message="Claim execution cleanup job failed", error_msg=error_msg).model_dump()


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
    marked_failed_count = 0
    error_message = "Execution marked as FAILED due to being stuck in PROCESSING status for more than 2 hours"

    try:
        # execution = stuck_executions[0]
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
                marked_failed_count += 1
                logger.info(f"Successfully marked execution as FAILED: {execution.execution_id}")
            else:
                logger.error(f"Failed to mark execution as FAILED: {execution.execution_id}")

        logger.info(f"Successfully marked {marked_failed_count}/{len(stuck_executions)} executions as FAILED")
        return marked_failed_count

    except Exception as e:
        logger.error(f"Error marking stuck executions as FAILED: {str(e)}")
        return marked_failed_count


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
        claim_links = []
        for execution in stuck_executions[:10]:
            execution_time = execution.timestamp

            # Converter para datetime naive para comparação
            if hasattr(execution_time, "tzinfo") and execution_time.tzinfo is not None:
                execution_time = execution_time.replace(tzinfo=None)

            time_diff = datetime.now() - execution_time
            hours_stuck = int(time_diff.total_seconds() / 3600)
            claim_url = urls.claim(execution.claim_id)
            claim_links.append(f"<{claim_url}|{hours_stuck}h>")

        fields.append(SlackField(title="Claims", value=" | ".join(claim_links), short=False))

        # Adicionar campo de resumo se houver mais de 10
        if len(stuck_executions) > 10:
            fields.append(SlackField(title="Total Stuck Executions", value=f"{len(stuck_executions)} executions stuck", short=True))

        # Adicionar status da ação automática
        if auto_fail_enabled:
            fields.append(SlackField(title="🔄 Ação Automática", value="Execuções foram marcadas como FAILED automaticamente", short=False))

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
            logger.info(
                f"Stuck execution alert sent successfully - {len(stuck_executions)} executions affected, auto_fail_enabled: {auto_fail_enabled}"
            )
        else:
            logger.error(f"Failed to send stuck execution alert - {len(stuck_executions)} executions affected")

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
            "error": flatten_multiline_text(error_msg),
            "event": json.dumps(event),
        }
        send_error_alert(msg_dict)
        logger.info(f"Job failure alert sent successfully - Error: {flatten_multiline_text(error_msg)[:100]}...")

    except Exception as e:
        logger.error(f"Failed to send job failure alert: {str(e)}")


if __name__ == "__main__":
    # Para testes locais
    event = {}
    context = {}
    result = handler(event, context)
    print(json.dumps(result, indent=2))
