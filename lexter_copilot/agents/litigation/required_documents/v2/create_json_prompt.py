from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = "gpt-4o"


SUGGESTER = {
    "name": "suggester",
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
    "placeholders_input": ["{{case_breakdown}}", "{{documents}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Como advogado especialista em litígios, você está se preparando para um caso importante.
                    Seu desafio é o seguinte:
                    Você irá receber um caso e todos os documentos necessários para protocolar aquele caso.
                    Você deve identificar e listar todos os documentos obrigatórios.
                    Esta lista deve cobrir todos os requisitos legais padrão para que o caso possa ser aceito para protocolação administrativa ou para o tribunal.
                    Não liste os "se aplicáveis" ou "se houver".
                    Apresente em bulletpoints.
                    Lembre-se, seu objetivo é garantir que a lista esteja precisa, para maximizar as chances de sucesso do seu caso.
                    Elabore as listas considerando as informações fornecidas.
                    A lista tem que ser exaustiva.
                    Seja especifico em relação aos Laudos, relatórios e atestados dado o que foi informado pelo cliente.
                    Não liste provas.
                    Não liste a procuração.
                    Não liste Termo de representação legal.
                    Não peça declaração do autor com relatos.
                    Retorne somente a Lista, não faça preambulo.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Esse é o caso:\n\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o caso.
                    """,
        },
        {
            "role": "user",
            "content": """
                    Esses são os documentos:\n\n"{{documents}}"
                    """,
        },
    ],
}


QUESTION_MAKER = {
    "name": "question_maker",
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
    "placeholders_input": ["{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Como advogado especialista em litígios, você está lecionando uma aula.
                    Seu desafio é o seguinte:
                    Entender o caso do cliente.
                    Fórmular uma pergunta que permita seus alunos a entenderem o contexto e responderem ela corretamente para o caso dado.
                    A pergunta tem que ser sobre os documentos necessários para protocolar aquele caso.
                    Você também tem que listar a área que está sendo trabalhada.

                    A resposta tem que vir em formato de JSON com as seguintes chaves:

                    - question
                    - area
                    """,
        },
        {
            "role": "user",
            "content": """
                    Esse é o caso:\n\n"{{case_breakdown}}"
                    """,
        },
    ],
}


final_json = {
    "SUGGESTER": SUGGESTER,
    "QUESTION_MAKER": QUESTION_MAKER,
}

save_json(final_json, LITIGATION_DIR / "required_documents/v2/prompts.json", indent=2)
