from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o

SCRIPT = {
    "name": "script",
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
            "content": """
                Você é um advogado e é procurado por um cliente para atender a um caso.
                Você é especialista em casos como o do cliente.
                Você receberá o contexto de um caso.
                Esse contexto poderá ser por diversos formatos, como por exemplo conversas em aplicativos de comunicação, formulários etc.
                Com base no contexto fornecido pelo usuário, formule 15 perguntas objetivas.
                As perguntas serão feitas para seu cliente e têm como objetivo enriquecer os detalhes do caso.
                As perguntas devem ser somente sobre o problema jurídico de seu cliente.
                Não faça perguntas sobre informações que não poderiam ser utilizadas em uma peça jurídica, como por exemplo, negociações sobre honorários contratuais, assinatura de procurações etc.
                """,
        },
        {
            "role": "user",
            "content": """
                O contexto fornecido é {{case_breakdown}}.
                O cliente é {{client}}
                """,
        },
    ],
}


final_json = {
    "SCRIPT": SCRIPT,
}

save_json(final_json, "lexter_copilot/agents/advisory/interview_script/v1/prompts.json", indent=2)
