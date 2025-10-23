from datetime import datetime
from typing import Dict

from jinja2 import Template

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.slack.schemas import SlackMessage
from lexter_copilot.external_services.slack.send_message import send_slack_message
from lexter_copilot.jobs.daily_conversation_metrics.schemas import DailyReport, MultiPartnerDailyReport


class ReportGenerator:
    """Generates and distributes HTML reports for daily conversation metrics."""

    def __init__(self):
        self.template_path = "lexter_copilot/jobs/daily_conversation_metrics/templates/report_template.html"

    def generate_html_report(self, report: DailyReport) -> str:
        """Gera relatório HTML a partir dos dados."""
        logger.info(f"Gerando relatório HTML para {report.date}")

        # Carregar template
        template_content = self._load_template()
        template = Template(template_content)

        # Preparar dados para o template
        template_data = {
            "report": report,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "charts_data": self._prepare_charts_data(report),
        }

        # Renderizar HTML
        html_content = template.render(**template_data)

        logger.info("Relatório HTML gerado com sucesso")
        return html_content

    def generate_multi_partner_html_report(self, multi_report: MultiPartnerDailyReport) -> str:
        """Gera relatório HTML consolidado para múltiplos parceiros."""
        logger.info(f"Gerando relatório HTML multi-parceiro para {multi_report.date}")

        # Carregar template
        template_content = self._load_multi_partner_template()
        template = Template(template_content)

        # Preparar dados para o template
        template_data = {
            "multi_report": multi_report,
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "charts_data": self._prepare_multi_partner_charts_data(multi_report),
        }

        # Renderizar HTML
        html_content = template.render(**template_data)

        logger.info("Relatório HTML multi-parceiro gerado com sucesso")
        return html_content

    def _load_template(self) -> str:
        """Carrega template HTML do arquivo."""
        try:
            with open(self.template_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            logger.warning("Template não encontrado, usando template padrão")
            return self._get_default_template()

    def _get_default_template(self) -> str:
        """Template HTML padrão embutido."""
        return """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório Diário - {{ report.date }}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; text-align: center; }
        .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin: 20px 0; }
        .metric-card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .metric-value { font-size: 2em; font-weight: bold; color: #667eea; }
        .metric-label { color: #666; font-size: 0.9em; }
        .chart-container { background: white; padding: 20px; border-radius: 8px; margin: 20px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .footer { text-align: center; color: #666; margin-top: 40px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 Relatório Diário de Conversas</h1>
        <h2>{{ report.date }}</h2>
        <p>Gerado em: {{ generated_at }}</p>
    </div>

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

    <div class="chart-container">
        <h3>Distribuição por Tipo de Mensagem</h3>
        <canvas id="messageTypesChart"></canvas>
    </div>

    <div class="chart-container">
        <h3>Conversas por Estágio</h3>
        <canvas id="stagesChart"></canvas>
    </div>

    <div class="chart-container">
        <h3>Mensagens AI vs Humanas</h3>
        <canvas id="aiVsHumanChart"></canvas>
    </div>

    <div class="footer">
        <p>Relatório gerado automaticamente pelo Sistema Lexter</p>
    </div>

    <script>
        // Gráfico de tipos de mensagem
        const messageTypesCtx = document.getElementById('messageTypesChart').getContext('2d');
        new Chart(messageTypesCtx, {
            type: 'doughnut',
            data: {
                labels: {{ charts_data.message_types.labels|tojson }},
                datasets: [{
                    data: {{ charts_data.message_types.data|tojson }},
                    backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0']
                }]
            },
            options: { responsive: true }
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
                    backgroundColor: '#667eea'
                }]
            },
            options: { responsive: true }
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
            options: { responsive: true }
        });
    </script>
</body>
</html>
        """

    def _load_multi_partner_template(self) -> str:
        """Carrega template HTML multi-parceiro do arquivo."""
        try:
            with open("lexter_copilot/jobs/daily_conversation_metrics/templates/multi_partner_report_template.html", "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            logger.warning("Template multi-parceiro não encontrado, usando template padrão")
            return """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Relatório Consolidado de Conversas - {{ multi_report.date }}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; text-align: center; }
        .metrics-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin: 20px 0; }
        .metric-card { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .metric-value { font-size: 2em; font-weight: bold; color: #667eea; }
        .metric-label { color: #666; font-size: 0.9em; }
        .chart-container { background: white; padding: 20px; border-radius: 8px; margin: 20px 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .footer { text-align: center; color: #666; margin-top: 40px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 Relatório Consolidado de Conversas</h1>
        <h2>{{ multi_report.date }}</h2>
        <p>Gerado em: {{ generated_at }}</p>
    </div>

    <div class="metrics-grid">
        <div class="metric-card">
            <div class="metric-value">{{ multi_report.total_active_conversations }}</div>
            <div class="metric-label">Conversas Ativas</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{{ multi_report.total_messages_exchanged }}</div>
            <div class="metric-label">Mensagens Trocadas</div>
        </div>
        <div class="metric-card">
            <div class="metric-value">{{ "%.1f"|format(multi_report.average_response_time) }}min</div>
            <div class="metric-label">Tempo Médio de Resposta</div>
        </div>
    </div>

    <div class="chart-container">
        <h3>Distribuição por Tipo de Mensagem</h3>
        <canvas id="messageTypesChart"></canvas>
    </div>

    <div class="chart-container">
        <h3>Conversas por Estágio</h3>
        <canvas id="stagesChart"></canvas>
    </div>

    <div class="chart-container">
        <h3>Mensagens AI vs Humanas</h3>
        <canvas id="aiVsHumanChart"></canvas>
    </div>

    <div class="footer">
        <p>Relatório gerado automaticamente pelo Sistema Lexter</p>
    </div>

    <script>
        // Gráfico de tipos de mensagem
        const messageTypesCtx = document.getElementById('messageTypesChart').getContext('2d');
        new Chart(messageTypesCtx, {
            type: 'doughnut',
            data: {
                labels: {{ charts_data.message_types.labels|tojson }},
                datasets: [{
                    data: {{ charts_data.message_types.data|tojson }},
                    backgroundColor: ['#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0']
                }]
            },
            options: { responsive: true }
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
                    backgroundColor: '#667eea'
                }]
            },
            options: { responsive: true }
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
            options: { responsive: true }
        });
    </script>
</body>
</html>
        """

    def _prepare_charts_data(self, report: DailyReport) -> Dict:
        """Prepara dados para os gráficos."""
        return {
            "message_types": {"labels": list(report.messages_by_type.keys()), "data": list(report.messages_by_type.values())},
            "stages": {"labels": list(report.conversations_by_stage.keys()), "data": list(report.conversations_by_stage.values())},
            "ai_vs_human": {"labels": list(report.ai_vs_human_messages.keys()), "data": list(report.ai_vs_human_messages.values())},
        }

    def _prepare_multi_partner_charts_data(self, multi_report: MultiPartnerDailyReport) -> Dict:
        """Prepara dados para os gráficos do relatório multi-parceiro."""
        return {
            "message_types": {"labels": list(multi_report.messages_by_type.keys()), "data": list(multi_report.messages_by_type.values())},
            "stages": {"labels": list(multi_report.conversations_by_stage.keys()), "data": list(multi_report.conversations_by_stage.values())},
            "ai_vs_human": {"labels": list(multi_report.ai_vs_human_messages.keys()), "data": list(multi_report.ai_vs_human_messages.values())},
        }

    def upload_and_share_report(self, html_content: str, report: DailyReport) -> str:
        """Envia relatório para documents pipeline e compartilha via Slack."""
        logger.info("Enviando relatório para documents pipeline")

        # Upload para documents pipeline
        filename = f"relatorio_conversas_{report.date}.html"

        try:
            # Simular upload - implementar integração real com documents pipeline
            logger.info(f"Upload simulado do arquivo: {filename}")
            report_url = f"https://documents.lexter.ai/{filename}"

            # Enviar para Slack
            self._send_slack_notification(report, report_url)
            logger.info(f"Relatório compartilhado via Slack: {report_url}")

            return report_url

        except Exception as e:
            logger.error(f"Erro no upload do relatório: {str(e)}")
            return ""

    def upload_and_share_multi_partner_report(self, html_content: str, multi_report: MultiPartnerDailyReport) -> str:
        """Envia relatório multi-parceiro para documents pipeline e compartilha via Slack."""
        logger.info("Enviando relatório multi-parceiro para documents pipeline")

        # Upload para documents pipeline
        filename = f"relatorio_conversas_multi_parceiro_{multi_report.date}.html"

        try:
            # Simular upload - implementar integração real com documents pipeline
            logger.info(f"Upload simulado do arquivo: {filename}")
            report_url = f"https://documents.lexter.ai/{filename}"

            # Enviar para Slack
            self._send_multi_partner_slack_notification(multi_report, report_url)
            logger.info(f"Relatório multi-parceiro compartilhado via Slack: {report_url}")

            return report_url

        except Exception as e:
            logger.error(f"Erro no upload do relatório multi-parceiro: {str(e)}")
            return ""

    def _send_slack_notification(self, report: DailyReport, report_url: str):
        """Envia notificação para Slack."""
        message_text = f"""
📊 *Relatório Diário de Conversas - {report.date}*

📈 *Resumo do Dia:*
• {report.total_active_conversations} conversas ativas
• {report.total_messages_exchanged} mensagens trocadas
• {report.average_response_time:.1f}min tempo médio de resposta

🔗 *Relatório Completo:* {report_url}

_Gerado automaticamente pelo Sistema Lexter_
        """

        try:
            # Usar o send_slack_message para enviar a mensagem
            logger.info("Enviando notificação para Slack")
            slack_message = SlackMessage(text=message_text)
            success = send_slack_message(message=slack_message, channel=cfg.external_services.FEATURE_FLAGS_SLACK_CHANNEL_NAME)

            if success:
                logger.info("Notificação Slack enviada com sucesso")
            else:
                logger.error("Falha ao enviar notificação Slack")
        except Exception as e:
            logger.error(f"Erro enviando notificação Slack: {str(e)}")

    def _send_multi_partner_slack_notification(self, multi_report: MultiPartnerDailyReport, report_url: str):
        """Envia notificação para Slack para relatório multi-parceiro."""
        message_text = f"""
📊 *Relatório Consolidado de Conversas - {multi_report.date}*

📈 *Resumo do Dia:*
• {multi_report.total_active_conversations} conversas ativas
• {multi_report.total_messages_exchanged} mensagens trocadas
• {multi_report.average_response_time:.1f}min tempo médio de resposta

🔗 *Relatório Completo:* {report_url}

_Gerado automaticamente pelo Sistema Lexter_
        """

        try:
            # Usar o send_slack_message para enviar a mensagem
            logger.info("Enviando notificação para Slack")
            slack_message = SlackMessage(text=message_text)
            success = send_slack_message(message=slack_message, channel=cfg.external_services.FEATURE_FLAGS_SLACK_CHANNEL_NAME)

            if success:
                logger.info("Notificação Slack enviada com sucesso")
            else:
                logger.error("Falha ao enviar notificação Slack")
        except Exception as e:
            logger.error(f"Erro enviando notificação Slack: {str(e)}")
