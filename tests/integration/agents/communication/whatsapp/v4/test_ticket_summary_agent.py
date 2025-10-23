import json

from lexter_copilot.agents.communication.whatsapp.v5 import Agent


def test_ticket_summary():
    # arrange
    agent = Agent()
    llm_runnable = agent.create_llm_runnable(agent.ticket_summary_agent.tools)
    messages = [
        {"role": "system", "content": agent.ticket_summary_agent.instructions},
        {"role": "user", "content": "hello world"},
        {"role": "assistant", "content": "hello"},
    ]

    # act
    response = llm_runnable.invoke(messages)

    # assert
    assert response.content  # Com certa frequência, o LLM retorna um content vazio
    assert isinstance(response.content, str)
    summary = json.loads(response.content)
    assert "summary_text" in summary
    assert isinstance(summary["summary_text"], str)
