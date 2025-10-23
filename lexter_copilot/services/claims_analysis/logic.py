"""
Lógica principal do serviço de análise de claims.
"""
import time
from datetime import datetime
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.slack.schemas import SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.pieces.current_date import CurrentDateMemoryPiece
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.services.claims_analysis.agents import claims_analysis_agent
from lexter_copilot.services.claims_analysis.memory import ClaimsAnalysisMemoryPiece
from lexter_copilot.services.claims_analysis.schemas import AnalysisMessage, ClaimsReportResult, ReportType
from lexter_copilot.services.llm_invoke import invoke_llm


def generate_claims_analysis_report(
    partner_id: str,
    report_type: ReportType = ReportType.DAILY_MORNING,
    time_window_hours: int = 24,
    slack_channel: Optional[str] = None,
    engagement_level: float = 0.8,
    send_to_slack: bool = True,
    header_args: Optional[HeaderArgs] = None,
) -> ClaimsReportResult:
    """
    Gera relatório de análise de claims e opcionalmente envia para Slack.

    Args:
        partner_id: ID do parceiro
        report_type: Tipo de relatório a gerar
        time_window_hours: Janela temporal em horas (default: 24)
        slack_channel: Canal Slack específico (opcional)
        engagement_level: Nível de engajamento de 0.0 a 1.0 (default: 0.8)
        send_to_slack: Se deve enviar para Slack (default: True)
        header_args: Header arguments for tracing (optional)

    Returns:
        ClaimsReportResult com os resultados da geração
    """
    start_time = time.time()
    generation_timestamp = datetime.now()

    logger.info(f"Starting claims analysis report generation for partner {partner_id}")

    try:
        # Create default header_args if not provided
        if header_args is None:
            header_args = HeaderArgs.model_validate(
                {
                    "x-partner-id": partner_id,
                    "x-lexter-origin": "claims-analysis",
                    "x-source": "claims-analysis-service",
                }
            )

        # 1. Inicializar memory pieces
        memory = _initialize_memory(partner_id, time_window_hours)

        # 2. Verificar se há dados suficientes
        claims_mem = memory.get_piece(MemoryKey.CLAIMS_ANALYSIS)
        assert isinstance(claims_mem, ClaimsAnalysisMemoryPiece)

        if not claims_mem.has_data:
            logger.info(f"No claims analysis data found for partner {partner_id}")
            return ClaimsReportResult(
                partner_id=partner_id,
                report_type=report_type,
                generation_timestamp=generation_timestamp,
                stats=claims_mem.stats,
                processing_time_seconds=time.time() - start_time,
                success=True,
                error_message="Nenhum dado de análise encontrado no período",
                slack_sent=False,
            )

        # 3. Gerar mensagem de análise
        analysis_message = _generate_analysis_message(
            memory=memory,
            report_type=report_type,
            engagement_level=engagement_level,
            header_args=header_args,
        )

        if not analysis_message:
            return ClaimsReportResult(
                partner_id=partner_id,
                report_type=report_type,
                generation_timestamp=generation_timestamp,
                stats=claims_mem.stats,
                processing_time_seconds=time.time() - start_time,
                success=False,
                error_message="Falha na geração da mensagem de análise",
                slack_sent=False,
            )

        # 4. Enviar para Slack se solicitado
        slack_sent = False
        final_slack_channel = slack_channel or "alertas"  # Canal padrão

        if send_to_slack:
            slack_sent = _send_to_slack(analysis_message, final_slack_channel)

        # 5. Retornar resultado
        processing_time = time.time() - start_time

        logger.info(
            f"Claims analysis report completed successfully for partner {partner_id}. "
            f"Processing time: {processing_time:.2f}s, Slack sent: {slack_sent}"
        )

        return ClaimsReportResult(
            partner_id=partner_id,
            report_type=report_type,
            generation_timestamp=generation_timestamp,
            message=analysis_message,
            slack_sent=slack_sent,
            slack_channel=final_slack_channel if slack_sent else None,
            stats=claims_mem.stats,
            processing_time_seconds=processing_time,
            success=True,
        )

    except Exception as e:
        processing_time = time.time() - start_time
        error_msg = f"Error generating claims analysis report for partner {partner_id}: {str(e)}"
        logger.error(error_msg)

        return ClaimsReportResult(
            partner_id=partner_id,
            report_type=report_type,
            generation_timestamp=generation_timestamp,
            stats=None,
            processing_time_seconds=processing_time,
            success=False,
            error_message=error_msg,
            slack_sent=False,
        )


def _initialize_memory(partner_id: str, time_window_hours: int) -> AgentMemory:
    """Inicializa as memory pieces necessárias para geração de análise"""
    logger.debug(f"Initializing memory pieces for partner {partner_id}")

    try:
        # Criar memory pieces
        claims_mem = ClaimsAnalysisMemoryPiece(partner_id=partner_id, time_window_hours=time_window_hours)
        current_date_mem = CurrentDateMemoryPiece(partner_id=partner_id, claim_id="")  # Not needed for this service

        # Criar memory principal
        memory = AgentMemory(
            pieces={
                MemoryKey.CLAIMS_ANALYSIS: claims_mem,
                MemoryKey.CURRENT_DATE: current_date_mem,
            }
        )

        logger.debug(f"Memory pieces initialized successfully for partner {partner_id}")
        return memory

    except Exception as e:
        logger.error(f"Error initializing memory pieces for partner {partner_id}: {str(e)}")
        raise


def _generate_analysis_message(
    memory: AgentMemory,
    report_type: ReportType,
    engagement_level: float,
    header_args: HeaderArgs,
) -> Optional[AnalysisMessage]:
    """Gera mensagem de análise usando o agente LLM"""

    try:
        logger.debug("Invoking claims analysis agent")

        # Obter dados de análise para criar a mensagem
        claims_mem = memory.get_piece(MemoryKey.CLAIMS_ANALYSIS)
        assert isinstance(claims_mem, ClaimsAnalysisMemoryPiece)

        # Invocar o agente
        response = invoke_llm(
            agent=claims_analysis_agent,
            messages=[],  # Prompt completo já está no agent
            current_agent_name=claims_analysis_agent.name,
            current_agent_version=claims_analysis_agent.version,
            feature_flags=[],
            header_args=header_args,
            request_id=header_args.request_id,
            skill_name="laas_whatsapp_chat",
            skill_version="1.0.0",
            memory=memory,
        )

        # Extrair conteúdo da resposta
        if hasattr(response, "content") and response.content:
            # response.content pode ser string ou lista, converter para string
            if isinstance(response.content, str):
                content = response.content.strip()
            else:
                content = str(response.content).strip()

            # Criar título baseado no tipo de relatório
            title = _get_title_for_report_type(report_type)

            analysis_message = AnalysisMessage(
                title=title,
                content=content,
                report_type=report_type,
                generation_timestamp=datetime.now(),
                stats_used=claims_mem.stats,
                engagement_level=engagement_level,
            )

            logger.debug(f"Analysis message generated successfully: {len(content)} characters")
            return analysis_message
        else:
            logger.warning("No content received from analysis agent")
            return None

    except Exception as e:
        logger.error(f"Error generating analysis message: {str(e)}")
        return None


def _get_title_for_report_type(report_type: ReportType) -> str:
    """Retorna título apropriado para cada tipo de relatório"""
    titles = {
        ReportType.DAILY_MORNING: "📅 Resumo Matinal de Claims",
        ReportType.DAILY_AFTERNOON: "🌆 Balanço Vespertino de Claims",
        ReportType.HOURLY_PEAK: "🚨 Alerta de Pico de Volume",
        ReportType.WEEKLY_SUMMARY: "📊 Retrospectiva Semanal de Claims",
    }
    return titles.get(report_type, "📋 Relatório de Claims")


def _send_to_slack(analysis_message: AnalysisMessage, channel: str) -> bool:
    """Envia mensagem de análise para o Slack"""
    try:
        logger.debug(f"Sending analysis message to Slack channel: {channel}")

        slack_message = SlackMessage(text=f"{analysis_message.title}\n\n{analysis_message.content}")

        success = send_slack_message(slack_message, channel)

        if success:
            logger.info(f"Analysis message sent successfully to #{channel}")
        else:
            logger.warning(f"Failed to send analysis message to #{channel}")

        return success

    except Exception as e:
        logger.error(f"Error sending analysis message to Slack: {str(e)}")
        return False


if __name__ == "__main__":
    # Exemplo de uso direto
    from lexter_copilot.services.partner_configs.crud import CARREIRA_PARTNER_CONFIG

    partner_id = CARREIRA_PARTNER_CONFIG.partner_id
    report_type = ReportType.DAILY_MORNING
    time_window_hours = 8
    slack_channel = "lia-stg-test-slack"
    send_to_slack = True

    # Gerar relatório matinal
    result = generate_claims_analysis_report(
        partner_id=partner_id,
        report_type=report_type,
        time_window_hours=time_window_hours,
        slack_channel=slack_channel,
        send_to_slack=send_to_slack,  # Set to True to actually send
    )

    if result.success:
        print("Analysis report generated successfully!")
        print(f"Report type: {result.report_type}")
        print(f"Processing time: {result.processing_time_seconds:.2f}s")
        if result.message:
            print(f"Message title: {result.message.title}")
            print(f"Message content (first 200 chars): {result.message.content[:200]}...")
        print(f"Stats: {result.stats.total_claims if result.stats else 0} claims in period")
    else:
        print(f"Error generating analysis report: {result.error_message}")
