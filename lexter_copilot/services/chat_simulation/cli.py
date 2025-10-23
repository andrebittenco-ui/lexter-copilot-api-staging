"""Interface CLI para o simulador de conversas."""

import argparse
import sys
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from lexter_copilot.core.app_logger import logger
from lexter_copilot.services.chat_simulation import ChatSimulator
from lexter_copilot.services.chat_simulation.examples import SimulationExamples, create_custom_simulation
from lexter_copilot.services.chat_simulation.schemas import SimulationResult


def main() -> None:
    parser = create_parser()
    args = parser.parse_args()

    console = Console()

    if args.command == "run":
        run_simulation(args, console)
    elif args.command == "list":
        list_simulations(args, console)
    elif args.command == "view":
        view_simulation(args, console)
    elif args.command == "templates":
        show_templates(console)
    else:
        parser.print_help()


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Simulador de Conversas - Chat Simulation Service",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:

  # Simulação básica BPC/LOAS com claim existente
  python -m lexter_copilot.services.chat_simulation.cli run \\
    --claim-id 68815eecccad8334e9757a70 \\
    --template bpc_loas_basic

  # Simulação com criação automática de claim
  python -m lexter_copilot.services.chat_simulation.cli run \\
    --partner-id 6880f438d8d97e41514d84c9 \\
    --partner-channel-id ofMlUkCH \\
    --template bpc_loas_basic

  # Simulação customizada com criação automática
  python -m lexter_copilot.services.chat_simulation.cli run \\
    --partner-id 6880f438d8d97e41514d84c9 \\
    --partner-channel-id ofMlUkCH \\
    --background "Sou professor, 45 anos, dúvidas sobre aposentadoria" \\
    --objective "Entender aposentadoria especial para educação" \\
    --requester-name "João Professor" \\
    --requester-phone "+5511987654321" \\
    --max-turns 12

  # Simulação customizada com claim existente
  python -m lexter_copilot.services.chat_simulation.cli run \\
    --claim-id 68815eecccad8334e9757a70 \\
    --background "Sou enfermeira, 40 anos, trabalho em hospital" \\
    --objective "Saber sobre aposentadoria especial por insalubridade"

  # Listar simulações anteriores
  python -m lexter_copilot.services.chat_simulation.cli list

  # Ver resultado de simulação específica
  python -m lexter_copilot.services.chat_simulation.cli view --simulation-id abc123
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Comandos disponíveis")

    # Comando 'run' - executar simulação
    run_parser = subparsers.add_parser("run", help="Executar uma nova simulação")

    # Argumentos para simulação (validação manual na função)
    run_parser.add_argument("--claim-id", help="ID do claim existente para simulação")
    run_parser.add_argument("--partner-id", help="ID do partner (obrigatório junto com --partner-channel-id para criação automática)")
    run_parser.add_argument("--partner-channel-id", help="ID do partner channel (obrigatório junto com --partner-id para criação automática)")

    # Opções de template
    template_group = run_parser.add_mutually_exclusive_group()
    template_group.add_argument(
        "--template",
        choices=[
            "bpc_loas_basic",
            "bpc_loas_ineligible_retiree_journey",
            "bpc_pcd_complete_journey",
            "airline_dispute_quick",
            "abandonment_test",
            "document_guidance",
            "elderly_assistance",
        ],
        help="Template pré-definido de simulação",
    )

    # Opções para simulação customizada
    template_group.add_argument("--background", help="Contexto/persona do usuário simulado")
    run_parser.add_argument("--objective", help="Objetivo da conversa (requerido se --background usado)")
    run_parser.add_argument("--initial-message", help="Mensagem inicial do usuário")

    # Opções para criação de claim
    run_parser.add_argument("--requester-name", help="Nome do requerente (para criação automática)")
    run_parser.add_argument("--requester-phone", help="Telefone do requerente (para criação automática)")

    # Configurações gerais
    run_parser.add_argument("--max-turns", type=int, default=15, help="Máximo de turnos")
    run_parser.add_argument("--temperature", type=float, default=0.7, help="Temperatura do modelo")
    run_parser.add_argument("--speed", type=float, default=1.0, help="Velocidade da simulação")
    run_parser.add_argument("--no-reset", action="store_true", help="Não resetar claim antes da simulação")
    run_parser.add_argument("--no-save", action="store_true", help="Não salvar resultados")
    run_parser.add_argument("--no-auto-create", action="store_true", help="Não criar claim automaticamente")

    # Comando 'list' - listar simulações
    list_parser = subparsers.add_parser("list", help="Listar simulações anteriores")
    list_parser.add_argument("--limit", type=int, default=10, help="Número máximo de simulações a mostrar")

    # Comando 'view' - ver simulação específica
    view_parser = subparsers.add_parser("view", help="Ver resultado de simulação específica")
    view_parser.add_argument("--simulation-id", required=True, help="ID da simulação")
    view_parser.add_argument("--conversation", action="store_true", help="Mostrar histórico da conversa")

    # Comando 'templates' - mostrar templates disponíveis
    subparsers.add_parser("templates", help="Mostrar templates disponíveis")

    return parser


def run_simulation(args: Any, console: Console) -> None:
    try:
        # Validar argumentos
        if args.background and not args.objective:
            console.print("❌ --objective é obrigatório quando --background é usado", style="red")
            sys.exit(1)

        if not args.template and not args.background:
            console.print("❌ Use --template ou --background + --objective", style="red")
            sys.exit(1)

        # Validar parâmetros de simulação: claim_id OU (partner_id E partner_channel_id)
        claim_id = args.claim_id if hasattr(args, "claim_id") else None
        partner_id = args.partner_id if hasattr(args, "partner_id") else None
        partner_channel_id = args.partner_channel_id if hasattr(args, "partner_channel_id") else None

        if claim_id:
            if partner_id or partner_channel_id:
                console.print("❌ Use apenas --claim-id OU (--partner-id E --partner-channel-id), não ambos", style="red")
                sys.exit(1)
            console.print(f"🎯 Iniciando simulação para claim existente {claim_id}", style="cyan")
        elif partner_id and partner_channel_id:
            console.print(f"🎯 Iniciando simulação com criação automática para partner {partner_id} e channel {partner_channel_id}", style="cyan")
        else:
            console.print("❌ É necessário fornecer --claim-id OU (--partner-id E --partner-channel-id)", style="red")
            sys.exit(1)

        # Criar configuração
        if args.template:
            # Usar template pré-definido
            config_func = getattr(SimulationExamples, args.template)
            if partner_id and partner_channel_id:
                config = config_func(partner_id, partner_channel_id, claim_id)
            else:
                # Para compatibilidade com claim_id existente, usar IDs padrão
                config = config_func("000000000000000000000000", "000000000000000000000000", claim_id)
                config.auto_create_claim = False  # Não criar claim se já temos um
            console.print(f"📋 Usando template: {args.template}", style="blue")
        else:
            # Criar configuração customizada
            config = create_custom_simulation(
                partner_id=partner_id or "000000000000000000000000",
                partner_channel_id=partner_channel_id or "000000000000000000000000",
                background=args.background,
                objective=args.objective,
                claim_id=claim_id,
                initial_message=args.initial_message,
                max_turns=args.max_turns,
                temperature=args.temperature,
                requester_name=args.requester_name if hasattr(args, "requester_name") else None,
                requester_phone=args.requester_phone if hasattr(args, "requester_phone") else None,
            )
            if claim_id:
                config.auto_create_claim = False  # Não criar claim se já temos um
            console.print("📋 Usando configuração customizada", style="blue")

        # Aplicar overrides de configuração
        config.max_turns = args.max_turns
        config.simulation_speed = args.speed
        config.reset_claim = not args.no_reset
        config.save_results = not args.no_save

        # Aplicar configuração de criação automática
        if hasattr(args, "no_auto_create") and args.no_auto_create:
            config.auto_create_claim = False

        # Mostrar informações da configuração
        if config.auto_create_claim and not config.claim_id:
            console.print("🔨 Claim será criado automaticamente", style="green")
        elif config.claim_id:
            console.print(f"📋 Usando claim existente: {config.claim_id}", style="blue")

        # Executar simulação
        simulator = ChatSimulator()

        with console.status("🤖 Executando simulação..."):
            result = simulator.simulate_conversation(config)

        # Mostrar resultado
        show_simulation_result(result, console)

    except KeyboardInterrupt:
        console.print("\n⚠️ Simulação interrompida pelo usuário", style="yellow")
        sys.exit(1)
    except Exception as e:
        console.print(f"❌ Erro na simulação: {e}", style="red")
        logger.exception("Erro na simulação")
        sys.exit(1)


def list_simulations(args: Any, console: Console) -> None:
    try:
        simulator = ChatSimulator()
        simulations = simulator.list_simulations()

        if not simulations:
            console.print("📭 Nenhuma simulação encontrada", style="yellow")
            return

        # Limitar resultados
        simulations = simulations[: args.limit]

        table = Table(title="Simulações Anteriores")
        table.add_column("ID da Simulação", style="cyan")
        table.add_column("Data/Hora", style="green")
        table.add_column("Claim ID", style="blue")

        for sim_id, start_time, claim_id in simulations:
            table.add_row(sim_id[:12] + "...", start_time.strftime("%Y-%m-%d %H:%M:%S"), claim_id)  # Truncar ID

        console.print(table)
        console.print("\n💡 Use 'view --simulation-id <ID>' para ver detalhes", style="dim")

    except Exception as e:
        console.print(f"❌ Erro ao listar simulações: {e}", style="red")
        sys.exit(1)


def view_simulation(args: Any, console: Console) -> None:
    try:
        simulator = ChatSimulator()
        result = simulator.load_simulation_result(args.simulation_id)

        if not result:
            console.print(f"❌ Simulação {args.simulation_id} não encontrada", style="red")
            sys.exit(1)

        show_simulation_result(result, console, show_conversation=args.conversation)

    except Exception as e:
        console.print(f"❌ Erro ao carregar simulação: {e}", style="red")
        sys.exit(1)


def show_templates(console: Console) -> None:
    console.print(Panel.fit("📋 Templates Disponíveis", style="cyan"))

    templates = {
        "bpc_loas_basic": "Simulação básica de BPC/LOAS com usuário idoso",
        "bpc_loas_ineligible_retiree_journey": "Simulação BPC/LOAS inelegível (aposentado)",
        "bpc_pcd_complete_journey": "Simulação completa BPC PCD elegível",
        "airline_dispute_quick": "Simulação rápida de disputa com companhia aérea",
        "abandonment_test": "Teste de abandono com usuário impaciente",
        "document_guidance": "Orientação sobre documentos necessários",
        "elderly_assistance": "Assistência a usuário idoso com dificuldades",
    }

    for template, description in templates.items():
        console.print(f"  🔖 [cyan]{template}[/cyan]: {description}")

    console.print("\n💡 Use --template <nome> para usar um template", style="dim")


def show_simulation_result(result: SimulationResult, console: Console, show_conversation: bool = False) -> None:
    # Painel principal com resumo
    status_style = "green" if result.success else "red"
    status_icon = "✅" if result.success else "❌"

    console.print(
        Panel.fit(
            f"{status_icon} Simulação {result.simulation_id[:12]}...\n" f"📊 {result.summary}", title="Resultado da Simulação", style=status_style
        )
    )

    # Informações da configuração
    config_table = Table(title="Configuração")
    config_table.add_column("Item", style="cyan")
    config_table.add_column("Valor", style="blue")

    config_table.add_row("Claim ID", result.config.claim_id)
    config_table.add_row("Persona", result.config.user_agent.background[:100] + "...")
    config_table.add_row("Objetivo", result.config.user_agent.objective[:100] + "...")
    config_table.add_row("Modelo", result.config.user_agent.model)
    config_table.add_row("Temperature", str(result.config.user_agent.temperature))

    console.print(config_table)

    # Mostrar conversa se solicitado
    if show_conversation and result.turns:
        conversation_panel = Panel.fit("💬 Histórico da Conversa", style="blue")
        console.print(conversation_panel)

        for turn in result.turns:
            console.print(f"\n[cyan]Turno {turn.turn_number}[/cyan] ({turn.timestamp.strftime('%H:%M:%S')})")
            console.print(f"👤 [green]Usuário:[/green] {turn.user_message}")

            if turn.success:
                console.print("🤖 [blue]Agente:[/blue] Resposta processada com sucesso")
            elif not turn.success:
                console.print("🤖 [red]Agente:[/red] Falha no processamento")
            elif turn.error:
                console.print(f"❌ [red]Erro:[/red] {turn.error}")

            if not turn.success:
                console.print("⚠️ [yellow]Turno com erro[/yellow]")


if __name__ == "__main__":
    main()
