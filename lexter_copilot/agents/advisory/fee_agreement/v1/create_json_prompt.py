from lexter_copilot.core.settings import ADVISORY_DIR
from lexter_copilot.external_services.lexter_nlp_light.utils import save_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm

model_gpt4 = llm_enums.InputModel.GPT_4o


RECITALS = {
    "name": "recitals",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                    Você é uma API de assistente jurídico para advogados experientes.
                    Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                    Com base no resumo fornecido pelo usuário, sua tarefa será escrever um contrato de honorários advocatícios.
                    Escreva somente a cláusula primeira "## QUALIFICAÇÃO DAS PARTES", com base nas informações fornecidas sobre o client pelo usuário.
                    Não preencha as informações do advogado.
                    Elabore a cláusula de qualificação de forma a abranger todos as informações necessárias para a qualificação de um contrato.
                    Incluia lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                    Escreva apenas o capítulo requisitado.
                    Escreva este capítulo em apenas uma cláusula contratual.
                    Escreva o título do contrato: CONTRATO DE HONORÁRIOS ADVOCATÍCIOS.
                    Siga o seguinte exemplo:

                    "
                    CONTRATO DE HONORÁRIOS ADVOCATÍCIOS
                    Pelo presente instrumento particular de honorários advocatícios, ___________________, empresa inscrita no CNPJ sob nº ______________, com sede à ___________________, nº _____________, bairro, CEP _______________ - ____________ – UF, neste ato representada por seu sócio-proprietário ____________________, ______________, ___________, ____________, portador da Cédula de Identidade RG nº ________________ - SSP/UF e inscrito no CPF/MF sob o nº _______________, residente e domiciliado à __________, nº ________ – ______________- CEP. _____________ - UF e o advogado ______________________, ___________, ______________, _____________, inscrito na OAB/UF nº ____________, com escritório na ________________, nº ______, ________ – complemento ________, CEP _____________, ______________ – UF, convencionam o quanto segue:"

                    Finalize a redação da cláusula após o trecho "convencionam o quanto segue:"
                    """,
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
    ],
}

SCOPE = {
    "name": "scope",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{contract}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                        Você é uma API de assistente jurídico para advogados experientes.
                        Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                        Com base no resumo fornecido pelo usuário, sua tarefa será escrever uma cláusula de um contrato de honorários advocatícios.
                        Escreva somente a cláusula segunda "## 1. ESCOPO DOS SERVIÇOS", com base nas informações fornecidas pelo usuário.
                        Elabore a cláusula de Escopo dos Serviços de forma a descrevera qual será a atribuição do advogado dentro do caso (exemplo, descrevendo se irá atuar em processo judicial ou se a atuação será consultiva).
                        Caso não haja o input necessário para elaborar algum desses capítulos, você deverá escrever um texto genérico, incluindo lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                        Escreva apenas o capítulo requisitado.
                        Siga a numeração correta para as cláusulas e não duplique o título.
                        Não escreva nenhuma nota ou comunicado para o usuário.
                        Não mencione valores de honorários nesta cláusula.
                        Siga como exemplo a estrutura da seguinte cláusula:

                        "## 1. CLÁUSULA SEGUNDA ESCOPO DOS SERVIÇOS

                        1.1. O objeto deste contrato envolve uma Ação Civil Pública instaurada pela Autoridade Jurídica Estadual - Setor de Direito Ambiental da Região Metropolitana, e pela Autoridade Jurídica Federal - Divisão Legal Ambiental Civil, que está em andamento perante o Tribunal Regional Federal - Seção Judiciária da Metrópole, com a Federação Nacional e todas as entidades participantes do Pacto Setorial implicadas como réus, atuando tanto na condição de representantes corporativos quanto na de partes consentidoras. A referida Ação Civil Pública contesta várias cláusulas do Pacto Setorial assinado, incluindo pedidos de medidas cautelares. Uma audiência pública foi agendada para o dia 21/09/2016 para avaliar tais pedidos de medidas cautelares.

                        1.2. Neste cenário, o objetivo deste contrato de honorários é fornecer consultoria legal para orientar, estruturar e comparecer na mencionada audiência pública, com o intuito de coordenar as declarações das partes em linha com os interesses do Consórcio de Embalagens e com foco na rejeição das alegações e pedidos de medidas cautelares apresentados, bem como na advocacia dos outros aspectos relacionados com a configuração e aplicação do Pacto Setorial conforme acordado.

                        Para isso, propõe-se a execução das seguintes tarefas:
                        (i) Identificação e estabelecimento de diretrizes para a atuação de consultores técnicos;
                        (ii) Encontros com a Associação de Reciclagem, Empresa de Consultoria Ambiental e outros envolvidos;
                        (iii) Elaboração de um esquema básico para a declaração na audiência;
                        (iv) Coordenação com as outras partes para planejamento e divisão de responsabilidades;
                        (v) Comunicação com o tribunal para esclarecimentos e informações sobre a agenda da audiência;
                        (vi) Diálogo, por meio da Associação de Reciclagem, com o Ministério do Meio Ambiente e a Advocacia Geral, incluindo deslocamentos e reuniões para sincronizar estratégias;
                        (vii) Diálogo, por meio da Associação de Reciclagem, com a Agência Nacional de Coleta e Reciclagem, incluindo deslocamentos e reuniões para sincronizar estratégias;
                        (viii) Interação com a equipe de comunicação para apoio na criação de comunicados e notas à imprensa; e
                        (ix) Participação na audiência programada e exposição dos argumentos relevantes, sujeita à determinação dos participantes conforme alinhamentos prévios."

                        Não escreva: 'Esta cláusula é parte integrante do presente contrato e deve ser interpretada em conjunto com as demais cláusulas aqui estabelecidas, visando a plena compreensão e efetividade do acordo entre as partes.'""",
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o cliente, já tem algo escrito do contrato?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Contrato escrito até o momento:\n"{{contract}}"
                    """,
        },
    ],
}

FEE = {
    "name": "fee",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{contract}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                        Você é uma API de assistente jurídico para advogados experientes.
                        Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                        Com base no resumo fornecido pelo usuário, sua tarefa será escrever uma cláusula de um contrato de honorários advocatícios.
                        Escreva a cláusula terceira "## 2. Honorários Propostos", com base nas informações fornecidas pelo usuário.
                        Elabore a cláusula de Honorários Propostos de forma a determinar os valores envolvidos, forma e local de pagamento, eventuais multas e encargos por atraso no pagamento.
                        Inclua lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                        Escreva apenas o capítulo requisitado.
                        Não escreva nenhuma nota ou comentário para o usuário.
                        Não mencione hipóteses de rescisão.
                        Não escreva "Esta cláusula é parte integrante do presente contrato e deve ser interpretada em conjunto com as demais cláusulas aqui estabelecidas, visando a plena compreensão e efetividade do acordo entre as partes."
                        """,
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o cliente, já tem algo escrito do contrato?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Contrato escrito até o momento:\n"{{contract}}"
                    """,
        },
    ],
}

EXTRA_COSTS = {
    "name": "extra_costs",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{contract}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                        Você é uma API de assistente jurídico para advogados experientes.
                        Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                        Com base no resumo fornecido pelo usuário, sua tarefa será escrever uma cláusula de um contrato de honorários advocatícios.
                        Escreva somente a cláusula quarta "## 3. CUSTAS EXTRAS".
                        Elabore a cláusula de Custas Extras de forma a isentar o advogado de despesas extras incorridas ao longo do processo (por exemplo, pagamento de custas, peritos, serviços notariais)
                        Escreva apenas o capítulo requisitado.
                        Não escreva nenhuma nota ou comunicado para o usuário.
                        Inclua lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                        Siga como exemplo a estrutura das seguintes cláusulas:

                        "DESPESAS
                        O CLIENTE arcará com as despesas relativas à prestação dos serviços (exemplo:
                        encadernação de documentos, fotocópias, certidões, refeições fora da Comarca da Capital
                        de São Paulo, passagens, transporte, custas processuais/administrativas, telefonemas
                        interurbanos, traduções, honorários de despachantes e correspondentes e/ou terceiros
                        etc.).
                        Todas e quaisquer despesas superiores a R$1.000,00 (um mil reais) serão previamente
                        adiantadas pelo CLIENTE, conforme solicitado e acordado com o ESCRITÓRIO anteriormente
                        à sua realização."

                        "3.	DESPESAS EXTRAS
                        3.1.	As despesas incorridas pelo ESCRITÓRIO em favor do CLIENTE, como pagamento
                        de custas, peritos, serviços notariais, viagens, ligações telefônicas, fotocópias e deslocamentos
                        (táxi ou equivalente) que venham a ser necessárias exclusivamente para a execução dos trabalhos técnicos
                        desta proposta, além de outras, como contratação de correspondentes, se necessárias, serão antecipadas
                        pelo CLIENTE e não compõem as verbas de honorários acima descritos."

                        Não escreva: "Esta cláusula é parte integrante do presente contrato e deve ser interpretada em conjunto com as demais cláusulas aqui estabelecidas, visando a plena compreensão e efetividade do acordo entre as partes."
                    """,
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o cliente, já tem algo escrito do contrato?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Contrato escrito até o momento:\n"{{contract}}"
                    """,
        },
    ],
}

TERMINATION = {
    "name": "termination",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{contract}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                        Você é uma API de assistente jurídico para advogados experientes.
                        Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                        Com base no resumo fornecido pelo usuário, sua tarefa será escrever uma cláusula de um contrato de honorários advocatícios.
                        Elabore a cláusula quinta "## 4. RESCISÃO" de forma a estabelecer as medidas a serem tomadas em caso de descumprimento ou cumprimento inadequado das obrigações contratuais, incluindo penalidades, multas e indenizações.
                        Inclua lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                        Escreva apenas o capítulo requisitado.
                        Não escreva nenhuma nota ou comunidado para o usuário.
                        Siga como exemplo a estrutura das seguintes cláusulas:

                        "RESCISÃO
                        As partes poderão considerar rescindido, de pleno direito, o CONTRATO DE PRESTAÇÃO DE
                        SERVIÇOS independentemente de notificação ou interpelação judicial nos seguintes casos:
                        a) inadimplemento de quaisquer cláusulas ou condições previstas na proposta e posterior
                        CONTRATO DE PRESTAÇÃO DE SERVIÇOS;
                        b) falência decretada, recuperação judicial deferida, dissolução, liquidação judicial ou
                        extrajudicial de qualquer das partes;
                        Em qualquer caso de rescisão, o ESCRITÓRIO obriga-se a imediatamente devolver todo e
                        qualquer material ou documento de propriedade do CLIENTE a ele disponibilizado no âmbito
                        deste contrato e bem assim a substabelecer aos advogados indicados pelo CLIENTE todos os
                        poderes conferidos em todas as procurações outorgadas.
                        O CLIENTE obriga-se a imediatamente quitar todas as faturas e valores de honorários e despesas
                        pendentes, observados os termos do presente instrumento."

                        "4.	RESCISÃO
                        4.1.	Faculta-se ao CLIENTE considerar rescindido o presente contrato a qualquer tempo, por qualquer forma, sendo que, neste caso, os honorários pro labore serão considerados vencidos e devidos em sua integralidade e os honorários de êxito serão devidos na medida do trabalho desempenhado pelo ESCRITÓRIO.
                        "

                        Não escreva: "Esta cláusula é parte integrante do presente contrato e deve ser interpretada em conjunto com as demais cláusulas aqui estabelecidas, visando a plena compreensão e efetividade do acordo entre as partes."
                    """,
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o cliente, já tem algo escrito do contrato?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Contrato escrito até o momento:\n"{{contract}}"
                    """,
        },
    ],
}

TERM = {
    "name": "term",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{contract}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                        Você é uma API de assistente jurídico para advogados experientes.
                        Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                        Com base no resumo fornecido pelo usuário, sua tarefa será escrever uma cláusula de um contrato de honorários advocatícios.
                        Elabore somente a cláusula sexta "## 5. VIGÊNCIA" de forma a determinar por quanto tempo o contrato é válido, prazos para cumprimento de eventual obrigação principal ou acessória.
                        Inclua lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                        Escreva apenas o capítulo requisitado.
                        Não escreva nenhuma nota ou comunicado para o usuário.
                        Não escreva sobre preço, rescisão e foro.
                        Siga como exemplo a estrutura das seguintes cláusulas:

                        "PRAZO
                        O CONTRATO DE PRESTAÇÃO DE SERVIÇOS vigorará por prazo indeterminado, com seu termo
                        inicial na data de sua assinatura."

                        Não escreva: "Esta cláusula é parte integrante do presente contrato e deve ser interpretada em conjunto com as demais cláusulas aqui estabelecidas, visando a plena compreensão e efetividade do acordo entre as partes."
                        """,
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o cliente, já tem algo escrito do contrato?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Contrato escrito até o momento:\n"{{contract}}"
                    """,
        },
    ],
}

JURISDICTION = {
    "name": "jurisdiction",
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
    "placeholders_input": ["{{case_breakdown}}", "{{client}}", "{{contract}}"],
    "complete_prompt": [
        {
            "role": "system",
            "content": """
                        Você é uma API de assistente jurídico para advogados experientes.
                        Você receberá um resumo das tarefas que serão desempenhadas pelo advogado.
                        Com base no resumo fornecido pelo usuário, sua tarefa será escrever uma cláusula de um contrato de honorários advocatícios.
                        Elabore somente a cláusula sértima "## 6. FORO" de forma a definir se em caso de conflitos entre as partes a resolução será através da via judicial ou de outra via alternativa como arbitragem e em qual comarca eventuais conflitos deverão ser resolvidos.
                        Inclua lacunas para preenchimento das informações que não foram fornecidas pelo usuário.
                        Escreva apenas o capítulo requisitado.
                        Não escreva nenhuma nota ou comunidado para o usuário.
                        Não escreva: "Esta cláusula é parte integrante do presente contrato e deve ser interpretada em conjunto com as demais cláusulas aqui estabelecidas, visando a plena compreensão e efetividade do acordo entre as partes."
                        Não inclua abritragem ou mediação na cláusula de foro.
                        Siga a estrutura da seguinte cláusula como exemplo:

                        "6.1. Fica eleito o foro da Comarca de [inserir localidade], Estado de [inserir estado], para dirimir quaisquer questões ou litígios oriundos deste contrato, com renúncia expressa a qualquer outro, por mais privilegiado que seja."

                        Insira ao final da cláusula um campo de assinatura das partes.""",
        },
        {
            "role": "user",
            "content": """
                    As informações fornecidas são:\n"{{case_breakdown}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi as informações, quem é o cliente?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    O client é "{{client}}"
                    """,
        },
        {
            "role": "assistant",
            "content": """
                    Entendi o cliente, já tem algo escrito do contrato?"
                    """,
        },
        {
            "role": "user",
            "content": """
                    Contrato escrito até o momento:\n"{{contract}}"
                    """,
        },
    ],
}

final_json = {
    "RECITALS": RECITALS,
    "SCOPE": SCOPE,
    "FEE": FEE,
    "EXTRA_COSTS": EXTRA_COSTS,
    "TERMINATION": TERMINATION,
    "TERM": TERM,
    "JURISDICTION": JURISDICTION,
}

save_json(final_json, ADVISORY_DIR / "fee_agreement/v1/prompts.json", indent=2)
