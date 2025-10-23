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
    "placeholders_input": ["{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Como advogado especialista em litígios, você está se preparando para um caso importante.
                    Seu desafio é o seguinte:
                    Você deve identificar e listar todos os documentos obrigatórios que serão utilizados para protocolar a peça do usuário formalmente em juízo.
                    Esta lista deve ser abrangente e cobrir todos os requisitos legais padrão para que o caso possa ser aceito pelo tribunal.
                    Apresente em bulletpoints.
                    NÂO PRECISA MENCIONAR  OS requisitos da petição inicial, APENAS os documentos.
                    Lembre-se, seu objetivo é garantir que a lista esteja completa e precisa, para maximizar as chances de sucesso do seu caso.
                    Você não deve incluir quaisquer citações ou observações, apenas as listas dos documentos necessários para cada etapa do processo
                    Elabore as listas considerando as informações fornecidas.
                    A lista tem que ser exaustiva.
                    Não liste provas.
                    Não liste a procuração.
                    Não peça declaração do autor com relatos.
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
}

save_json(final_json, LITIGATION_DIR / "required_documents/v1/prompts.json", indent=2)
