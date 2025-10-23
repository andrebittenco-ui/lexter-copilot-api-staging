"""CLI interface for WhatsApp Chat Simulator."""

import argparse
import sys
import traceback
from datetime import datetime

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.claim_session import run_claim
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.styling import create_usage_guide_panel
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.utils import setup_colorful_logging
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage


def create_error_panel(error: Exception, args=None) -> Panel:
    """Return a rich Panel with error details and context."""
    error_text = Text()

    # Error header
    error_text.append("❌ ERRO DETECTADO ❌\n", style="bold red")

    # Error type and message
    error_text.append("Tipo: ", style="bold yellow")
    error_text.append(f"{type(error).__name__}\n", style="red")
    error_text.append("Mensagem: ", style="bold yellow")
    error_text.append(f"{error}\n\n", style="red")

    # Timestamp
    error_text.append("Timestamp: ", style="bold cyan")
    error_text.append(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n", style="cyan")

    # Arguments context if available
    if args:
        error_text.append("📋 Contexto dos Argumentos:\n", style="bold blue")
        error_text.append("  Agent Name: ", style="yellow")
        error_text.append(f"{getattr(args, 'agent_name', None)}\n", style="white")
        error_text.append("  Claim ID: ", style="yellow")
        error_text.append(f"{getattr(args, 'claim_id', None)}\n", style="white")
        error_text.append("  History File: ", style="yellow")
        error_text.append(f"{getattr(args, 'history', None) or 'None'}\n", style="white")
        error_text.append("  Reset Config: ", style="yellow")
        error_text.append(f"{getattr(args, 'reset_config', None)}\n", style="white")
        error_text.append("  Stage: ", style="yellow")
        error_text.append(f"{getattr(args, 'stage', None)}\n", style="white")
        error_text.append("  Debug Mode: ", style="yellow")
        error_text.append(f"{getattr(args, 'debug', None)}\n", style="white")
        error_text.append("  Force AI Mode: ", style="yellow")
        error_text.append(f"{getattr(args, 'force_ai_mode', None)}\n\n", style="white")

    # Stack trace
    error_text.append("🔍 Stack Trace:\n", style="bold magenta")
    stack_trace = traceback.format_exc()
    for line in stack_trace.split("\n"):
        if line.strip():
            if 'File "' in line and "line " in line:
                error_text.append(f"  📁 {line}\n", style="cyan")
            elif line.strip().startswith("^"):
                error_text.append(f"     {line}\n", style="red")
            else:
                error_text.append(f"  {line}\n", style="white")

    error_text.append("\n💡 Dicas para Resolução:\n", style="bold green")
    error_text.append("  • Verifique se todos os argumentos obrigatórios foram fornecidos\n", style="green")
    error_text.append("  • Confirme se o Claim ID é válido\n", style="green")
    error_text.append("  • Verifique se o arquivo de histórico existe (se fornecido)\n", style="green")
    error_text.append("  • Execute com --debug para mais informações\n", style="green")
    error_text.append("  • Verifique a conectividade com serviços externos\n", style="green")

    return Panel(
        error_text,
        title="[bold red]🚨 ERRO DETALHADO 🚨[/bold red]",
        border_style="red",
        box=box.ROUNDED,
        padding=(1, 2),
    )


def print_usage_guide():
    """Print usage guide with examples."""
    console = Console()
    console.print(create_usage_guide_panel())


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Run a chat session with the WhatsApp internal agent.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--history", help="Path to a JSON file containing chat history")
    parser.add_argument(
        "--agent_name",
        help="Name of the agent to use for the chat session",
    )
    parser.add_argument(
        "--claim_id",
        help="Claim ID to use as session ID (required)",
    )
    parser.add_argument(
        "--reset_config",
        action="store_true",
        help="Reset (delete) the applicant config before starting the chat",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=True,
        help="Enable debug mode with additional memory information",
    )
    parser.add_argument(
        "--stage",
        type=ClaimStage,
        help="Initial claim stage for the chat (e.g., 'SCREENING', 'AWAITING_DOCUMENTS', 'CONTRACTS')",
    )
    parser.add_argument(
        "--force_ai_mode",
        action="store_true",
        default=True,
        help="Force chat mode to AI to ensure proper processing (default: True)",
    )

    return parser.parse_args()


def main():
    """Main entry point for the CLI."""
    setup_colorful_logging()

    if len(sys.argv) == 1:
        print_usage_guide()
        return

    try:
        args = parse_arguments()

        if args.debug:
            cfg.DEBUG_MODE = True

        if not args.claim_id:
            raise ValueError("Claim ID is required. Please provide it using the --claim_id argument.")

        run_claim(
            claim_id=args.claim_id,
            initial_subagent_name=args.agent_name,
            history_file=args.history,
            reset_config=args.reset_config,
            stage=args.stage,
            force_ai_mode=args.force_ai_mode,
        )

    except KeyboardInterrupt:
        console = Console()
        console.print("\n\n[bold yellow]Chat session ended by user. Goodbye! 👋[/bold yellow]")
        sys.exit(0)

    except Exception as e:
        console = Console()
        console.print("\n")
        console.print(create_error_panel(e, args if "args" in locals() else None))
        console.print("\n")
        print_usage_guide()
        sys.exit(1)


if __name__ == "__main__":
    main()
