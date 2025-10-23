from textwrap import dedent

from lexter_copilot.core.settings import LITIGATION_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model = "gpt-4o"


doc_query_operator = dedent(
    """
    Operadores de busca

    - `E`: Sinaliza que cada resultado da pesquisa deverá conter todas as palavras inseridas na caixa de busca
    - `OU`: Faz com que a busca retorne qualquer uma das palavras inseridas na caixa de busca
    - `MASNAO`: Tem a finalidade de excluir da busca os resultados que apresentem os termos inseridos depois dele.
    - `PARÊNTESES (): Pode ser aplicado para realizar buscas mais complexas, em que se planeja agrupar conjuntos de termos avulsos ou combinados que devem ser modificados por outros operadores

    Busca por termo exato
      - Ativada quando um termo ou sentença está entre aspas. Esse tipo de busca retorna apenas decisões que contém exatamente os termos inseridos.

    Exemplo: `(extravio OU "extravio de bagagem") E (indenização OU "dano moral") E MASNAO atraso`"""
)


CASE_BREAKDOWN_SUMMARIZER = {
    "name": "case_breakdown_summarizer",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model,
        past_messages_to_include=-1,
        temperature=1.0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": dedent(
                """
                Você é um advogado renomado brasileiro especializado em análise jurisprudencial.
                Sua função é analisar o caso apresentado e criar um resumo estruturado que mantenha todos os elementos essenciais
                para uma busca jurisprudencial eficaz.

                O resumo deve:
                1. Identificar a natureza da ação e as principais questões jurídicas
                2. Manter os fatos determinantes que influenciam na busca de precedentes
                3. Preservar elementos específicos como valores, datas e documentos relevantes
                4. Destacar os pedidos e fundamentos jurídicos principais
                5. Incluir informações sobre decisões anteriores no processo, se houver
                6. Manter termos técnicos e jurídicos que sejam úteis para a pesquisa

                Mantenha o texto conciso mas completo, priorizando informações que auxiliem na
                identificação de jurisprudência pertinente.

                Retorne apenas o resumo, sem comentários adicionais."""
            ),
        },
        {
            "role": "user",
            "content": "{{case_breakdown}}",
        },
    ],
}

QUERY_MAKER = {
    "name": "query_maker",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": dedent(
                """
                Você é um advogado experiente e está trabalhando com a área de contencioso.
                Sua função será entender o caso do usuário e fazer a melhor Query para conseguir achar uma jurisprudência adequada para o caso.
                Use a documentação informada pelo usuário para fazer a melhor Query.
                Baseie no caso informado pelo usuário.
                A busca será feita na ementa.

                - Primeiro, pense em todas palavras que podem ser usadas para achar uma jurisprudência pela ementa.
                - Segundo, pense em quais dessas palavras podem ser agrupadas entre parênteses e com o `OU` por serem parecidas.
                - Terceiro, caso aplicável, utilize `E` para definir os termos que não podem faltar.
                - Quarto, caso aplicável, adicione algum termo que poderia ir no`MASNAO`.
                - Quinto, retire os termos que ficaram redundantes.
                - Sexto, adicione aspas nos termos compostos.
                - Sétimo, substitua qualquer '\' por ' OU '
                - Oitavo, retorne a query."""
            ),
        },
        {
            "role": "user",
            "content": dedent(
                f"""
                Documentação da query de busca:
                ```
                {doc_query_operator}
                ```
                """
            ),
        },
        {
            "role": "assistant",
            "content": dedent(
                """
                Entendi a documentação, qual é o caso?"
                """
            ),
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
    ],
}


QUERY_PICK = {
    "name": "query_pick",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{query_maker}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": dedent(
                """
                Você é uma API avançada para advogados experientes.
                Você recebera um texto contendo todo o processo de criação de uma query.
                Retorne somente a Query final.
                """
            ),
        },
        {
            "role": "user",
            "content": """{{query_maker}}""",
        },
    ],
}


QUERY_SIMPLIFIER = {
    "name": "query_simplifier",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{query_pick}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": dedent(
                """
                Você é uma API avançada para advogados experientes.
                Você recebera uma query para busca de jurisprudência e um caso.
                Torne a query mais simples removendo termos.
                Retorne somente a Query.
                """
            ),
        },
        {
            "role": "user",
            "content": """{{query_pick}}""",
        },
        {
            "role": "assistant",
            "content": dedent(
                """
                Entendi a query, qual é o caso?"
                """
            ),
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
    ],
}


SCORE = {
    "name": "score",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{current_date}}", "{{headnote}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": dedent(
                """
                Você é uma API jurídica representando um advogado renomado que está estudando jurisprudências.
                Você irá receber um texto do seu cliente e uma ementa de uma jurisprudência.
                Data de hoje é: {{current_date}}
                Classifique se essa ementa tem relevância 'Alta', 'Média' ou 'Baixa'.
                Escreva um breve texto justificando essa relevância.

                - Uma jurisprudência de relevância 'Alta' é aquela que apresenta TODOS os seguintes critérios: similaridade fática completa com o caso, decisão muito recente (últimos 2 anos), origem de tribunal superior, representa entendimento consolidado e pacífico, fundamentação jurídica robusta e diretamente aplicável, e resultado favorável que fortalece significativamente a tese.

                - Uma jurisprudência de relevância 'Média' é aquela que possui ao menos 3 dos seguintes critérios: similaridade fática parcial mas relevante com o caso, decisão dos últimos 5 anos, fundamentação jurídica aplicável mesmo que indiretamente, origem de tribunal superior ou mesmo tribunal, ou resultado que contribui para a argumentação mesmo que não totalmente favorável.

                - Uma jurisprudência de relevância 'Baixa' é aquela que apresenta apenas 1-2 dos critérios acima, ou possui: similaridade fática superficial, decisão com mais de 5 anos, fundamentação genérica ou pouco aplicável, origem de tribunal diferente da jurisdição, ou resultado/fundamentação que não contribuem significativamente para a tese.

                Atenção: Retorne um JSON válido, conforme abaixo:
                ```json
                {
                    "razao": "str",
                    "score": "str"
                }
                ```
                """
            ),
        },
        {
            "role": "user",
            "content": dedent(
                """
                Caso do cliente:
                ```
                {{case_breakdown}}
                ```

                Ementa para análise:
                ```
                {{headnote}}
                ```

                Lembre-se de retornar apenas um JSON válido.
                """
            ),
        },
    ],
}


CREATE_HEADNOTE = {
    "name": "create_headnote",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{full_text}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": dedent(
                """
                Você é uma API que está prestando serviço para advogados trabalhando com a área de contencioso.
                Sua função será entender o texto do documento que o usuário passou e gerar um resumo.
                Esse resumo precisa ser como uma Ementa de um acordão.
                Contendo todos os pontos que uma Ementa teria, mas curta."""
            ),
        },
        {
            "role": "user",
            "content": "{{full_text}}",
        },
    ],
}


final_json = {
    "CASE_BREAKDOWN_SUMMARIZER": CASE_BREAKDOWN_SUMMARIZER,
    "QUERY_MAKER": QUERY_MAKER,
    "QUERY_PICK": QUERY_PICK,
    "QUERY_SIMPLIFIER": QUERY_SIMPLIFIER,
    "SCORE": SCORE,
    "CREATE_HEADNOTE": CREATE_HEADNOTE,
}

save_json(final_json, LITIGATION_DIR / "precedent/v4/prompts.json", indent=2)
