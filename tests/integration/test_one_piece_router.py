from lexter_copilot import one_piece_router, schemas
from tests import samples as smp


def test_predict():
    # arrange
    action = smp.CREATE_INITIAL_PLEADING_OP_ACTION
    input_ = smp.CREATE_INITIAL_PLEADING_OP_INPUT
    # act
    routed_action, agent = one_piece_router.prepare_action_and_agent(action)
    output = agent.predict(input_, routed_action)
    # assert
    assert isinstance(output, schemas.OutputBody)
    assert output.success
    out_msg = output.messages[0]
    assert out_msg.author == "Lexter.ai"
    assert out_msg.text == "Sua peça foi criada."
    assert isinstance(out_msg.actions[0], schemas.ReplaceEntireDocumentActionFormatted)
    out_str = "\n".join(i.text for i in out_msg.actions[0].lines if i.text)
    print(out_str)
    assert len(out_str) > 100
