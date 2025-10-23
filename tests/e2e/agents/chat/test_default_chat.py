from lexter_copilot import schemas
from tests import utils as t_utils

lc_client = t_utils.load_lc_client()


def test_predict():
    # Arrange
    input_ = t_utils.prepare_default_chat_input()

    # Act
    output = t_utils.post_and_wait(lc_client, input_)

    # Assert
    assert isinstance(output, schemas.OutputBody)
    assert output.success
    assert output.messages
    output_msg = output.messages[0]
    assert output_msg.author == "Lexter.ai"
