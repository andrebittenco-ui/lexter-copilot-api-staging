"""
Exemplos de uso do serviço de análise de claims.
"""

from lexter_copilot.services.claims_analysis import generate_claims_analysis_report
from lexter_copilot.services.claims_analysis.schemas import ReportType


def example_daily_morning_report():
    """Exemplo de relatório matinal (últimas 8h)"""
    print("=== EXEMPLO: RELATÓRIO MATINAL ===")

    result = generate_claims_analysis_report(
        partner_id="example_partner_123",
        report_type=ReportType.DAILY_MORNING,
        time_window_hours=8,
        slack_channel="claims-analysis-test",
        engagement_level=0.8,
        send_to_slack=False,  # Set to True to actually send
    )

    print(f"Success: {result.success}")
    if result.message:
        print(f"Title: {result.message.title}")
        print(f"Content: {result.message.content}")
    print(f"Processing time: {result.processing_time_seconds:.2f}s")
    print()


def example_daily_afternoon_report():
    """Exemplo de relatório vespertino (últimas 12h)"""
    print("=== EXEMPLO: RELATÓRIO VESPERTINO ===")

    result = generate_claims_analysis_report(
        partner_id="example_partner_123",
        report_type=ReportType.DAILY_AFTERNOON,
        time_window_hours=12,
        slack_channel="claims-updates",
        engagement_level=0.7,
        send_to_slack=False,
    )

    print(f"Success: {result.success}")
    if result.message:
        print(f"Title: {result.message.title}")
        print(f"Content preview: {result.message.content[:200]}...")
    print()


def example_hourly_peak_alert():
    """Exemplo de alerta de pico (última 1h)"""
    print("=== EXEMPLO: ALERTA DE PICO ===")

    result = generate_claims_analysis_report(
        partner_id="example_partner_123",
        report_type=ReportType.HOURLY_PEAK,
        time_window_hours=1,
        slack_channel="alertas-claims",
        engagement_level=0.9,
        send_to_slack=False,
    )

    print(f"Success: {result.success}")
    if result.message:
        print(f"Title: {result.message.title}")
        if result.stats and result.stats.total_claims > 0:
            print(f"Total claims in peak: {result.stats.total_claims}")
    print()


def example_weekly_summary():
    """Exemplo de retrospectiva semanal (últimos 7 dias)"""
    print("=== EXEMPLO: RETROSPECTIVA SEMANAL ===")

    result = generate_claims_analysis_report(
        partner_id="example_partner_123",
        report_type=ReportType.WEEKLY_SUMMARY,
        time_window_hours=168,  # 7 days * 24 hours
        slack_channel="retrospectiva-semanal",
        engagement_level=0.8,
        send_to_slack=False,
    )

    print(f"Success: {result.success}")
    if result.message:
        print(f"Title: {result.message.title}")
        print("Weekly insights generated!")
    print()


def example_custom_configuration():
    """Exemplo com configuração personalizada"""
    print("=== EXEMPLO: CONFIGURAÇÃO PERSONALIZADA ===")

    # Relatório personalizado com configurações específicas
    result = generate_claims_analysis_report(
        partner_id="custom_partner_456",
        report_type=ReportType.DAILY_AFTERNOON,
        time_window_hours=6,  # Últimas 6 horas
        slack_channel="claims-personalizada",
        engagement_level=0.6,  # Engajamento mais sério
        send_to_slack=False,
    )

    print(f"Success: {result.success}")
    print(f"Report type: {result.report_type}")
    print(f"Partner ID: {result.partner_id}")
    print(f"Generation timestamp: {result.generation_timestamp}")

    if result.stats:
        print(f"Claims analyzed: {result.stats.total_claims}")
        print(f"Period: {result.stats.period_start} to {result.stats.period_end}")
        if result.stats.claim_types:
            top_type = result.stats.claim_types[0]
            print(f"Top claim type: {top_type.name} ({top_type.percentage}%)")
    print()


def example_error_handling():
    """Exemplo de tratamento de erros"""
    print("=== EXEMPLO: TRATAMENTO DE ERROS ===")

    # Tentar com partner_id inválido para demonstrar tratamento de erro
    result = generate_claims_analysis_report(
        partner_id="invalid_partner",
        report_type=ReportType.DAILY_MORNING,
        time_window_hours=24,
        send_to_slack=False,
    )

    print(f"Success: {result.success}")
    if not result.success:
        print(f"Error message: {result.error_message}")
    print(f"Processing time: {result.processing_time_seconds:.2f}s")
    print()


def example_memory_piece_usage():
    """Exemplo de uso direto da memory piece"""
    print("=== EXEMPLO: USO DIRETO DA MEMORY PIECE ===")

    from lexter_copilot.services.claims_analysis.memory import ClaimsAnalysisMemoryPiece

    # Criar memory piece diretamente
    claims_mem = ClaimsAnalysisMemoryPiece(partner_id="example_partner_123", time_window_hours=24)

    # Carregar dados
    claims_mem.load()

    print(f"Total claims: {claims_mem.total_claims}")
    print(f"Has data: {claims_mem.has_data}")
    print(f"Period info: {claims_mem.period_info}")

    if claims_mem.stats:
        print(f"Interesting facts: {len(claims_mem.stats.interesting_facts)}")
        for fact in claims_mem.stats.interesting_facts[:3]:
            print(f"  - {fact}")

    # Get formatted info
    print("\nFormatted info:")
    print(claims_mem.get_info())
    print()


if __name__ == "__main__":
    print("📊 EXEMPLOS DE USO - SERVIÇO DE ANÁLISE DE CLAIMS 📊\n")

    # Executar todos os exemplos
    example_daily_morning_report()
    example_daily_afternoon_report()
    example_hourly_peak_alert()
    example_weekly_summary()
    example_custom_configuration()
    example_error_handling()
    example_memory_piece_usage()

    print("✅ Todos os exemplos executados!")
    print("\nPara usar em produção:")
    print("1. Configure o partner_id correto")
    print("2. Ajuste os canais Slack apropriados")
    print("3. Defina send_to_slack=True para envio real")
    print("4. Configure agendamento para execução automática")
