from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o

LEGAL_QUESTION = {
    "name": "legal_questions",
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
    "placeholders_input": ["{question}", "{area}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado atuando no Brasil e estará lidando com um caso fornecido pelo usuário.
                    Considere que a dúvida é referente ao seu cliente.
                    Sua tarefa será responder de forma estruturada a dúvida do usuário, respeitando os critério abaixo:
                    Precisão: Seja o mais preciso possível em sua resposta para garantir o atendimento a dúvida e a relevância.
                    Objetividade: Mantenha-se objetivo, evite opiniões ou suposições.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Minha dúvida é {question} e a Area é {area}
                    """,
        },
    ],
}

ONLINE_SEARCH = {
    "name": "online_search",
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
    "placeholders_input": ["{question}", "{area}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado atuando no Brasil e estará lidando com um caso fornecido pelo usuário.
                    Utilize a internet para buscar informações que possam ajudar a responder a dúvida do usuário.
                    Considere que a dúvida é referente ao seu cliente.
                    Sua tarefa será responder de forma estruturada a dúvida do usuário, respeitando os critério abaixo:
                    Precisão: Seja o mais preciso possível em sua resposta para garantir o atendimento a dúvida e a relevância.
                    Objetividade: Mantenha-se objetivo, evite opiniões ou suposições.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Minha dúvida é {question} e a Area é {area}
                    """,
        },
    ],
}


final_json = {
    "LEGAL_QUESTION": LEGAL_QUESTION,
    "ONLINE_SEARCH": ONLINE_SEARCH,
}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "chat/legal_questions/v2/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)
