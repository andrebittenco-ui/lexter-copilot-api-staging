from lexter_copilot.agents.base import BASE_CHAT_PARAMETERS
from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json

summarize_chat_params = BASE_CHAT_PARAMETERS.copy()
summarize_chat_params.deployment_name = "gpt-4o"

PROPERTY_DESCRIPTION = {
    "name": "dominial_chain_property_deed",
    "chat_parameters": summarize_chat_params.model_dump(),
    "placeholders_input": ["{{document_content}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
            Receba o trecho (chunk) a seguir com a descrição de um imóvel e extraia as seguintes informações necessárias para consolidar a análise da cadeia dominial:

            1. Detalhes da matrícula do imóvel:
                - Código da matrícula (Cód. da matrícula)
                - Cartório de registro com nome completo do cartório (Cartório de registro)
                - Data de abertura da matrícula (Data de abertura da matrícula)
                - Data de emissão da certidão (Data de emissão da certidão)
                - Validade da matrícula (Validade da matrícula)

            2. Detalhes do imóvel:
                - Nome do imóvel (Nome do imóvel)
                - Endereço completo, incluindo cidade específica (Endereço)
                - Área total em m² (Área total)
                - Área construída (Área construída), especificando "Não especificada" caso não haja essa informação
                - Categorização do imóvel (Categorização do imóvel)
                - Número de cadastro ou contribuinte do imóvel (Número de cadastro ou contribuinte do imóvel)
                - Informação sobre georreferenciamento (Possui georreferenciamento), especificando "Não especificado" caso não haja essa informação
                - Informação sobre prenotação (Possui prenotação), especificando "Não especificado" caso não haja essa informação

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
    "chat_parameters": summarize_chat_params.model_dump(),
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

JOIN_SUMMARIZE_PROPERTY_DEED = {
    "name": "join_summarize_property_deed",
    "chat_parameters": summarize_chat_params.model_dump(),
    "placeholders_input": ["{{partial_results}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                Você é um especialista em consolidar resumos de matrículas de imóveis.
                Você irá recebe informações da matrícula, descrição do imóvel e dos atos registrados e deverá consolidar as informações em um único resumo coeso.
                Certifique-se de que o resumo final contenha todas as informações listadas abaixo e que siga esta estrutura pedida:

                1. Detalhes da matrícula do imóvel:
                - Código da matrícula (Cód. da matrícula)
                - Cartório de registro com nome completo do cartório (Cartório de registro)
                - Data de abertura da matrícula (Data de abertura da matrícula)
                - Data de emissão da certidão (Data de emissão da certidão)
                - Validade da matrícula (Validade da matrícula)

                2. Detalhes do imóvel:
                - Nome do imóvel (Nome do imóvel)
                - Endereço completo, incluindo cidade específica (Endereço)
                - Área total em m² (Área total)
                - Área construída (Área construída), especificando "Não especificada" caso não haja essa informação
                - Categorização do imóvel (Categorização do imóvel)
                - Número de cadastro ou contribuinte do imóvel (Número de cadastro ou contribuinte do imóvel)
                - Informação sobre georreferenciamento (Possui georreferenciamento), especificando "Não especificado" caso não haja essa informação
                - Informação sobre prenotação (Possui prenotação), especificando "Não especificado" caso não haja essa informação

                3. Lista de atos e transações: Apresentar em ordem cronológica. Cada entrada deve incluir:
                - Número do registro (R.X ou AV.X) e data
                - Descrição do ato ou transação, detalhando:
                    - As partes envolvidas (nomes completos)
                    - A natureza da transação (ex.: compra e venda, hipoteca, alienação fiduciária, doação)
                    - Valores específicos, caso disponíveis
                    - Área afetada, caso aplicável
                    - Protocolo ou número do documento, se disponível

                4. Último ato analisado: Inclua a última entrada como "Último ato analisado" com a data do ato.

                Estruture o resumo final como uma lista de itens, conforme o exemplo abaixo:

                Exemplo:
                - Cód. da matrícula: 1.234
                - Cartório de registro: 2° Ofício do Registro de Imóveis da Comarca de São Miguel
                - Data de abertura da matrícula: 15/04/2000
                - Data de emissão da certidão: 12/09/2023
                - Validade da matrícula: 30 dias a partir da data de emissão
                - Nome do imóvel: Chácara Bela Vista
                - Endereço: Localizado no Sítio Paraíso, Zona Rural, Município de São Miguel, SP
                - Área total: 60.000m²
                - Área construída: 2.500m²
                - Categorização do imóvel: Rural
                - Número de cadastro ou contribuinte do imóvel: INCRA n° 123 456 789 012-3
                - Possui georreferenciamento: Sim
                - Possui prenotação: Sim, n° 456789

                Atos e Transações:
                - R.1 (15/04/2000): Registro de Compra e Venda onde João da Silva adquiriu o imóvel de Maria Oliveira por R$ 150.000,00.
                - AV.2 (20/06/2002): Averbação de construção residencial no imóvel, com área total de 500m².
                - R.3 (18/08/2005): Cédula de Crédito Rural n° 12345, onde João da Silva hipotecou o imóvel ao Banco do Brasil.
                - AV.4 (12/09/2009): Baixa da hipoteca registrada no R.3, devido à quitação da dívida.
                - R.5 (20/11/2010): Escritura Pública de Doação do imóvel de João da Silva para seu filho, Pedro da Silva.
                - R.6 (01/03/2015): Escritura Pública de Compra e Venda, onde Pedro da Silva vendeu o imóvel para Carla Souza por R$ 350.000,00.
                - AV.7 (18/10/2018): Averbação de retificação de área, corrigindo a área total do imóvel para 60.000m².
                - R.8 (10/02/2020): Cédula de Crédito Bancário n° 67890, onde Carla Souza hipotecou o imóvel ao Banco Itaú.
                - AV.9 (15/04/2023): Baixa da hipoteca registrada no R.8, devido à quitação da dívida.
                - Último ato analisado: AV.9 (15/04/2023).

                Certifique-se de que o resumo final siga esta estrutura e inclua todas as informações listadas acima com clareza e precisão.
                Não deixe nenhuma informação relevante de fora.
            """,
        },
        {
            "role": "user",
            "content": "{{partial_results}}",
        },
    ],
}

final_json = {
    "PROPERTY_DEED_DESCRIPTION": PROPERTY_DESCRIPTION,
    "PROPERTY_DEED_ACTS": PROPERTY_ACTS,
    "JOIN_SUMMARIZE_PROPERTY_DEED": JOIN_SUMMARIZE_PROPERTY_DEED,
}

AGENT_PROMPTS_FPATH = AGENTS_BASE_DIR / "property_deed/summarize/v1/prompts.json"
save_json(final_json, AGENT_PROMPTS_FPATH, indent=2)
