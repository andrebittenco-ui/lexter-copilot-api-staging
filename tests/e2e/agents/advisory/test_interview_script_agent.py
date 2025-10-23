from lexter_copilot import schemas
from tests import utils as t_utils

lc_client = t_utils.load_lc_client()


def test_predict():
    # Arrange
    input_ = t_utils.prepare_interview_script_input()

    # Act
    output = t_utils.post_and_wait(lc_client, input_)

    # Assert
    assert isinstance(output, schemas.OutputBody)
    assert output.success
    output_msg = output.messages[0]
    assert output_msg.author == "Lexter.ai"
    assert output_msg.text == "Sua ação foi concluída."

    out_str = "\n".join(i.text for i in output_msg.actions[0].lines)
    assert len(out_str) > 100
