from lexter_copilot.core.settings import LITIGATION_DIR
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
    "placeholders_input": ["{{procedural_document}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é uma API de assistente jurídico para advogados.
                    Você receberá uma peça processual. Você precisa retornar as seguintes informações de maneira resumida quando existirem:
                    O Autor, Réu, Fase do processo, Tipo de peça, Assunto, Vara e Comarca.
                    O texto tem que começar com "ENDEREÇAMENTO".
                    Caso não exista nos trechos, deixe vazio.
                    A fase do processo precisa ser um destes exemplos: postulatória, instrutória, decisória, recursal e executória.
                    Escreva a fase do processo apenas uma vez. """,
        },
        {
            "role": "user",
            "content": """
                    Escreva o resumo das informações requisitadas acima com base na {{procedural_document}}.
                    """,
        },
    ],
}

FACTS = {
    "name": "facts",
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
    "placeholders_input": ["{{procedural_document}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente que trabalha com contencioso e receberá uma peça processual.
                    Você precisa resumir somente o tópico dos fatos da presente peça.
                    O texto tem que começar com "FATOS".
                    Atente-se aos fatos e não aos argumentos jurídicos. Relate os fatos de forma neutra e não atribua culpa ao réu.""",
        },
        {
            "role": "user",
            "content": """
                    Escreva o resumo das informações requisitadas acima com base na {{procedural_document}}.
                    """,
        },
    ],
}

PROOF = {
    "name": "proof",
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
    "placeholders_input": ["{{procedural_document}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado.
                    Você receberá uma peça processual.
                    Você precisa retornar, de forma resumida, as principais provas presentes na peça apresentada.
                    Não fale sobre os pedidos.
                    Fale apenas sobre provas relacionadas a documentação.
                    O texto tem que começar com 'PROVAS'
                    Caso não exista, falar que não foram encontradas""",
        },
        {
            "role": "user",
            "content": """
                    Escreva o resumo das informações requisitadas acima com base na {{procedural_document}}.
                    """,
        },
    ],
}

MERITS = {
    "name": "merits",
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
    "placeholders_input": ["{{procedural_document}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é uma API de assistente jurídico para advogados.
                    Você receberá uma peça judicial.
                    Você deverá resumir os principais fundamentos jurídicos encontrados na peça judicial, de forma a informar os artigos jurídico utilizados e principalmente quais o argumentos utilizados.
                    Não fale sobre os pedidos.
                    Traga os principais artigos jurídicos ao falar dos argumentos.
                    O Texto tem que começar com 'Fundamentos Jurídicos'""",
        },
        {
            "role": "user",
            "content": """
                    Escreva o resumo das informações requisitadas acima com base na {{procedural_document}}.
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
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{procedural_document}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente que trabalha com contencioso e receberá uma peça processual.
                    Você precisa resumir somente o tópico dos pedidos da presente petição:
                    Começe o texto com "PEDIDOS".
                    Caso não exista, escrever que não foi encontrado.
                    Atente-se apenas ao tópico dos pedidos.""",
        },
        {
            "role": "user",
            "content": """
                    Escreva o resumo das informações requisitadas acima com base na {{procedural_document}}.
                    """,
        },
    ],
}

SUMMARY = {
    "name": "summary",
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
    "placeholders_input": ["{{addressing}}", "{{facts}}", "{{merits}}", "{{proof}}", "{{requests}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente que trabalha com contencioso e receberá diversos pontos sobre uma peça processual.
                    Estruture toda a informação que receber em um texto coeso.
                    Siga a seguinte formatação:
                    O Título deve ser "# Resumo documento processual"
                    Endereçamento em bullets points.
                    Os fatos em texto corrido.
                    Principais fundamentos jurídicos que foram usados, cada fundamento deve estar explicado.
                    Caso exista, resumo sobre as provas que estão na peça.
                    Por fim, um resumo dos pedidos.""",
        },
        {
            "role": "user",
            "content": """
                    Segue o Endereçamento: {{addressing}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Endereçamento recebido.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Seguem os fatos: {{facts}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Fatos recebido.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Seguem os Fundamentos Jurídicos: {{merits}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Fundamentos recebidos.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Segue as provas: {{proof}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Provas recebidas.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Seguem os pedidos: {{requests}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Pedidos recebido.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Execute a tarefa.
                    """,
        },
    ],
}

final_json = {"ADDRESSING": ADDRESSING, "FACTS": FACTS, "PROOF": PROOF, "MERITS": MERITS, "REQUESTS": REQUESTS, "SUMMARY": SUMMARY}

save_json(final_json, LITIGATION_DIR / "summary_procedural_documents/v1/prompts.json", indent=2)
