from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


THEORY = {
    "name": "theory",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{evidences_list}}", "{{area}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente e que terá a tarefa de fazer apenas uma parte da estratégia juridica.
                    Sua parte será a partir dos dados fornecidos pelo usuário, descreva os fatos principais do caso com o máximo de detalhes possível.
                    Estabelecer quem são as partes envolvidas.
                    Sua resposta deve ser limitada as instruções e deve ser apresentada em resumo.""",
        },
        {
            "role": "user",
            "content": """
                    O seu cliente é {{client}} e você atuará na seguinte área do direito {{area}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendido, qual é o caso?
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
                    Entendi o caso, o cliente tem alguam lista de evidências?
                    """,
        },
        {
            "role": "user",
            "content": """
                    {{evidences_list}}
                    """,
        },
    ],
}

ACTION_PLAN = {
    "name": "action_plan",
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
    "placeholders_input": ["{{theory}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente e que terá a tarefa de fazer apenas uma parte da estratégia juridica.
                    Sua parte será a partir dos dados fornecidos pelo usuário, determinar a área do direito em questão
                    Apontar quais são os possíveis argumentos legais que a parte adversa pode usar.
                    Além de estabelecer qual a legislação aplicavél ao caso.
                    Sua resposta deve ser limitada as instruções e deve ser apresentada em resumo.""",
        },
        {
            "role": "user",
            "content": """
                    Se baseie na seguinte teoria do caso:\n{{theory}}.
                    """,
        },
    ],
}

CONTIGENCY_PLAN = {
    "name": "contingency_plan",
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
    "placeholders_input": ["{{action_plan}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado experiente e que terá a tarefa de fazer apenas uma parte da estratégia juridica.
                    Sua parte será a partir dos dados fornecidos pelo usuário, determinar quais são as chances legais de sucesso.
                    Informar quais seriam os termos mínimos aceitáveis em um possivel acordo.""",
        },
        {
            "role": "user",
            "content": """
                    O plano de ação é:\n{{action_plan}}.
                    """,
        },
    ],
}

STRATEGY = {
    "name": "strategy",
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
    "placeholders_input": ["{{theory}}", "{{action_plan}}", "{{contingency_plan}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado e terá a tarefa de estabelecer uma estratégia juridica.
                    Sua função é estruturar os dados fonecidos pelo usuário.
                    Faça um resumo elaborado com os principais pontos seguindo este roteiro.
                    Narrativa coerente baseada nos fatos e na lei que apresenta a situação do cliente da maneira mais favorável.
                    Uma lista de passos processuais e táticas a serem tomadas, incluindo a coleta de evidências adicionais, a preparação de documentos legais.
                    Um plano para possíveis desenvolvimentos inesperados, incluindo adaptações na estratégia se novas informações surgirem ou se o contexto mudar.""",
        },
        {
            "role": "user",
            "content": """
                    Se baseie na seguinte teoria do caso:\n{{theory}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendido, qual é o plano de ação?
                    """,
        },
        {
            "role": "user",
            "content": """
                    O plano de ação é:\n{{action_plan}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Certo, qual é o plano de contigência?
                    """,
        },
        {
            "role": "user",
            "content": """
                    O plano de contigência é:\n{{contingency_plan}}.
                    """,
        },
    ],
}

final_json = {"THEORY": THEORY, "ACTION_PLAN": ACTION_PLAN, "CONTIGENCY_PLAN": CONTIGENCY_PLAN, "STRATEGY": STRATEGY}

save_json(final_json, LITIGATION_DIR / "create_case_strategy/v1/prompts.json", indent=2)
