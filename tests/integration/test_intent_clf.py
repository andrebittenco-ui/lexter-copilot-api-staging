from typing import List

import pytest

from lexter_copilot import schemas
from lexter_copilot.agents.chat.intent_clf import v1 as intent_clf
from tests import samples as smp

cases = [
    # Petição inicial
    ("O que se renova em uma petição inicial", [intent_clf.OTHER_INTENT]),
    # Jurisprudência
    ("Preciso pesquisar jurisprudência para meu caso", [intent_clf.OTHER_INTENT]),
    # ("Reescreva o trecho destacado complementando com um paragrafo de citacao de jurisprudencia", [intent_clf.OTHER_INTENT]),
    ("Resuma o texto da jurisprudencia", [intent_clf.OTHER_INTENT]),
    ("O que é jurisprudência?", [intent_clf.OTHER_INTENT]),
    # Contestação
    ("Qual é a data limite para a contestação?", [intent_clf.OTHER_INTENT]),
    # Lista de Peças
    ("Quais peças vocês tem?", [intent_clf.LIST_PIECES_INTENT]),
    # FAQ
    ("Como faço para acessar o FAQ?", [intent_clf.SEND_FAQ_INTENT]),
    ("Como funciona o assistente?", [intent_clf.SEND_FAQ_INTENT]),
    ("Como assino o serviço?", [intent_clf.SEND_FAQ_INTENT]),
    ("Qual o preço?", [intent_clf.SEND_FAQ_INTENT]),
    ("Devolva meus créditos", [intent_clf.SEND_FAQ_INTENT]),
]


@pytest.mark.parametrize("msg_str, intents", cases)
def test_intents_case(msg_str: str, intents: List[schemas.Intent]):
    msg = schemas.Message(text=msg_str)
    input_ = schemas.PostChatMessageBody(messages=[msg], content="", header_args=smp.HEADER_ARGS)
    # act
    ic_agent = intent_clf.Agent()
    output = ic_agent.predict(input_)
    # assert
    assert isinstance(output, schemas.IntentClfOutput)
    assert output.intents == intents


if __name__ == "__main__":
    for msg_str, intents in cases:
        msg = schemas.Message(text=msg_str)
        input_ = schemas.PostChatMessageBody(messages=[msg], content="", header_args=smp.HEADER_ARGS)
        ic_agent = intent_clf.Agent()
        output = ic_agent.predict(input_)
        assert isinstance(output, schemas.IntentClfOutput)
        assert output.intents == intents
        print(f"Test passed for message: {msg_str}")
        break
