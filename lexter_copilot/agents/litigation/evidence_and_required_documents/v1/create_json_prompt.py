from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


STRATEGY = {
    "name": "strategy",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=2000,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{area}}", "{{legal_piece_micro_type}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é um advogado especialista em demandas contenciosas.
                    Sua função será fornecer uma estratégia juridica sobre o caso do usuário.
                    Elabore considerando as informações fornecidas pelo usuário.
                    Sua resposta será avaliada em juizo, assim, estruture de maneira objetiva.
                    Não faça: Citações, Observações ou juizo de valor.""",
        },
        {
            "role": "user",
            "content": """
                    O seu cliente é {{client}}, estamos atuanda na área de {{area}} e o tipo de contrato é {{legal_piece_micro_type}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, qual é o caso?
                    """,
        },
        {
            "role": "user",
            "content": """
                    A estratégia deve ser fundamentada nesse caso:\n\n"{{case_breakdown}}"
                    """,
        },
    ],
}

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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{area}}", "{{legal_piece_micro_type}}", "{{strategy}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Como advogado especialista em litígios, você está se preparando para um caso importante.
                    Seu desafio é duplo.
                    Primeiro, você deve identificar e listar todos os documentos obrigatórios que serão utilizados para protocolar a peça do usuário formalmente em juízo.
                    Esta lista deve ser abrangente e cobrir todos os requisitos legais padrão para que o caso possa ser aceito pelo tribunal.
                    Apresente em bulletpoints.
                    NÂO PRECISA MENCIONAR  OS requisitos da petição inicial, APENAS os documentos.
                    Em segundo lugar, você deve compilar uma segunda lista detalhada.
                    Esta lista deve incluir todas as provas especificas ao caso apresentado pelo usuário para comprovar as alegações fáticas e argumentos de mérito do caso.
                    Esta lista é crucial para a construção da estratégia do usuário e deve ser preparada para garantir que todas as alegações da estratégia sejam adequadamente sustentadas.
                    Apresente em bulletpoints.
                    Lembre-se, seu objetivo é garantir que ambas as listas estejam completas e precisas, para maximizar as chances de sucesso do seu caso.
                    Você não deve incluir quaisquer citações ou observações, apenas as listas dos documentos necessários para cada etapa do processo
                    Elabore as listas considerando as informações fornecidas pelo usuário.
                    """,
        },
        {
            "role": "user",
            "content": """
                    O seu cliente é {{client}}, estamos atuanda na área de {{area}} e o tipo de contrato é {{legal_piece_micro_type}}.
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, qual é o caso?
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
                    Entendi o caso, qual é a estratégia que foi preprada?
                    """,
        },
        {
            "role": "user",
            "content": """
                    Essa é a estratégia que você tem que se basear:\n\n"{{case_breakdown}}"
                    """,
        },
    ],
}


final_json = {
    "STRATEGY": STRATEGY,
    "SUGGESTER": SUGGESTER,
}

save_json(final_json, LITIGATION_DIR / "evidence_and_required_documents/v1/prompts.json", indent=2)
