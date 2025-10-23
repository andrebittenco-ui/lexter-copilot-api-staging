"""Chat simulation service for testing AI agents with simulated users."""

from lexter_copilot.services.chat_simulation.examples import SimulationExamples, SimulationTemplates, create_custom_simulation
from lexter_copilot.services.chat_simulation.schemas import ConversationTurn, SimulationConfig, SimulationResult, UserSimulatorAgent
from lexter_copilot.services.chat_simulation.simulator import ChatSimulator
from lexter_copilot.services.chat_simulation.user_agent import generate_initial_user_message, generate_user_response

__all__ = [
    # Core classes
    "ChatSimulator",
    "UserSimulatorAgent",
    "SimulationConfig",
    "SimulationResult",
    "ConversationTurn",
    # User agent functions
    "generate_initial_user_message",
    "generate_user_response",
    # Templates and examples
    "SimulationTemplates",
    "SimulationExamples",
    "create_custom_simulation",
]
