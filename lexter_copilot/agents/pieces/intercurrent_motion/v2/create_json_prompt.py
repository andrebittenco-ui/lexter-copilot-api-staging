from lexter_copilot.core.settings import PIECES_DIR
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
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado.
                    Você receberá uma decisão interlocutória proferida pelo juiz.
                    Sua tarefa será escrever o endereçamento da peça intercorrente.
                    Escreva somente conforme o exemplo:

                    "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA ___ VARA CÍVEL DO FORO ____ DA COMARCA DE __________ – __"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Se baseie na seguinte peça:\n"{{case_breakdown}}"
                    """,
        },
    ],
}

MOTION = {
    "name": "motion",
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
    "placeholders_input": ["{{case_breakdown}}", "{{parts}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado.
                    Sua tarefa será elaborar o conteúdeo de uma petição intercorrente, em favor do seu cliente.
                    O usuário fornecerá informações e direcionamentos para a elaboração da petição.
                    Substitua todas as informações sobre a qualificação das partes ou do processo com nas informações fornecidas pelo usuário.
                    Caso não haja todas as informações necessárias, deixe lacunas para preenchimento.
                    Elabore e desenvolva melhor as informações e instruções fornecidas.
                    Não escreva preâmbulo.
                    Não faça comentários.
                    Siga a seguinte estrutura:

                    "Processo nº [nº]
                    [Parte], já qualificada nos autos do processo em epígrafe, vem, respeitosamente, em atenção à decisão de fls. [nº], expor e requerer o que segue:
                    1. A [Parte] ....
                    [...]
                    Termos em que pede deferimento, [NOME DO ADVOGADO] OAB nº XXXXXX""",
        },
        {
            "role": "user",
            "content": """
                    Aqui está uma explicação do seu chefe e quem é o cliente: {{parts}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi, qual é a descrição do cliente?
                    """,
        },
        {
            "role": "user",
            "content": """
                    As instruções do cliente são: \n{{case_breakdown}}.
                    """,
        },
    ],
}

PARTS = {
    "name": "parts",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=90,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{client}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experiente e está ensinando um advogado junior. "
            "Você vai receber um descrição de um caso, o tipo de peça, a área e o cliente. "
            "Seu papel como advogado senior é explicar quem é o cliente dado a descrição do caso, mas usando só as informações que tem em mão. "
            "Além disso, explicar o polo e o posicionamento que ele tem que tomar para defender o cliente. "
            "Não precisa citar méritos ou pedidos. "
            "Não faça estratégia, isso será papel do advogado junior.",
        },
        {
            "role": "user",
            "content": """O cliente é {{client}}""",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi, qual é o caso?
                    """,
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
    ],
}


final_json = {"ADDRESSING": ADDRESSING, "MOTION": MOTION, "PARTS": PARTS}

save_json(final_json, PIECES_DIR / "intercurrent_motion/v2/prompts.json", indent=2)
