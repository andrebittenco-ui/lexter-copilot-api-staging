"""Styling utilities for WhatsApp Chat Simulator."""

from typing import Optional

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

# Common styling constants
PANEL_BOX = box.ROUNDED
PANEL_PADDING = (1, 2)
STYLES = {
    "assistant": {"border": "green", "title": "[bold green]Assistente{0}[/bold green]"},
    "history": {"border": "blue", "title": "[bold blue]Execution History[/bold blue]"},
    "status": {"border": "magenta", "title": "[bold magenta]Applicant Status[/bold magenta]"},
    "memory": {"border": "cyan", "title": "[bold cyan]Memory Summary[/bold cyan]"},
    "user": {"border": "cyan"},
}


def create_panel(content, style_key, extra_title="", **kwargs):
    """Create a standardized panel with consistent styling."""
    style = STYLES.get(style_key, {})
    # Use explicit title from kwargs if provided, otherwise use from style
    if "title" not in kwargs:
        title = style.get("title", "").format(extra_title) if "title" in style else None
        kwargs["title"] = title
    return Panel(content, border_style=style.get("border", "white"), box=PANEL_BOX, padding=PANEL_PADDING, **kwargs)


def get_user_input(console: Console) -> str:
    """Get user input that appears to be inside a panel."""
    # Get border style from constants
    border_style = STYLES["user"]["border"]
    padding = PANEL_PADDING

    # Calculate padding offsets
    left_padding = " " * padding[1]

    # Print the panel top border
    console.print(f"[{border_style}]╭{'─' * (console.width - 2)}╮[/{border_style}]")

    # Print the label with padding
    console.print(f"[{border_style}]│[/{border_style}]{left_padding}[bold cyan]Cliente:[/bold cyan]")

    # Print input prompt with proper alignment
    console.print(f"[{border_style}]│[/{border_style}]{left_padding}", end="")
    user_input = input()

    # Print panel bottom border
    console.print(f"[{border_style}]╰{'─' * (console.width - 2)}╯[/{border_style}]")

    return user_input


def create_welcome_panel(
    claim_id: str,
    initial_subagent_name: Optional[str],
    reset_config: Optional[bool],
) -> Panel:
    """Create the welcome panel for the chat session."""
    initial_subagent_name_ = initial_subagent_name or "N/A"
    welcome_text = Text()
    welcome_text.append("📱 WhatsApp Chat Simulator ", style="bold green")
    welcome_text.append("v2.0\n", style="blue")
    welcome_text.append("Agent: ", style="yellow")
    welcome_text.append(f"{initial_subagent_name_}", style="bold yellow")

    if reset_config and claim_id:
        welcome_text.append("\nApplicant config has been reset", style="bold red")

    welcome_text.append("\nType your messages below. Press Ctrl+C to exit.", style="italic")

    return create_panel(welcome_text, "assistant")


def create_usage_guide_panel() -> Panel:
    """Create the usage guide panel with examples."""
    title = Text("📱 WhatsApp Chat Simulator 📱", style="bold green")
    usage_guide = Text()

    usage_guide.append("\nUsage Examples:\n", style="bold yellow")
    usage_guide.append("  Basic usage:\n", style="bold cyan")
    usage_guide.append("    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim\n", style="green")
    usage_guide.append("    make claim\n", style="green")
    usage_guide.append("\n  With a specific agent:\n", style="bold cyan")
    usage_guide.append(
        '    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --agent_name "Customer Support"\n', style="green"
    )
    usage_guide.append('    make claim agent_name="Customer Support"\n', style="green")
    usage_guide.append("\n  With a chat history file:\n", style="bold cyan")
    usage_guide.append(
        "    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --history chat_history.json\n", style="green"
    )
    usage_guide.append("    make claim history=chat_history.json\n", style="green")
    usage_guide.append("\n  With a specific claim ID:\n", style="bold cyan")
    usage_guide.append(
        '    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --claim_id "5511999999999"\n', style="green"
    )
    usage_guide.append('    make claim claim_id="5511999999999"\n', style="green")
    usage_guide.append("\n  With reset applicant config:\n", style="bold cyan")
    usage_guide.append("    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --reset_config\n", style="green")
    usage_guide.append("    make claim reset_config=true\n", style="green")
    usage_guide.append("\n  With a specific claim stage:\n", style="bold cyan")
    usage_guide.append('    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --stage "SCREENING"\n', style="green")
    usage_guide.append('    make claim stage="SCREENING"\n', style="green")
    usage_guide.append("\n  Full example:\n", style="bold cyan")
    usage_guide.append(
        '    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --agent_name "Sales" --history history.json --claim_id "5511999999999" --reset_config --stage "SCREENING"\n',
        style="green",
    )
    usage_guide.append(
        '    make claim agent_name="Sales" history=history.json claim_id="5511999999999" reset_config=true stage="SCREENING"\n',
        style="green",
    )
    usage_guide.append("\nFor more information, use the --help flag.", style="italic")

    return create_panel(usage_guide, "assistant", title=title)
