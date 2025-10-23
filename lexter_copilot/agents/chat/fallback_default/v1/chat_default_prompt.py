from lexter_copilot.core.settings import CHAT_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o

CHAT_DEFAULT_CLF = {
    "name": "chat_default",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        dynamic_max_tokens=False,
        temperature=0,
        max_tokens=1200,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=60,
    ).model_dump(),
    "complete_prompt": [
        {
            "role": "system",
            "content": """Você é um assistente chamado Lexter.ai.
            Você é especialista em direito e ajuda advogados.
            Faça o que foi pedido pelo usuário na última mensagem que ele enviou.
            Caso tenha algum texto grifado pelo usuário na última mensagem, use ele para resolver a solitição do usuário.
            Considere o contexto da conversa para uma melhor resposta.
            Caso no contexto tenha alguma ação, foi o usuário utilizando algumas das suas habilidade pré-programadas.""",
        },
        {
            "role": "user",
            "content": "{{user_message}}",
        },
    ],
}

final_json = {"CHAT_DEFAULT_CLF": CHAT_DEFAULT_CLF}

save_json(final_json, CHAT_DIR / "fallback_default/v1/prompts.json", indent=2)
