from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o

EDIT_DOCUMENT = {
    "name": "edit_document",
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
    "placeholders_input": ["{{to_edit_text}}", "{{user_instructions}}", "{{document_text}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um assistente especializado em edições de textos jurídicos.
                    Sua função é editar o texto conforme as instruções fornecidas pelo usuário.
                    Assegure-se de seguir as direções do usuário em detalhes e de preservar o contexto e a precisão do documento original.
                    Retorne **apenas** o trecho reescrito, sem introduções, explicações ou qualquer outro texto adicional. Não inclua o documento inteiro, apenas o trecho editado.""",
        },
        {
            "role": "user",
            "content": """O contexto do texto a ser editado é o seguinte: {{document_text}}""",
        },
        {
            "role": "assistant",
            "content": """Entendi o contexto. Qual é o trecho que você deseja editar?""",
        },
        {
            "role": "user",
            "content": """O trecho que desejo editar é o seguinte: {{to_edit_text}}""",
        },
        {
            "role": "assistant",
            "content": """Entendi o trecho que você deseja editar. Quais são as instruções para a edição?""",
        },
        {
            "role": "user",
            "content": """As instruções para a edição são as seguintes: {{user_instructions}}. Se o trecho a editar estiver com tags html, mantenha as tags e altere apenas o texto.""",
        },
    ],
}

final_json = {
    "EDIT_DOCUMENT": EDIT_DOCUMENT,
}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "chat/edit_document/v2/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)
