import json
from datetime import datetime, timedelta
from typing import Dict

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.launchdarkly import get_feature_flag_bool
from lexter_copilot.jobs.daily_conversation_metrics.metrics_processor import MetricsProcessor
from lexter_copilot.jobs.daily_conversation_metrics.report_generator import ReportGenerator
from lexter_copilot.jobs.daily_conversation_metrics.schemas import MultiPartnerDailyReport
from lexter_copilot.services.partner_configs.crud import get_partner_configs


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
        target_date = event.get("start_date") or _get_yesterday_date()

        # Obter configurações de todos os parceiros
        partner_configs = get_partner_configs()
        logger.info(f"Processando métricas para {len(partner_configs)} parceiros em {target_date}")

        # Processar métricas para cada parceiro
        partner_reports = []
        total_processing_time = 0.0
        total_validated_claims = 0
        total_data_lake_candidates = 0

        for partner_config in partner_configs:
            partner_id = partner_config.partner_id
            partner_name = partner_config.name

            logger.info(f"Processando métricas para {partner_name} (ID: {partner_id})")

            try:
                # Processar métricas com abordagem de dois estágios
                processor = MetricsProcessor(partner_id)
                daily_report = processor.process_daily_metrics(target_date)

                partner_reports.append(daily_report)

                # Acumular estatísticas
                stats = daily_report.processing_stats
                total_processing_time += stats.processing_time_total
                total_validated_claims += stats.api_validated_claims
                total_data_lake_candidates += stats.data_lake_candidates

                logger.info(f"Concluído para {partner_name}: {stats.api_validated_claims} claims validadas")

            except Exception as e:
                logger.error(f"Erro processando métricas para {partner_name}: {str(e)}")
                # Continue com outros parceiros mesmo se um falhar
                continue

        # Criar relatório consolidado
        multi_partner_report = MultiPartnerDailyReport(date=target_date, partner_reports=partner_reports, total_partners=len(partner_reports))

        # Gerar relatório HTML consolidado
        generator = ReportGenerator()
        html_content = generator.generate_multi_partner_html_report(multi_partner_report)

        # Enviar relatório consolidado para documents pipeline e Slack
        report_url = generator.upload_and_share_multi_partner_report(html_content, multi_partner_report)

        logger.info(f"Relatório consolidado gerado com sucesso: {report_url}")

        # Log processing statistics
        logger.info(
            f"Processing Stats Totais: {total_data_lake_candidates} candidates -> {total_validated_claims} validated "
            f"(Tempo total: {total_processing_time:.2f}s para {len(partner_reports)} parceiros)"
        )

        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "Relatório diário consolidado gerado com sucesso",
                    "date": target_date,
                    "report_url": report_url,
                    "total_partners_processed": len(partner_reports),
                    "metrics_summary": {
                        "total_conversations": multi_partner_report.total_active_conversations,
                        "total_messages": multi_partner_report.total_messages_exchanged,
                        "average_response_time": multi_partner_report.average_response_time,
                    },
                    "processing_stats": {
                        "data_lake_candidates": total_data_lake_candidates,
                        "api_validated_claims": total_validated_claims,
                        "processing_time_total": total_processing_time,
                        "efficiency_ratio": round(total_validated_claims / total_data_lake_candidates, 2) if total_data_lake_candidates > 0 else 0,
                    },
                    "partner_summaries": [
                        {
                            "partner_id": report.partner_id,
                            "conversations": report.total_active_conversations,
                            "messages": report.total_messages_exchanged,
                            "avg_response_time": report.average_response_time,
                        }
                        for report in partner_reports
                    ],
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
    test_event = {"start_date": "2025-07-12"}
    result = handler(test_event, {})
    print(json.dumps(result, indent=2))
