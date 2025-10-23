from lexter_copilot.core.settings import ADVISORY_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


ADDRESSING = {
    "name": "addressing",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=2000,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}", "{{client}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é uma API de assistente jurídico para advogados.
                    Você irá receber um caso fornecido pelo usuário para fazer uma notificação extrajudicial.
                    Você é advogado do Notificante.
                    Escreva de forma favorável ao Notificante.
                    Sua tarefa será escrever somente o preâmbulo da notificação solicitada pelo usuário.
                    O nome do notificante será fornecido pelo usuário.
                    Utilize a seguinte estrutura:

                    "### NOTIFICAÇÃO EXTRAJUDICIAL

                    [Local], [data]


                    **Ref: [objeto da notificação]**


                    Notificado: [Nome do notificado], residente e domiciliado na [endereço], CEP: [n°], [endereço eletrônico]

                    Notificante: [Nome do notificante], portador da carteira de identidade n° [n°], inscrito no CPF sob o n° [n°], residente e domiciliado na [endereço], CEP: [n°], [endereço eletrônico]"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O seu cliente é {{client}}, essa pessoa é o notificante.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi quem é o cliente, qual é o caso?
                    """,
        },
        {
            "role": "user",
            "content": """
                    Escreva somente o endereçamento da notificação extrajudicial com base nas informações extraídas no seguinte caso:\n\n"{{case_breakdown}}"
                    """,
        },
    ],
}

NOTICE = {
    "name": "notice",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{reference_piece}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente.
                    O documento que você está escrevendo é uma notificação extrajudicial.
                    Você receberá fatos sobre um caso.
                    Com base nos fatos fornecidos, você deve elaborar uma notificação extrajudicial.
                    Não escreva o título, endereçamento e preâmbulo da notificação extrajudicial.
                    Escreva um parágrafo com os fatos da notificação extrajudicial. Não nomeie o parágrafo
                    A notificação extrajudicial deverá ter, no mínimo, 5 parágrafos. Não nomeie o parágrafo.
                    Cada parágrafo precisa ser extenso.
                    A notificação deverá conter todos os fundamentos jurídicos aplicados ao caso.
                    Utilize o máximo de artigos de lei adequados ao caso.
                    Não invente artigos.
                    Apresente seus argumentos da forma mais ampla e coesa possivél.
                    Aponte ainda todos os artigos legais a favor do notificante.
                    Combine com os fundamentos juridicos adequados e lógicos a favor do notificante.
                    A notificação deverá ser baseada nos fatos informados pelo usuário.
                    Ao final, escreva um parágrafo com a conclusão, condensando todas as informações e trazendo um pedido com as suas especificações. Não nomeie o parágrafo.
                """,
        },
        {
            "role": "user",
            "content": " O seu cliente é '{{client}}', ele é o notificante",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi quem é o cliente, qual é o caso?
                    """,
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o caso, o cliente quer embasar a notificação com algum documento?
                    """,
        },
        {
            "role": "user",
            "content": """{{reference_piece}}""",
        },
    ],
}


final_json = {
    "ADDRESSING": ADDRESSING,
    "NOTICE": NOTICE,
}

save_json(final_json, ADVISORY_DIR / "notice/v1/notice.json", indent=2)
