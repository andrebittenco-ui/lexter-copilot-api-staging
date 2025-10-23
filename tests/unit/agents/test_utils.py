from lexter_copilot.agents import utils


def test_normalize_text():
    text = "<body>This is a <page>test\n\n</page> text.</body>"
    max_len = 19
    result = utils.normalize_text(text, max_len)
    assert result == "This is a test\ntext"


def test_num_tokens_from_string():
    string = "Hello world. How are you?"
    encoding_name = utils.GPT_35
    result = utils.num_tokens_from_string(string, encoding_name)
    assert result == 7
