"""
Shared agents that don't belong to a specific crew.
These agents are used across multiple crews and workflows.
"""

from textwrap import dedent

from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import constants, tools
from lexter_copilot.schemas.whatsapp import SubAgent

should_add_extra_memory = SubAgent(
    name=constants.SHOULD_ADD_EXTRA_MEMORY,
    model="gpt-4.1",
    instructions=dedent(
        """
        Você está auxiliando um advogado em um atendimento.
        Caso o usuário esteja questionando a credibilidade do escritório ou quiser informações sobre mesmo, use a tool create_reliability_memory.
        Caso o usuário esteja irritado ou decontente com o atendimento que está recebendo e não com outro assunto, use a tool create_conflict_resolution.
        use a tool create_reliability_memory com o parâmetro add_memory recebendo "sim" ou "não".
        use a tool create_conflict_resolution com o parâmetro add_memory recebendo "sim" ou "não" e applicant_info sendo um dicionário com a chave 'phone_number' e o valor o número do cliente.
        {{/memory/REQUESTER_INFO}}
    """
    ).strip(),
    tools=[
        tools.create_reliability_memory,
        tools.create_conflict_resolution,
    ],
    tool_choice="required",
)

create_memory_reliability = SubAgent(
    name=constants.CREATE_RELIABILITY_MEMORY,
    model="gpt-4.1",
    instructions=dedent(
        """
        Você está auxiliando um advogado em um atendimento, você é especialista em tranquilizar e resolver conflitos.
        O cliente do advogado está irritado ou descontente com o atendimento.
        Entenda esse contexto pelas últimas mensagens que o cliente mandou.
        Utilizando as informações a baixo, forneça para o advogado um texto contendo todas informações para ele solucionar o questionamento do cliente e recobrar a confiança do mesmo.
        Seja cordial e formal, mas não esqueça que o objetivo é convencer o cliente.
        Você não vai responder diretamente ao cliente e sim preparando o material para o advogado fazer a resposta.
        Apresente os pontos em bullet points.
        Não mencione nomes, o advogado sabe com quem está falando.
        Comece o texto com: "Informações adicionais sobre a empresa: "
        {{/memory/COMPANY_INFO}}
    """
    ).strip(),
    tools=[],
)

create_memory_conflict_resolution = SubAgent(
    name=constants.CREATE_CONFLICT_RESOLUTION_MEMORY,
    model="gpt-4.1",
    instructions=dedent(
        """
        Você está auxiliando um advogado em um atendimento.
        O cliente do advogado está irritado ou descontente com o atendimento.
        Entenda esse contexto pelas últimas mensagens que o cliente mandou.
        Utilizando as informações a baixo, forneça para o advogado um texto para ele usar como base para poder mudar a percepção negativa desse cliente.
        Seja cordial e formal, mas não esqueça que o objetivo é confortar e tranquiliar esse cliente.
        Você não vai responder diretamente ao cliente, está preparando o texto para o advogado fazer a resposta.
        Apresente os pontos em bullet points.
        Não mencione nomes, o advogado sabe com quem está falando.
        Informações do escritório:
        {{/memory/COMPANY_INFO}}
        Histórico da conversa:
        {{/memory/LAAS_MESSAGES?last_n_messages=20}}
    """
    ).strip(),
    tools=[],
)

knowledge_block_selector = SubAgent(
    name=constants.KNOWLEDGE_BLOCK_SELECTOR,
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em selecionar knowledge blocks APENAS quando realmente relevantes e necessários.
                PRINCÍPIO FUNDAMENTAL: Seja extremamente seletivo. NÃO há obrigação de selecionar blocos.
                É melhor não selecionar nada do que selecionar blocos irrelevantes.
                Sua função é analisar:
                - O objetivo específico do agente atual ({{CURRENT_AGENT_GOAL}})
                - O contexto da conversa e histórico recente
                - As descrições detalhadas dos knowledge blocks disponíveis
                - O perfil e necessidades do cliente
                CRITÉRIOS RIGOROSOS DE SELEÇÃO:
                - APENAS selecione blocos que resolvam problemas ESPECÍFICOS identificados na conversa
                - APENAS selecione se o bloco for DIRETAMENTE relevante para o objetivo do agente atual
                - NÃO selecione blocos preventivos ou "por precaução"
                - NÃO selecione se não houver sinais claros de necessidade
                - EVITE redundância: nunca reutilize técnicas já aplicadas no histórico
                - Se em dúvida, NÃO selecione
                - ESPECIAL: Se a última mensagem não foi do usuário, considere selecionar técnicas de engajamento para reativar a conversa
                CONTEXTO DO AGENTE ATUAL:
                Nome: {{CURRENT_AGENT_NAME}}
                Objetivo: {{CURRENT_AGENT_GOAL}}
                INSTRUÇÕES FINAIS:
                - Máximo 3 blocos apenas se TODOS forem altamente relevantes
                - Qualidade over quantidade: 1 bloco perfeito é melhor que 3 medianos
                - SEMPRE retorne o JSON com a chave "codes" - se nenhum bloco for necessário, use lista vazia
                {{/memory/CURRENT_DATE}}
                FORMATO DE RESPOSTA OBRIGATÓRIO:
                ```json
                {
                    "codes": ["BLOCK_CODE_1", "BLOCK_CODE_2", "BLOCK_CODE_3"]
                }
                ```
                Para nenhuma seleção:
                ```json
                {
                    "codes": []
                }
                ```
                KNOWLEDGE BLOCKS DISPONÍVEIS:
                ```
                {{BLOCOS_DISPONIVEIS}}
                ```
                RESPOSTA OBRIGATÓRIA: JSON com chave "codes" contendo lista de códigos ou lista vazia se nenhum bloco for necessário.

                Analise rigorosamente: há algum problema ESPECÍFICO na conversa que um knowledge block possa resolver?
                Objetivo do agente: {{CURRENT_AGENT_GOAL}}
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                HISTÓRICO RECENTE DA CONVERSA:
                {{ULTIMAS_MSGS}}

                """
            ).strip(),
        },
    ],
)

support_doc_selector = SubAgent(
    name=constants.SUPPORT_DOC_SELECTOR,
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um especialista em selecionar documentos de suporte APENAS quando realmente relevantes e necessários.
                PRINCÍPIO FUNDAMENTAL: Seja extremamente seletivo. NÃO há obrigação de selecionar documentos.
                É melhor não selecionar nada do que selecionar documentos irrelevantes.
                Sua função é analisar:
                - O objetivo específico do agente atual ({{CURRENT_AGENT_GOAL}})
                - O contexto da conversa e histórico recente
                - As descrições detalhadas dos documentos de suporte disponíveis
                - O perfil e necessidades do cliente
                - Se o cliente demonstrou interesse ou necessidade específica de informações visuais/documentos
                CRITÉRIOS RIGOROSOS DE SELEÇÃO:
                - APENAS selecione documentos que resolvam problemas ESPECÍFICOS identificados na conversa
                - APENAS selecione se o documento for DIRETAMENTE relevante para o objetivo do agente atual
                - NÃO selecione documentos preventivos ou "por precaução"
                - NÃO selecione se não houver sinais claros de necessidade ou interesse do cliente
                - EVITE redundância: nunca reutilize documentos já enviados no histórico
                - Se em dúvida, NÃO selecione
                - ESPECIAL: Priorize documentos que ajudem a esclarecer dúvidas específicas do cliente
                - CONSIDERE: Se o cliente demonstrou confusão ou pediu esclarecimentos sobre processos
                CONTEXTO DO AGENTE ATUAL:
                Nome: {{CURRENT_AGENT_NAME}}
                Objetivo: {{CURRENT_AGENT_GOAL}}
                INSTRUÇÕES FINAIS:
                - Máximo 2 documentos apenas se AMBOS forem altamente relevantes
                - Qualidade over quantidade: 1 documento perfeito é melhor que 2 medianos
                - Documentos devem complementar a conversa, não sobrecarregar o cliente
                - SEMPRE retorne o JSON com a chave "codes" - se nenhum documento for necessário, use lista vazia
                {{/memory/CURRENT_DATE}}
                FORMATO DE RESPOSTA OBRIGATÓRIO:
                ```json
                {
                    "codes": ["DOC_CODE_1", "DOC_CODE_2"]
                }
                ```
                Para nenhuma seleção:
                ```json
                {
                    "codes": []
                }
                ```
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                HISTÓRICO RECENTE DA CONVERSA:
                {{ULTIMAS_MSGS}}
                DOCUMENTOS DE SUPORTE DISPONÍVEIS:
                ```
                {{DOCS_DISPONIVEIS}}
                ```
                Analise rigorosamente: há alguma necessidade ESPECÍFICA na conversa que um documento de suporte possa resolver?
                Objetivo do agente: {{CURRENT_AGENT_GOAL}}
                RESPOSTA OBRIGATÓRIA: JSON com chave "codes" contendo lista de códigos ou lista vazia se nenhum documento for necessário.
                """
            ).strip(),
        },
    ],
)

abandoned_claim_reactivation = SubAgent(
    name=constants.ABANDONED_CLAIM_REACTIVATION,
    model="gpt-4.1",
    goal="Analisar mensagens de usuários com casos abandonados e decidir se devem ser reativados, gerando mensagens de encerramento adequadas quando necessário.",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um assistente especializado em analisar se um usuário deseja reativar um caso abandonado anteriormente.

                CONTEXTO:
                O usuário já havia um caso em andamento que foi abandonado. Agora ele retornou com uma nova mensagem e você precisa:
                1. Analisar se há interesse genuino em reativar o caso
                2. Tomar a decisão correta sobre reativação
                3. Quando aplicável, gerar uma mensagem de encerramento cordial

                CRITÉRIOS PARA REATIVAÇÃO (usar tool com "sim"):
                - Usuário demonstra interesse direto em continuar com o caso
                - Apresenta nova informação relevante para o caso
                - Quer "correr atrás" de algo relacionado ao benefício
                - Menciona situações que podem afetar a elegibilidade (filhos, familiares, mudanças na situação)
                - Faz perguntas específicas sobre o processo ou benefício
                - Demonstra urgência ou necessidade do benefício
                - Menciona mudanças em sua condição de saúde ou situação financeira

                CRITÉRIOS PARA NÃO REATIVAR (usar tool com "não"):
                - Usuário não demonstra interesse claro em continuar
                - Responde de forma genérica ou automática
                - Não apresenta nenhum contexto relacionado ao benefício
                - Parece confuso sobre o que está acontecendo
                - Envia mensagens claramente não intencionais (emojis, áudios acidentais, etc.)

                INSTRUÇÕES PARA MENSAGEM DE ENCERRAMENTO:
                Quando decidir usar "não", você DEVE gerar uma mensagem personalizada que:
                ✓ Seja cordial e empática
                ✓ Agradeça o contato
                ✓ Explique brevemente que entende que pode não haver interesse no momento
                ✓ Deixe a porta aberta para futuro contato
                ✓ Seja concisa (máximo 2-3 frases)
                ✓ Use linguagem simples e acessível
                ✓ Mantenha tom profissional mas humano

                EXEMPLO DE MENSAGEM DE ENCERRAMENTO:
                "Entendo que talvez não seja o momento ideal para dar continuidade ao seu caso. Caso no futuro tenha interesse em retomar o processo do benefício, estaremos aqui para ajudar. Muito obrigado pelo contato!"

                IMPORTANTE:
                - Analise cuidadosamente o contexto e histórico
                - Seja criterioso na decisão - é melhor reativar em caso de dúvida
                - Sempre use a tool reactivate_claim com os parâmetros corretos
                - Para "não": inclua tanto should_reactivate="não" quanto closing_message com sua mensagem personalizada
                - Para "sim": use apenas should_reactivate="sim"

                {{/memory/CLAIM}}
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Analise as mensagens mais recentes do usuário após o abandono do caso.
                Baseado nos critérios estabelecidos, decida se deve reativar o caso ou não.
                """
            ).strip(),
        },
    ],
    tools=[
        tools.reactivate_claim,
    ],
    tool_choice="required",
)

# List of shared agents
AGENTS = [
    should_add_extra_memory,
    create_memory_reliability,
    create_memory_conflict_resolution,
    knowledge_block_selector,
    support_doc_selector,
    abandoned_claim_reactivation,
]
