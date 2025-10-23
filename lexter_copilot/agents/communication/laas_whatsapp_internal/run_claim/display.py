"""Display utilities for WhatsApp Claim Simulator."""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew import Agent
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.styling import create_panel
from lexter_copilot.core.config import cfg


def display_claim_config_panel(console: Console, agent: Agent) -> None:
    """Display the claim configuration information in a Rich panel."""
    if not hasattr(agent, "claim_cfg_mem"):
        return

    # Get formatted info from claim config memory
    claim_config_info = agent.claim_cfg_mem.get_info()

    if not claim_config_info:
        return

    console.print(create_panel(claim_config_info, "claim_config", expand=False, width=100))


def display_memory_summary_panel(console: Console, agent: Agent) -> None:
    """Display the memory summary in a Rich panel."""
    if not hasattr(agent, "memory"):
        return

    # Get the memory summary as a string
    summary_str = agent.memory.get_pretty_summary()
    lines = summary_str.split("\n")
    compact_summary = Text()

    current_section = None
    for line in lines:
        if "=" in line or line.startswith("🧠"):
            # Skip header lines
            continue
        elif line.startswith("📋") or line.startswith("📄"):
            # Section header with load status
            if current_section:
                compact_summary.append("\n")

            # Extract the load status if present
            if "[" in line and "]" in line:
                section_parts = line.split("[")
                current_section = section_parts[0].strip()
                load_status = "[" + section_parts[1]

                compact_summary.append(f"{current_section}: ", style="bold yellow")

                # Add load status with appropriate styling
                if "✅" in load_status:
                    compact_summary.append(load_status, style="green")
                elif "❌" in load_status:
                    compact_summary.append(load_status, style="red")
                else:
                    compact_summary.append(load_status, style="yellow")

                compact_summary.append("\n")
            else:
                current_section = line.strip()
                compact_summary.append(f"{current_section}: ", style="bold yellow")
        elif line.startswith("   •"):
            # Item in a section
            item = line.strip()
            compact_summary.append(f"{item[3:]}\n", style="dim")
        elif line.startswith("-") and len(line) > 10:
            # Separator, ignore
            continue
        elif current_section and line.strip():
            # Content line
            compact_summary.append(f"{line.strip()}\n")

    console.print(create_panel(compact_summary, "memory", expand=False, width=80))


def display_agent_debug_panels(console: Console, agent: Agent) -> None:
    """Display all debug panels for the agent."""
    # Display claim configuration panel
    display_claim_config_panel(console, agent)

    # Display the memory summary panel if in debug mode
    if cfg.DEBUG_MODE:
        display_memory_summary_panel(console, agent)

    # Display last messages from agent memory
    if hasattr(agent, "laas_messages_mem") and agent.laas_messages_mem.laas_messages:
        agent.laas_messages_mem.load(overwrite=True)
        messages_info = agent.laas_messages_mem.get_info(last_n_messages=10)
        console.print(Panel(messages_info, title="[bold cyan]Latest Messages (from Agent Memory)[/bold cyan]", expand=False))
