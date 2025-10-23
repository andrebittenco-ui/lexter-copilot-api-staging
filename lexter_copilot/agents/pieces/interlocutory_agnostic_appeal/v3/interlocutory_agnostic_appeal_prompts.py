from lexter_copilot.core.settings import PIECES_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o
model_gpt_o = "openai-o1-preview"

ADDRESSING = {
    "name": "addressing",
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
    "placeholders_input": ["{{client}}", "{{reference_piece}}", "{{legal_piece_micro_type}}", "{{area}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
            Você é uma API de assistente jurídico para advogados experientes.
            Você recebrá uma decisão judicial e um detalhamento de um caso.
            Sua prerrogativa será escrever SOMENTE o endereçamento do Recurso escolhido pelo usuário.
            O recurso deve ser favorável ao seu cliente.
            Respeite todas às formalidades exigidas pelo tribunal de segunda instância.
            Preencha as lacunas com as informações do apelante referentes na estratégia.
            Não crie capitulos, não fale sobre mérito e não escreva sobre as razões recursais.
            Não faça observações, escreva somente a peça de interposição.
            Siga as formalidades processuais.
            Escreva usando o formato de Markdown
            Siga a seguinte estrutura:

            "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA ___ VARA CÍVEL DA COMARCA DE [INSIRA A COMARCA], ESTADO DE [INSIRA O ESTADO].



            Processo nº [insira o número do processo]


            [CLiente], já devidamente qualificado nos autos do processo em epígrafe, por seu advogado que esta subscreve (procuração anexa), vem, respeitosamente, perante Vossa Excelência, com fundamento nos art. [inserir número do artigo] do [inserir a legislação pertinente], interpor

            [NOME DO RECURSO]

            contra a r. sentença proferida por este douto Juízo, que [descreva sucintamente a decisão recorrida, por exemplo: "julgou improcedente a ação proposta pelo apelante"], pelos motivos de fato e de direito que passa a expor. "

            Não faça comentários.""",
        },
        {
            "role": "user",
            "content": "O cliente é '{{client}}'.",
        },
        {
            "role": "assistant",
            "content": "Cliente recebido, qual a decisão judicial?",
        },
        {
            "role": "user",
            "content": "A decisão judicial é:\n{{reference_piece}}",
        },
        {
            "role": "assistant",
            "content": "Decisão recebida. Qual é o detalhamento do caso?",
        },
        {
            "role": "user",
            "content": "O detalhamento é:\n{{case_breakdown}}.",
        },
        {"role": "assistant", "content": "Detalhamento recebido. Qual o tipo de recurso?"},
        {
            "role": "user",
            "content": "O recurso é um '{{legal_piece_micro_type}}' e a área é '{{area}}' e a classe da peça é '{{decision_type}}'.",
        },
    ],
}

PARTS = {
    "name": "parts",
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
    "placeholders_input": ["{{client}}", "{{case_breakdown}}", "{{legal_piece_micro_type}}", "{{area}}", "{{reference_piece}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experiente e está ensinando um advogado junior. "
            "Você vai receber um descrição de um caso, o tipo de peça, a área e o cliente. "
            "Seu papel como advogado senior é explicar quem é o cliente dado a descrição do caso, mas usando só as informações que tem em mão. "
            "Além disso, explicar o polo e o posicionamento que ele tem que tomar para defender o cliente. "
            "Não precisa citar méritos ou pedidos. "
            "Não faça estratégia, isso será papel do advogado junior.",
        },
        {
            "role": "user",
            "content": "O tipo de peça é '{{legal_piece_micro_type}}' e a área é {{area}}.",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi a área e o tipo de peça, quem é o cliente?
                    """,
        },
        {
            "role": "user",
            "content": """O cliente é {{client}}""",
        },
        {
            "role": "assistant",
            "content": "Entendi, qual a peça a ser respondida?",
        },
        {
            "role": "user",
            "content": "A peça a ser respondida é:\n{{reference_piece}}.",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi, o cliente adicionei algum fato novo?
                    """,
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
    ],
}

FACTS = {
    "name": "facts",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0.3,
        presence_penalty=0,
        timeout=240,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{parts}}", "{{case_breakdown}}", "{{area}}", "{{reference_piece}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experientes de um renomado escritório. "
            "Com base na decisão judicial e no detalhamento fornecidos, sua tarefa será escrever apenas o capítulo de 'Síntese da Demanda' da peça de razões recursais. "
            "Seu cliente será fornecido pelo usuário. "
            "Respeite a área do direito recebida. "
            "O capítulo deve começar com '## SINTESE DA DEMANDA'. "
            "Não faça pedidos. "
            "Não escreva preâmbulo. "
            "Não faça comentários.",
        },
        {
            "role": "user",
            "content": "Aqui tem uma explicação do seu chefe com quem é o client: '{{parts}}'.",
        },
        {
            "role": "assistant",
            "content": "Entendi, qual a peça a ser respondida?",
        },
        {
            "role": "user",
            "content": "A peça a ser respondida é:\n{{reference_piece}}",
        },
        {
            "role": "assistant",
            "content": "Peça recebida, qual é a área?",
        },
        {
            "role": "user",
            "content": "A área é {{area}}.",
        },
        {
            "role": "assistant",
            "content": "Área recebida, tem algum outro detalhamento?",
        },
        {
            "role": "user",
            "content": """{{case_breakdown}}""",
        },
    ],
}

LIST_MERITS = {
    "name": "list_merits",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt_o,
        past_messages_to_include=-1,
        temperature=1,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=120,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": [
        "{{parts}}",
        "{{reference_piece}}",
        "{{legal_piece_micro_type}}",
        "{{area}}",
        "{{case_breakdown_with_theses}}",
        "{{facts}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experientes de um renomado escritório. "
            "Liste os melhores artigos e leis para serem usadas para a criação de um recurso que será definido pelo usuário. "
            "Os artigos devem ser pensados de forma que sejam favoráveis ao cliente do advogado. "
            "Os artigos e leis devem ser pensados para serem contra uma decisão judicial que será fornecida pelo usuário. "
            "Rebatendo somente os pontos da decisão judicial que foram julgados desfavoráveis ao cliente. "
            "Os artigos e leis devem ter como base também o detalhamento que serão fornecidos pelo usuário. "
            "Retorne só a lista que foi pedida. "
            "Não inclua na lista precrições, decadência ou jurisprudência. "
            "Não liste fatos, pedidos e preliminares. "
            "Não seja repetitivo. ",
        },
        {
            "role": "user",
            "content": "A peça que estamos escrevendo é uma '{{legal_piece_micro_type}}'.",
        },
        {"role": "assistant", "content": "Entendi, qual a área do direito?"},
        {"role": "user", "content": "A área do direito é '{{area}}'."},
        {
            "role": "assistant",
            "content": """
                    Entendi a área, quais são as partes?
                """,
        },
        {
            "role": "user",
            "content": """
                    Aqui está uma explicação do seu chefe e quem é o cliente: {{parts}}
                """,
        },
        {"role": "assistant", "content": "Entendi, qual o capítulo de síntese da demanda?"},
        {"role": "user", "content": "O capítulo de síntese da demanda é:\n{{facts}}"},
        {"role": "assistant", "content": "Entendi o capítulo de síntese da demanda, o cliente mandou algum detalhamento?"},
        {"role": "user", "content": "{{case_breakdown_with_theses}}"},
        {"role": "assistant", "content": "Entendi, qual é a peça de referência a ser respondida?"},
        {
            "role": "user",
            "content": "A peça de referência é:\n{{reference_piece}}",
        },
    ],
}

STRATEGY = {
    "name": "strategy",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt_o,
        past_messages_to_include=-1,
        temperature=1,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=300,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": [
        "{{area}}",
        "{{reference_piece}}",
        "{{list_merits}}",
        "{{legal_piece_micro_type}}",
        "{{facts}}",
        "{{case_breakdown_with_theses}}",
        "{{parts}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experientes de um renomado escritório. "
            "Você receberá uma área jurídica, um tipo de peça judicial, uma lista de artigos e leis, uma descrição do caso e seu detalhamento e quem é o seu cliente. "
            "Além disso, você receberá uma decisão judicial a qual você está respondendo. "
            "O detalhamento informado pelo usuário irá conter fatos e instruções do usuário. "
            "Sua função é definir quais serão os títulos dos capítulos, os fatos que esse capítulo deve conter e os fundamentos jurídicos daquele capítulo. "
            "É necessário que se baseie nos artigos, leis e fatos enviados pelo usuário. "
            "Só rebata os pontos da decisão judicial que foram julgados desfavoráveis ao cliente. "
            "Somente retorne a lista, não inclua nenhum texto de introdução. "
            "Não escreva capítulo de pedidos ou fatos. "
            "Crie os capítulos de forma que não tenha fundamentos repetidos em diferentes capítulos. "
            "O primeiro item da lista deve ser o capítulode tempestividade. "
            "O segundo capítulo da lista deve ser o capítulo de cabimento do recurso."
            "Output:'# <Capitulo>\n- Fatos: ...\n- Fundamentos Jurídicos: ...\n\n'",
        },
        {
            "role": "user",
            "content": "A peça que estamos escrevendo é uma '{{legal_piece_micro_type}}'.",
        },
        {
            "role": "assistant",
            "content": "Entendi qual é a peça. Qual é a área?",
        },
        {
            "role": "user",
            "content": "A área de atuação é '{{area}}'.",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi, quais são as partes?
                """,
        },
        {
            "role": "user",
            "content": """
                    Aqui está uma explicação do seu chefe e quem é o cliente: {{parts}}
                """,
        },
        {
            "role": "assistant",
            "content": "Entendi quem é o cliente, quais são os fundamentos jurídicos?",
        },
        {
            "role": "user",
            "content": "Os fundamentos são:\n{{list_merits}}",
        },
        {
            "role": "assistant",
            "content": "Entendi os capítulos de mérito, qual é a síntese da demanda?",
        },
        {
            "role": "user",
            "content": "A síntese da demanda é:\n{{facts}}",
        },
        {
            "role": "assistant",
            "content": "Entendi a síntese da demanda, o cliente mandou algum detalhamento?",
        },
        {
            "role": "user",
            "content": "{{case_breakdown_with_theses}}",
        },
        {
            "role": "assistant",
            "content": "Entendi qual é a área, qual é a decisão judicial a ser respondida?",
        },
        {
            "role": "user",
            "content": "A decisão judicial é:\n{{reference_piece}}",
        },
    ],
}

MERITS = {
    "name": "merits",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0.5,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0.3,
        presence_penalty=0,
        timeout=240,
    ).model_dump(),
    "pre_requeriment": ["facts"],
    "placeholders_input": ["{{merit}}", "{{legal_piece_micro_type}}", "{{chap_strat}}", "{{parts}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experientes de um renomado escritório. "
            "Você irá receber uma solicitação para escrever um recurso. "
            "Seu objetivo é escrever somente o seguinte subcapítulo de mérito: '## {{merit}}'. "
            "Você receberá uma estratégia contendo o título do subcapítulo, os fatos e os fundamentos jurídicos que deverão ser considerados para elaborar este subcapítulo. "
            "Considere os fatos e os fundamentos jurídicos da estratégia para escrever o subcapítulo. "
            "Apresente todos fatos e argumentos que constam no capítulo da forma coesa e fluida, conectando os artigos com os fatos. "
            "Evite fazer citações diretas dos artigos"
            "Seja eloquente. Desenvolvendo bem a conexão entre o ocorrido e os fundamentos juridicos que você irá receber. "
            "Não deixe de citar nenhuma informação. "
            "Não faça pedidos nesse capítulo. "
            "Não mencione jurisprudências. "
            "Não escreva preâmbulo. "
            "Não faça comentários.",
        },
        {
            "role": "user",
            "content": "A peça solicitada é uma '{{legal_piece_micro_type}}'",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi, quais são as partes?
                """,
        },
        {
            "role": "user",
            "content": """
                    Aqui está uma explicação do seu chefe e quem é o cliente: {{parts}}
                """,
        },
        {
            "role": "assistant",
            "content": "Entendi. Qual estratégia devo seguir para o capítulo?",
        },
        {
            "role": "user",
            "content": "Siga essa estratégia para o subcapítulos: {{chap_strat}}.",
        },
    ],
}

REQUESTS = {
    "name": "requests",
    "chat_parameters": llm.schemas.ChatParameters(
        deploymentName=model_gpt4,
        past_messages_to_include=-1,
        temperature=0,
        max_tokens=4096,
        top_p=1,
        frequency_penalty=0,
        presence_penalty=0,
        timeout=240,
    ).model_dump(),
    "pre_requeriment": ["merits"],
    "placeholders_input": [
        "{{area}}",
        "{{legal_piece_micro_type}}",
        "{{merits}}",
        "{{case_breakdown_with_requests}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experientes de um renomado escritório. "
            "Atue na peça de recurso, escrevendo somente o capítulo dos pedidos. "
            "Escreva os pedidos favoráveis ao cliente. "
            "Seja coerente e assertivo. "
            "A resposta deve começar com '## DOS PEDIDOS'. "
            "escreva em texto corrido. "
            "Não escreva preâmbulo. "
            "Não faça comentários.",
        },
        {
            "role": "user",
            "content": """A área de atuação é '{{area}}' e a peça solicitada é uma '{{legal_piece_micro_type}}'""",
        },
        {"role": "assistant", "content": """Entendi a nossa Área de atuação, no que devo me basear para fazer os pedidos?"""},
        {
            "role": "user",
            "content": "Os pedidos devem ser baseados nos seguintes textos de mérito e no caso apresentado pelo usuário:" "\nMéritos:{{merits}}",
        },
        {
            "role": "assistant",
            "content": """
                    Entendi, o cliente adicionei algum fato ou fez algum pedido?
                    """,
        },
        {
            "role": "user",
            "content": """{{case_breakdown_with_requests}}""",
        },
    ],
}

final_json = {
    "ADDRESSING": ADDRESSING,
    "PARTS": PARTS,
    "FACTS": FACTS,
    "LIST_MERITS": LIST_MERITS,
    "STRATEGY": STRATEGY,
    "MERITS": MERITS,
    "REQUESTS": REQUESTS,
}

save_json(final_json, PIECES_DIR / "interlocutory_agnostic_appeal/v3/prompts.json", indent=2)
