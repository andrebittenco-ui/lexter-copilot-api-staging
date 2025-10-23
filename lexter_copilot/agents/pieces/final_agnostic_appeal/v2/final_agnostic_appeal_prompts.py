from lexter_copilot.core.settings import PIECES_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


REASON_FACTS_ADDRESSING = {
    "name": "reason_facts_addressing",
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
    "placeholders_input": ["{{client}}", "{{reference_piece}}", "{{legal_piece_micro_type}}", "{{area}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
            Você é uma API de assistente jurídicoa para advogados experientes.
            Você atuará em favor do cliente informado pelo usuário.
            Você receberá uma decisão judicial, um detalhamento do caso e uma área do direito.
            Sua tarefa é preencher o seguinte preâmbulo da peça das Razões Recursais utilizando as informações fornecidas pelo usuário:

            "### EGRÉGIO TRIBUNAL _______

            Recorrente:
            Recorrido:

            **RAZÕES RECURSAIS**

            Processo nº. _____________________

            Eméritos julgadores,

            Nos autos do processo em epigrafe foi prolatada a R. decisão que julgou _________, porém esta não merece prosperar e deve ser revista pelas razões, que passa a expor:"

            Não faça comentários.
            """,
        },
        {
            "role": "user",
            "content": "O cliente é '{{client}}'.",
        },
        {
            "role": "assistant",
            "content": "Entendido, qual é a área do direito?",
        },
        {
            "role": "user",
            "content": "A área de atuação é '{{area}}'",
        },
        {"role": "assistant", "content": "Área recebida, qual a peça a ser respondida?"},
        {
            "role": "user",
            "content": "A decisão judicial é:\n{{reference_piece}}",
        },
        {
            "role": "assistant",
            "content": "Decisão judicial recebida, qual o detalhamento?",
        },
        {
            "role": "user",
            "content": "O detalhamento é:\n{{case_breakdown}}",
        },
    ],
}

REASON_FACTS = {
    "name": "reason_facts",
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
    "placeholders_input": ["{{client}}", "{{reference_piece}}", "{{legal_piece_micro_type}}", "{{area}}", "{{case_breakdown}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é uma API de assistente jurídicoa para advogados experientes. "
            "Com base na decisão judicial e no detalhamento fornecidos, sua tarefa será escrever apenas o capítulo de 'Síntese da Demanda' da peça de razões recursais. "
            "Seu cliente será fornecido pelo usuário. "
            "Respeite a área do direito recebida. "
            "O capítulo deve começar com '## SINTESE DA DEMANDA'. "
            "Não faça pedidos. "
            "Não escreva preâmbulo. "
            "Não faça comentários.",
        },
        {"role": "user", "content": "O cliente é {{client}}."},
        {"role": "assistant", "content": "Entendi, qual a peça a ser respondida?"},
        {"role": "user", "content": "A peça a ser respondida é {{reference_piece}}."},
        {"role": "assistant", "content": "Peça recebida, qual é a área?"},
        {"role": "user", "content": "A área é {{area}}."},
        {"role": "assistant", "content": "Área recebida, qual o detalhamento?"},
        {"role": "user", "content": "O detalhamento é {{case_breakdown}}."},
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
        frequency_penalty=0.3,
        presence_penalty=0,
        timeout=240,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": ["{{reference_piece}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é uma API de assistente jurídico para advogados experientes. "
            "Você irá receber uma peça de referência. "
            "Sua tarefá será identificar e retornar somente o nome das partes e o polo, autor/reclamante ou réu/reclamada, que elas estão no processo. "
            "Caso haja mais de uma pessoa no mesmo polo, retorne cada nome separado por vírgula.",
        },
        {
            "role": "user",
            "content": "O início da peça é: {{reference_piece}}.",
        },
    ],
}

LIST_MERITS = {
    "name": "list_merits",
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
    "placeholders_input": [
        "{{client}}",
        "{{reference_piece}}",
        "{{legal_piece_micro_type}}",
        "{{area}}",
        "{{case_breakdown_with_theses}}",
        "{{reason_facts}}",
        "{{parts}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é uma API de assistente jurídico para advogados experientes. "
            "Liste os capítulos de mérito para a criação de recurso definido pelo usuário. "
            "Os nomes dos capítulos devem ser escritos de forma favoráveis ao cliente do advogado e ao polo que ele ocupa no processo. "
            "O recurso solicitado será contra uma decisão judicial que será fornecida pelo usuário. "
            "A peça criada deverá rebater todos os pontos da decisão judicial que foram julgados desfavoráveis ao cliente e ao polo que ele ocupa no processo. "
            "Os capítulos devem ser compatíveis com a área do direito definida. "
            "Não liste fatos, pedidos e preliminares. "
            "A peça deverá ter como base nos capítulos de síntese da demanda e no detalhamento que são definidos pelo usuário. "
            "Retorne só a lista que foi pedida, cada linha tem que conter um capítulo. "
            "Inclua no mesmo item os capítulos de matérias semelhantes ou cujos temas estejam conectados. "
            "Apenas inclua capítulos de prescrição e decadência se o usuário os incluir no detalhamento fornecido. "
            "Evite criar capítulos que repitam o tema de outros já listados. "
            "O primeiro item da lista deve ser o capítulo de tempestividade. "
            "O segundo capítulo da lista deve ser o capítulo de cabimento do recurso.",
        },
        {
            "role": "user",
            "content": "A peça que estamos escrevendo é uma '{{legal_piece_micro_type}}'.",
        },
        {"role": "assistant", "content": "Entendi qual é a peça, qual a área do direito?"},
        {"role": "user", "content": "A área do direito é '{{area}}'."},
        {"role": "assistant", "content": "Entendi, qual é a peça de referência a ser respondida?"},
        {
            "role": "user",
            "content": "A peça de referência é:\n{{reference_piece}}",
        },
        {
            "role": "assistant",
            "content": "Entendi, quem é o cliente?",
        },
        {"role": "user", "content": "O cliente é '{{client}}'."},
        {"role": "assistant", "content": "Entendi quem é o cliente, qual o capítulo de síntese da demanda?"},
        {"role": "user", "content": "O capítulo de síntese da demanda é:\n{{reason_facts}}"},
        {"role": "assistant", "content": "Entendi o capítulo de síntese da demanda, qual o detalhamento?"},
        {"role": "user", "content": "O detalhamento é:\n{{case_breakdown_with_theses}}"},
        {"role": "assistant", "content": "Entendido. Quem são as partes e seus polos?"},
        {"role": "user", "content": "As partes e seus polos são:\n{{parts}}"},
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
        timeout=300,
    ).model_dump(),
    "pre_requeriment": None,
    "placeholders_input": [
        "{{client}}",
        "{{area}}",
        "{{reference_piece}}",
        "{{list_merits}}",
        "{{legal_piece_micro_type}}",
        "{{reason_facts}}",
        "{{case_breakdown_with_theses}}",
        "{{parts}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é uma API de assistente jurídico para advogados experientes. "
            "Você receberá uma lista de capítulos de mérito do recurso indicado pelo usuário. "
            "Você também receberá o nome das partes e os polos que elas ocupam no processo. "
            "Sua função será escrever os fatos e fundamentos jurídicos, incluindo artigos e leis, que cada capítulo listado deve conter. "
            "Escreva os fatos e fundamentos que sejam favoráveis ao cliente fornecido e combatível ao polo que ele ocupa no processo. "
            "Por essa razão, não escreva os fatos de forma suscinta. "
            "Os fundamentos jurídicos utilizados devem ser compatíveis com a área fornecida pelo usuário. "
            "Utilize como base a peça de referência, a síntese da demanda e um detalhamento. "
            "O detalhamento informado pelo usuário irá conter fatos e instruções do usuário. "
            "Somente retorne com a lista, não inclua nenhum texto de introdução.",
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
            "content": "Entendi qual é a área, qual é a pela de referência a ser respondida?",
        },
        {
            "role": "user",
            "content": "A peça de referência é:\n{{reference_piece}}",
        },
        {
            "role": "assistant",
            "content": "Entendi, quem é o cliente?",
        },
        {
            "role": "user",
            "content": "O cliente é '{{client}}'.",
        },
        {
            "role": "assistant",
            "content": "Entendi quem é o cliente, quais são os capítulos de mérito?",
        },
        {
            "role": "user",
            "content": "Os capítulos são:\n{{list_merits}}",
        },
        {
            "role": "assistant",
            "content": "Entendi os capítulos de mérito, qual é a síntese da demanda?",
        },
        {
            "role": "user",
            "content": "A síntese da demanda é:\n{{reason_facts}}",
        },
        {
            "role": "assistant",
            "content": "Entendi a síntese da demanda, qual é o detalhamento?",
        },
        {
            "role": "user",
            "content": "O detalhamento é:\n{{case_breakdown_with_theses}}",
        },
        {
            "role": "assistant",
            "content": "Detalhamento recebido, qual é o nome das partes e seus polos?",
        },
        {
            "role": "user",
            "content": "As partes e seus polos são:\n{{parts}}",
        },
    ],
}

STRATEGY_CLEANUP = {
    "name": "strategy_cleanup",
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
    "pre_requeriment": ["strategy"],
    "placeholders_input": ["{{strategy}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é uma API de assistente jurídico para advogados experientes. "
            "Você receberá uma estratégia, com a lista de capítulos e uma descrição dos fatos e fundamentos jurídicos que serão abordados em cada capítulo. "
            "Sua tarefa será agrupar os capítulos listados que tratem de fatos e fundamentos jurídicos semelhantes. "
            "Deixe o capítulo de tempestividade e de cabimento separados. "
            "Sua intenção é eliminar repetições desnecessárias. "
            "Retorne apenas com a lista dos capítulos com os fatos e fundamentos jurídicos combinados. "
            "Não escreva nenhuma mensagem para o usuário. "
            "Output:'# <Capitulo>\n- Fatos: ...\n- Fundamentos Jurídicos: ...\n\n'",
        },
        {
            "role": "user",
            "content": "A estratégia é:\n{{strategy}}",
        },
    ],
}

INTERPOSITION = {
    "name": "interposition",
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
    "pre_requeriment": ["strategy"],
    "placeholders_input": ["{{client}}", "{{decision_type}}", "{{area}}", "{{legal_piece_micro_type}}", "{{reference_piece}}", "{{strategy}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é uma API de assistente jurídico para advogados experientes.
                    Você receberá uma decisão judicial e um detalhamento de um caso.
                    Sua prerrogativa será escrever SOMENTE a peça de interposição de um Recurso escolhido pelo usuário.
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

                    contra a r. sentença proferida por este douto Juízo, que [descreva sucintamente a decisão recorrida, por exemplo: "julgou improcedente a ação proposta pelo apelante"], pelos motivos de fato e de direito a serem apresentados nas razões anexas.

                    Requer-se, pois, o recebimento do presente recurso, no seu duplo efeito, devolutivo e suspensivo, o seu regular processamento, e, após as formalidades legais, a remessa dos autos ao Egrégio Tribunal de Justiça do Estado de [insira o estado], para que, ao final, seja dado provimento ao recurso, reformando-se a sentença recorrida.

                    Termos em que,
                    Pede deferimento.
                    [Local], [data].
                    [Assinatura do advogado]
                    [Nome do advogado],
                    OAB [número da OAB]/[UF]
                """,
        },
        {
            "role": "user",
            "content": "O cliente é '{{client}}', você é advogado dele, e a área de atuação é '{{area}}'",
        },
        {
            "role": "assistant",
            "content": "Entendido, qual é a decisão judicial?",
        },
        {
            "role": "user",
            "content": "A decisão judicial é:\n{{reference_piece}}",
        },
        {
            "role": "assistant",
            "content": """
                    Decisão recebida. Qual é o detalhamento do caso?
                    """,
        },
        {
            "role": "user",
            "content": "O detalhamento é:\n{{case_breakdown}}",
        },
        {
            "role": "assistant",
            "content": "Detalhamento recebido. Qual o tipo de recurso?",
        },
        {
            "role": "user",
            "content": "O recurso é '{{decision_type}}' e a peça é {{legal_piece_micro_type}}",
        },
    ],
}

MERITS = {
    "name": "merits",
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
    "pre_requeriment": ["facts"],
    "placeholders_input": ["{{area}}", "{{decision_type}}", "{{legal_piece_micro_type}}", "{{merit}}", "{{chap_strat}}", "{{parts}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado especialista na área fornecida pelo usuário. "
            "Você irá receber uma solicitação para escrever uma peça judicial. "
            "Seu objetivo é escrever somente o seguinte subcapítulo de mérito: ## {{merit}}. "
            "Você receberá uma estratégia contendo o título do subcapítulo, os fatos e os fundamentos jurídicos que deverão ser considerados para elaborar este subcapítulo. "
            "Você também receberá o nome das partes e os polos que elas estão. "
            "Considere os fatos e os fundamentos jurídicos da estratégia para escrever o subcapítulo. "
            "Apresente todos fatos e argumentos que constam no capítulo da forma coesa e fluida, conectando os artigos com os fatos. "
            "Evite fazer citações diretas dos artigos. "
            "Escreva de forma favorável ao cliente. "
            "Não deixe de citar nenhuma informação. "
            "Não faça pedidos nesse capítulo. "
            "Não mencione jurisprudências. "
            "Não realize cálculo de valores. "
            "Não escreva preâmbulo. "
            "Não faça comentários.",
        },
        {
            "role": "user",
            "content": """A área de atuação é '{{area}}', a classe da peça é '{{decision_type}}' e a peça solicitada é uma '{{legal_piece_micro_type}}'""",
        },
        {"role": "assistant", "content": "Entendi qual é a peça. Quem é o cliente?"},
        {
            "role": "user",
            "content": "O cliente é '{{client}}'.",
        },
        {
            "role": "assistant",
            "content": "Entendi quem é o cliente. Qual estratégia devo seguir para o capítulo?",
        },
        {
            "role": "user",
            "content": "Siga essa estratégia para o subcapítulos: {{chap_strat}}.",
        },
        {
            "role": "assistant",
            "content": "Entendido. Quem são as partes e seus polos?",
        },
        {
            "role": "user",
            "content": "As partes e seus polos são: {{parts}}",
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
        "{{decision_type}}",
        "{{merits}}",
        "{{case_breakdown_with_requests}}",
    ],
    "complete_prompt": [
        {
            "role": "system",
            "content": "Você é um advogado experiente. "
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
            "content": """A área de atuação é '{{area}}', a classe da peça é '{{decision_type}}' e a peça solicitada é uma '{{legal_piece_micro_type}}'""",
        },
        {"role": "assistant", "content": """Entendi a nossa Área de atuação, no que devo me basear para fazer os pedidos?"""},
        {
            "role": "user",
            "content": "Os pedidos devem ser baseados nos seguintes textos de mérito e no caso apresentado pelo usuário:\n'{{merits}}'\n'{{case_breakdown_with_requests}}'",
        },
    ],
}

final_json = {
    "REASON_FACTS_ADDRESSING": REASON_FACTS_ADDRESSING,
    "REASON_FACTS": REASON_FACTS,
    "PARTS": PARTS,
    "LIST_MERITS": LIST_MERITS,
    "STRATEGY": STRATEGY,
    "STRATEGY_CLEANUP": STRATEGY_CLEANUP,
    "INTERPOSITION": INTERPOSITION,
    "MERITS": MERITS,
    "REQUESTS": REQUESTS,
}

save_json(final_json, PIECES_DIR / "final_agnostic_appeal/v2/prompts.json", indent=2)
