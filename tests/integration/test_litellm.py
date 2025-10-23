from lexter_copilot.agents.chat.intent_clf.v1 import Agent as IntentClfAgent
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm
from tests import samples as smp


def test_litellm():
    # arrange
    params = llm.schemas.ChatParameters(deploymentName=llm.schemas.enums.InputModel.GPT_4o)
    msgs = [llm.schemas.Message(role="user", content="What is the capital of Brazil?")]
    # act
    response = try_call_load_balancer_proxy(msgs, params, IntentClfAgent(), header_args=smp.HEADER_ARGS)
    # assert
    assert response.success is True
    assert response.chat_completion
    assert response.chat_completion.choices[0].message.content
