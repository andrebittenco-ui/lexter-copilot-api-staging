from lexter_copilot import schemas
from lexter_copilot.core.app_logger import logger
from tests import samples as smp
from tests import utils as t_utils

lc_client = t_utils.load_lc_client()


def test_post_chat_message():
    messages = [schemas.Message(text="Hello World", author="Pedro")]
    input_ = schemas.PostChatMessageBody(messages=messages, content="Hello From Brazil", header_args=smp.HEADER_ARGS)
    logger.info("Generated request body")

    output = t_utils.post_and_wait(lc_client, input_)

    assert output.success is True
    assert output.messages[0].author == "Lexter.ai"
    assert output.error is None
