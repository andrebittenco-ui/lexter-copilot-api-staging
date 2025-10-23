from lexter_copilot import msgs, schemas
from lexter_copilot.agents.chat.intent_clf.v1 import Agent as IntentClfAgent
from tests import samples as smp

user = "Pedro"


def test_case_1():
    ic_agent = IntentClfAgent()

    messages = []

    messages.append(schemas.Message(text=msgs.LEX_INTROD))
    messages.append(schemas.Message(text=msgs.USR_PETITION_INIT, author=user))
    input_ = schemas.PostChatMessageBody(messages=messages, content="", header_args=smp.HEADER_ARGS)
    ic_agent.predict(input_)

    messages.append(schemas.Message(text=msgs.LEX_PETITION_FACTS_REQUEST))
    messages.append(schemas.Message(text=msgs.USR_PETITION_FACTS, author=user))
    input_ = schemas.PostChatMessageBody(messages=messages, content="", header_args=smp.HEADER_ARGS)
    ic_agent.predict(input_)

    messages.append(schemas.Message(text=msgs.LEX_PETITION_STRATEGY_MSG))
    messages.append(schemas.Message(text=msgs.USR_PETITION_WRITE, author=user))
    input_ = schemas.PostChatMessageBody(messages=messages, content="", header_args=smp.HEADER_ARGS)
    ic_agent.predict(input_)


def test_case_2():
    messages = [
        schemas.Message(text=msgs.LEX_INTROD),
        schemas.Message(text="Qual a capital do Brasil?", author=user),
    ]
    ic_agent = IntentClfAgent()
    input_ = schemas.PostChatMessageBody(messages=messages, content="", header_args=smp.HEADER_ARGS)
    ic_agent.predict(input_)
