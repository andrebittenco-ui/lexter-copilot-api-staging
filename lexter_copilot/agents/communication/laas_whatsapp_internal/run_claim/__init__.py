"""
WhatsApp Chat Simulator v1.0

This package provides a modular interface for simulating WhatsApp conversations with internal agents.
Supports both simulation mode (local only) and API mode (posts to LAAS Core API).

Features:
- Force chat mode to AI to ensure proper processing (--force_ai_mode flag)
- Configurable claim stage and agent selection
- Debug mode with memory and execution information

Usage:
    # Basic usage
    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --claim_id "5511999999999"
    python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim --claim_id "5511999999999" --force_ai_mode

    # Advanced usage
    poetry run python -m lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim \
        --claim_id "5511950206297" \
        --stage "AWAITING_DOCUMENTS" \
        --agent_name "Ask Docs to Client" \
        --force_ai_mode

    # Using make shortcuts
    make claim claim_id="5511950206297" stage="AWAITING_DOCUMENTS" agent_name="Ask Docs to Client" force_ai_mode=true
    make claim-lkk  # Predefined LKK agent scenario
    make claim-ayk  # Predefined AYK scenario
"""

from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.claim_session import run_claim
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.cli import main

__all__ = ["run_claim", "main"]
