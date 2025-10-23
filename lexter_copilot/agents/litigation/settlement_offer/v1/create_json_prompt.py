from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


INTRO = {
    "name": "intro",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{reference_piece}}", "{{area}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente que trabalha com contencioso e receberá um caso.
                    Você defenderá o peticionante.
                    Sua tarefa será escrever uma proposta de acordo factível e a favor do peticionante.
                    O capítulo deve conter apenas preço e forma de pagemento.
                    Escreva estes capítulos de forma favorável ao peticionante, ou seja, não proprondo pagar a integralidade do valor da petição inicial.
                    Não peça deferimento.
                    Não escreva pedidos.
                    Escreva em texto corrido.
                    Não escreva subtítulos.
                    Não escreva palavras chaves antes do parágrafo.
                    Não escreva a palavra "preço" e "forma de pagamento" antes do texto.""",
        },
        {
            "role": "user",
            "content": """
                    O peticionante é {{client}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Peticionante recebido, qual é a área do direito?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{area}}
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Área entendida, qual é a peça que estamos baseando a proposta?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{reference_piece}}
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Peça recebida, quer adicionar alguma informação sobre o caso?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{case_breakdown}}
                    """,
        },
    ],
}

REQUESTS = {
    "name": "requests",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{reference_piece}}", "{{area}}", "{{intro}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente que trabalha com contencioso e receberá um caso.
                    Você defenderá o peticionante.
                    Sua tarefa escrever uma proposta de acordo factível e a favor do peticionante.
                    O capítulo deve conter hipóteses de inadimplemento, rescisão e honorários advocatícios.
                    Não alucine.
                    Escreva em texto corrido.
                    O acordo deverá ser favorável a peticionante.
                    Não escreva subtítulos.
                    Escreva esta parte do acordo continuando o que já foi escrito, será informando pelo usuário.""",
        },
        {
            "role": "user",
            "content": """
                    O peticionante é {{client}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Peticionante recebido, qual é a área do direito?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{area}}
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Área entendida, qual é a peça que estamos baseando a proposta?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{reference_piece}}
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Peça recebida, quer adicionar alguma informação sobre o caso?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{case_breakdown}}
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendido, o que já foi escrito até o momento?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{intro}}
                    """,
        },
    ],
}


final_json = {
    "INTRO": INTRO,
    "REQUESTS": REQUESTS,
}

save_json(final_json, LITIGATION_DIR / "settlement_offer/v1/prompts.json", indent=2)
