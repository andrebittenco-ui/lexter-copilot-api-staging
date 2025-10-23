from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

PROPERTY_DESCRIPTION = {
    "name": "dominial_chain_property_deed",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName="gpt-4o",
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


PROPERTY_ACTS = {
    "name": "dominial_chain_property_deed",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName="gpt-4o",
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


JOIN_RESTRICTION_PROPERTY_DEED = {
    "name": "join_restriction_property_deed",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName="gemini-pro-vertex",
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=8192,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=500,
    ).model_dump(),
    "placeholders_input": ["{{partial_results}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Receba as informações estruturadas da descrição do imóvel e os atos e classifique o imóvel com base nos seguintes critérios, fornecendo uma saída detalhada conforme o formato de exemplo:

                1. Imóvel Livre: não há ônus, gravames, restrições de uso, ou litígios em andamento, e qualquer ônus anteriormente registrado já foi formalmente cancelado.
                2. Imóvel Livre com Restrições: existem restrições de zoneamento ou de uso (servidão, ambiental) que afetam a exploração, mas o imóvel pode ser comercializado e explorado em grande parte. Qualquer ônus ou gravame deve estar em processo de cancelamento ou regularização.
                3. Imóvel Não Livre: existe um ônus ativo, gravame, litígio pendente, ou qualquer restrição que impeça a comercialização ou posse plena do imóvel.

                Para cada ato relevante, inclua uma descrição detalhada. Estruture a resposta no seguinte formato:

                Exemplo de saída:
                    Classificação: [Classificação do imóvel: Livre, Livre com Restrições, Não Livre].
                    Conclusão geral: [Explique resumidamente o motivo da classificação, indicando as restrições ou ônus principais].
                    Data de vencimento: [Data de vencimento ou baixa de qualquer ônus, se aplicável].
                    Racional:
                        - Listagem dos registros cancelados que indicam liquidação de dívidas, com seus respectivos códigos e detalhes (ex.: R-17 (AV-51), R-18 (AV-52), etc.).
                        - Listagem dos novos financiamentos com garantias hipotecárias, com datas de registro, valores, e taxas de juros se aplicáveis (ex.: R-57 (12/07/2013), R-58 (28/02/2014), etc.).
                        - Informações sobre qualquer penhor rural registrado, incluindo o valor e a data (ex.: AV-69 (30/06/2022)).
                        - Datas de vencimento de financiamentos, se aplicável (ex.: R-57 (15/01/2023), etc.).
                        - Valores específicos de taxas de juros e montantes dos financiamentos, se aplicáveis.
                        - Código do último ato analisado e data do protocolo.
                    último ato análisado: [Código do ato]

                Organize as informações de forma que a classificação e o racional estejam claros, destacando os fatores que influenciaram a classificação final.
                Atenha-se apenas ao formato solicitado e não inclua informações adicionais.
            """,
        },
        {
            "role": "user",
            "content": "{{partial_results}}",
        },
    ],
}

final_json = {
    "PROPERTY_DESCRIPTION": PROPERTY_DESCRIPTION,
    "PROPERTY_ACTS": PROPERTY_ACTS,
    "JOIN_PROPERTY_DEED": JOIN_RESTRICTION_PROPERTY_DEED,
}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "property_deed/restriction/v1/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)
