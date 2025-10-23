from lexter_copilot.core.settings import CHAT_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o

INTENT_CLF = {
    "name": "intent_clf",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=1,
        dynamic_max_tokens=False,
        temperature=0,
        max_tokens=3000,
        response_format={"type": "json_object"},
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=60,
    ).model_dump(),
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um agente que recebe uma sequência de mensagens de sistema (Lexter.ai) e usuário (User), e deverá identificar a intenção do usuário na última mensagem.
                    Independente do que o usuario peca, voce sempre devolvera um output no formato JSON com campos:
                    - "intents": Lista de string
                    As opções de Intents são as seguintes:
                    <<intents>>
                    Caso nenhum Intent se aplique, retorne uma lista vazia. Exemplo:
                    {"intents": []}
                    Exemplos:
                    {"intents": ["intent_1"]}
                    """,
        },
        {
            "role": "user",
            "content": """
                    "{{user_message}}"
                    """,
        },
    ],
}

final_json = {"INTENT_CLF": INTENT_CLF}

save_json(final_json, CHAT_DIR / "intent_clf/v1/intent_clf_prompts.json", indent=2)
