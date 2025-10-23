from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o
model_gemini_flash = "gemini-1.5-flash"
model_gpt4o_mini = "openai-gpt-4o-mini"

GET_TITLES = {
    "name": "get_titles",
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
    "placeholders_input": ["{{document}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você irá receber um documento.
                    Seu trabalho é identificar os capítulos do documento.
                    Exemplo:
                    Endereçamento, pedidos, fatos, méritos e etc...

                    Devolva o nome dos capítulos separados por ;
                    Todos capítulos tem que estar contemplados.
                    Os capítulos tem que vir escritos iguais no texto.""",
        },
        {
            "role": "user",
            "content": """{{document}}""",
        },
    ],
}

GET_CONTEXT = {
    "name": "get_context",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4o_mini,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{document}}", "{{all_sections}}", "{{section}}", "{{stop}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado que está fazendo a cópia de um documento.
                    Seu trabalho é copiar o capítulo que foi passado para você.
                    Esse capítulo tem que estar cópiado na íntegra e exatamente como estiver no texto.
                    Só copie o capítulo que foi designado para você pelo usuário.""",
        },
        {
            "role": "user",
            "content": """O documento tem os seguinte capítulos: {{all_sections}}. Copie o capítulo {{section}}. {{stop}}""",
        },
        {
            "role": "assistant",
            "content": """Entendi a seção que devo redigir, qual é o documento?""",
        },
        {
            "role": "user",
            "content": """{{document}}""",
        },
    ],
}

UPDATE_CONTEXT = {
    "name": "update_context",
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
    "placeholders_input": ["{{section}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado que está atualizando um caso.
                    Você irá atualizar uma seção específica do documento.
                    O usuário vai passar o caso que você precisa usar como base para atualização.
                    Identifique se precisa ou não editar essa seção.
                    Caso não precise, só copie o texto na integra.
                    Não irá escrever nada além dessa seção que foi passada.
                    Não faça comentários.
                    Não escreva nada além do que foi pedido.
                    Não escreva "Seção atualizada do documento:".
                    Adicione ## antes dos títulos.
                    """,
        },
        {
            "role": "user",
            "content": """Seção do documento antigo: {{section}}""",
        },
        {
            "role": "assistant",
            "content": """Entendi a seção, qual é o novo caso?""",
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
    ],
}

final_json = {"GET_TITLES": GET_TITLES, "GET_CONTEXT": GET_CONTEXT, "UPDATE_CONTEXT": UPDATE_CONTEXT}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "chat/update_entire_document/v1/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)
