from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

DOMINIAL_CHAIN_PROPERTY_DESCRIPTION = {
    "name": "dominial_chain_property_deed",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=llm_enums.InputModel.GPT_4o,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "placeholders_input": ["{{document_content}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
            Receba o trecho (chunk) a seguir com a descrição de um imóvel e extraia as seguintes informações necessárias para consolidar a análise da cadeia dominial:

            - Descrição Básica do Imóvel: [Descrição geral do imóvel, se houver]
            - Localização: [Localização detalhada, como endereço ou referências geográficas]
            - Área: [Área em m², se disponível]

        """,
        },
        {
            "role": "user",
            "content": "{{document_content}}",
        },
    ],
}


DOMINIAL_CHAIN_PROPERTY_ACTS = {
    "name": "dominial_chain_property_deed",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=llm_enums.InputModel.GPT_4o,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "placeholders_input": ["{{document_content}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
        Receba o trecho (chunk) a seguir de uma matrícula imobiliária com um ou mais atos registrados e extraia as seguintes informações necessárias para consolidar a análise da cadeia dominial:

            - Código do Ato: [Identificação do ato, como "R-1", "AV-5", etc.]
            - Data do Ato: [Data do registro ou averbação do ato, formato DD/MM/YY]
            - Tipo do Ato: [Especificação do tipo do ato, como hipoteca, penhora, transferência, etc.]
            - Parte Originadora: [Nome da parte que iniciou o ato, ex.: "Banco XYZ"]
            - Parte Destinatária: [Nome da parte destinatária do ato, ex.: "João Silva"]
            - Outras Partes Envolvidas: [Outros envolvidos, se houver]
            - Valores Envolvidos: [Valores monetários associados ao ato, se houver]
            - Datas de Vencimento: [Data de vencimento do ato ou compromisso, se aplicável]
            - Proprietários Atuais: [Nomes dos atuais proprietários, se o chunk contiver essa informação]

        Obversações:
            - As informações extraídas de cada ato devem ser organizadas em uma lista não numerada, com cada item em uma linha separada.
            - Não invente informações que não estão presentes no chunk.
            - Se houver mais de um ato no chunk, extraia as informações de cada ato separadamente.
            - É possível que haja algum erro no OCR no início do ato, caso o Ato não inicie com AV ou R, coloque o código como [AV|R]-[Número do ato].

        """,
        },
        {
            "role": "user",
            "content": "{{document_content}}",
        },
    ],
}


JOIN_DOMINIAL_CHAIN_PROPERTY_DEED = {
    "name": "join_dominial_chain_property_deed",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName="gemini-pro-vertex",
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=16384,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "placeholders_input": ["{{partial_results}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
            Você é um assistente jurídico especializado em consolidar análises da cadeia dominial de matrículas imobiliárias.
            Você irá receber uma decrição inicial do imóvel, seguida de uma lista de atos registrados na matrícula.
            Atualize a informação de Proprietários Atuais com base nos atos registrados, se necessário.
            Para a cadeia dominial, apenas organize os atos pela numeração.
            Por fim, adicione uma conclusão final com base nas informações extraídas.

            Examplo de estrutura final:

            1. Descrição Inicial do Imóvel:

                Descrição Básica: [Descrição do imóvel]
                Localização: [Localização do imóvel]
                Proprietários Atuais: [Proprietários atuais]
                Área: [Área em m²]
                Registro Anterior: [Registro anterior, se houver]

            2. Cadeia Dominial:

                [Código do ato] (Data: [DD/MM/YY])
                    - Tipo do Ato: [Tipo do ato]
                    - Parte Originadora: [Parte originadora]
                    - Parte Destinatária: [Parte destinatária]
                    - Outras Partes Envolvidas: [Se houver]
                    - Valores Envolvidos: [Valores]
                    - Datas de Vencimento: [Datas, se houver]

            Repita para cada ato relevante, organizando em ordem cronológica.

            3. Conclusão Final: Crie uma conclussão final com base na cadeia dominial, destacando informações relevantes ou observações importantes.
            Assim como o valor final do imóvel, se aplicável.

            Observações:
                - Escreva cada um dos atos, não resuma em um único texto.
            """,
        },
        {
            "role": "user",
            "content": "{{partial_results}}",
        },
    ],
}

final_json = {
    "DOMINIAL_CHAIN_PROPERTY_DESCRIPTION": DOMINIAL_CHAIN_PROPERTY_DESCRIPTION,
    "DOMINIAL_CHAIN_PROPERTY_ACTS": DOMINIAL_CHAIN_PROPERTY_ACTS,
    "JOIN_DOMINIAL_CHAIN_PROPERTY_DEED": JOIN_DOMINIAL_CHAIN_PROPERTY_DEED,
}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "property_deed/dominial_chain/v1/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)
