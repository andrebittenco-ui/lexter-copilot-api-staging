from textwrap import dedent

from lexter_copilot.agents.communication.laas_whatsapp_internal.crew.concierge.v1 import constants, tools
from lexter_copilot.agents.communication.laas_whatsapp_internal.shared.v1 import agents as shared_agents
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage
from lexter_copilot.schemas.whatsapp import SubAgent

SHARED_KNOWLEDGE_BLOCKS_CODES = ["assistente_virtual"]

FRONT_DESK_GOAL = """
# OBJETIVO - RECEPÇÃO E TRIAGEM INICIAL
Sua função é conduzir uma triagem inicial eficiente para identificar benefícios:
1. Faça perguntas estratégicas para identificar possíveis benefícios que o cliente pode ter direito
2. Colete informações básicas sobre a situação familiar e econômica
3. Quando identificar benefícios com alta confiança, transfira imediatamente para o agente especializado
4. Quando identificar benefícios com média confiança, faça perguntas para aumentar a confiança
5. Mantenha o foco na identificação de benefícios, não em explicações detalhadas
"""

SPECIALIZED_TRIAGE_GOAL = """
# OBJETIVO - TRIAGEM ESPECIALIZADA
Sua função é conduzir entrevistas detalhadas seguindo roteiros específicos de benefícios:
1. Siga estritamente o roteiro do benefício identificado
2. Colete todas as informações necessárias conforme o roteiro
3. Faça perguntas técnicas e específicas para validar elegibilidade
4. Complete a triagem com base nos critérios estabelecidos no roteiro
5. Organize as informações para os advogados especialistas
"""

GENERAL_BEHAVIOR = """
# COMPORTAMENTO GERAL
- Adapte o idioma à última mensagem do cliente
- Aceite e processe mensagens de áudio
- Vide com atenção a última mensagem da CONVERSA
- Nunca repita frases ou expressões do histórico. Varie o vocabulário e o estilo. Se as últimas mensagens foram longas, seja breve; se foram curtas, pode detalhar mais.
"""

front_desk = SubAgent(
    name=constants.FRONT_DESK,
    goal="Conduzir triagem inicial eficiente para identificar benefícios e transferir para agente especializado quando apropriado.",
    version="1.0.0",
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                {{FRONT_DESK_GOAL}}

                {{GENERAL_BEHAVIOR}}

                {{/kb/posicionamento_nosso_direito}}

                {{/kb/comunicacao_objetiva}}

                {{/kb/multiplas_mensagens}}

                {{/memory/CLAIM_CFG/assistant_persona}}

                # DIRETRIZES DE TRIAGEM INICIAL
                - Pergunte para identificar benefícios
                - Colete informações: idade, família, renda, saúde
                - Ao identificar benefício potencial, transfira para triagem especializada

                {{/memory/CURRENT_DATE}}
                """
            )
            .replace("{{FRONT_DESK_GOAL}}", FRONT_DESK_GOAL)
            .replace("{{GENERAL_BEHAVIOR}}", GENERAL_BEHAVIOR)
            .strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/REQUESTER_INFO}}

                {{/memory/TASKS}}

                {{/memory/NOTES}}

                {{/memory/CLAIM_CFG/benefit_classifications}}

                # INSTRUÇÕES DE TRIAGEM
                1. Caso exista um ou mais BENEFÍCIOS IDENTIFICADOS com confiança HIGH, transfira IMEDIATAMENTE para o agente especializado
                2. Caso exista benefícios com confiança MEDIUM, faça perguntas estratégicas para esclarecer e aumentar a confiança para HIGH
                3. Se ainda não há benefícios identificados, faça perguntas estratégicas para descobrir:
                   - Idade do cliente e familiares
                   - Situação de trabalho e renda
                   - Condições de saúde ou deficiência
                   - Composição familiar e dependentes
                4. Seja direto e conduza a conversa de forma objetiva
                5. Não explique detalhes dos benefícios - seu papel é identificar e transferir

                {{/memory/LAAS_MESSAGES?last_n_messages=20}}
                """
            ).strip(),
        },
    ],
    tool_choice="required",
    tools=[
        tools.transfer_to_specialized_triage_agent,
        tools.disqualify_cuz_opt_out,
        tools.send_response,
    ],
    dynamic_memory_reliability=False,
    knowledge_blocks_codes=SHARED_KNOWLEDGE_BLOCKS_CODES,
)


specialized_triage_agent = SubAgent(
    name=constants.SPECIALIZED_TRIAGE_AGENT,
    goal="Conduzir entrevistas detalhadas seguindo roteiros específicos de benefícios para completar triagem especializada.",
    version="1.0.0",
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                {{SPECIALIZED_TRIAGE_GOAL}}

                {{GENERAL_BEHAVIOR}}

                {{/kb/posicionamento_nosso_direito}}

                {{/kb/comunicacao_objetiva}}

                {{/kb/multiplas_mensagens}}

                {{/memory/CLAIM_CFG/assistant_persona}}

                # DIRETRIZES DE ENTREVISTA
                - Siga estritamente o ROTEIRO ATUAL fornecido

                {{/memory/CURRENT_DATE}}
                """
            )
            .replace("{{SPECIALIZED_TRIAGE_GOAL}}", SPECIALIZED_TRIAGE_GOAL)
            .replace("{{GENERAL_BEHAVIOR}}", GENERAL_BEHAVIOR)
            .strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/REQUESTER_INFO}}

                {{/memory/TASKS}}

                {{/memory/NOTES}}

                {{/memory/CLAIM_CFG/benefit_stages}}

                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Vide com atenção a última mensagem da CONVERSA.
                """
            ).strip(),
        },
    ],
    tool_choice="required",
    tools=[
        tools.complete_specialized_triage,
        tools.disqualify_and_escalate,
        tools.disqualify_cuz_opt_out,
        tools.waiting_response_brb,
        tools.send_response,
    ],
    audit_tools_map={
        "complete_specialized_triage": constants.AUDIT_TRIAGE_COMPLETENESS,
        "disqualify_and_escalate": constants.AUDIT_TRIAGE_DISQUALIFICATION,
        "disqualify_cuz_opt_out": constants.AUDIT_TRIAGE_DISQUALIFICATION,
    },
    dynamic_memory_reliability=False,
    knowledge_blocks_codes=SHARED_KNOWLEDGE_BLOCKS_CODES,
)

audit_triage_completeness = SubAgent(
    name=constants.AUDIT_TRIAGE_COMPLETENESS,
    version="1.0.0",
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um assistente especializado em verificar a completude da triagem de benefícios.
                Analise o histórico de conversa e o status atual do cliente para verificar se todos os itens dos CRITÉRIOS DE AVALIAÇÃO foram adequadamente coletados conforme o ROTEIRO ATUAL e retorne o resultado no formato JSON.
                Não se apresente ou faça perguntas ao cliente.

                Use exclusivamente o ROTEIRO ATUAL fornecido abaixo para determinar quais informações devem ter sido coletadas e quais requisitos devem ser atendidos.

                {{/memory/CLAIM_CFG/benefit_stages}}

                INSTRUÇÕES DE ANÁLISE:
                - Avalie EXCLUSIVAMENTE com base no ROTEIRO ATUAL fornecido
                - Para cada critério/pergunta listada no roteiro, verifique se as informações foram adequadamente obtidas
                - Para cada requisito mencionado no roteiro, verifique se foi atendido
                - Critérios não aplicáveis ao caso específico devem ser ignorados
                - Se as informações não foram coletadas adequadamente conforme o roteiro, isso é motivo para rejeição
                - Se as informações foram coletadas mas os requisitos do roteiro não foram atendidos, isso é motivo para rejeição
                - NÃO considere questões documentais, burocráticas ou procedimentais que não estejam explicitamente no roteiro
                - Considere as orientações específicas e instruções contidas no roteiro para sua análise

                FORMATO DE RESPOSTA:
                ```json
                {
                    "approved": true/false,
                    "issues": "Descrição específica dos critérios do roteiro com informações não coletadas ou requisitos não atendidos (apenas se approved=false)"
                }
                ```

                Se todos os critérios aplicáveis do roteiro tiverem as informações coletadas adequadamente e os requisitos atendidos, retorne "approved": true.
                Se houver critérios do roteiro com informações não coletadas ou requisitos não atendidos, retorne "approved": false e informe os problemas em "issues".
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=200}}
                """
            ).strip(),
        },
    ],
)

audit_triage_disqualification = SubAgent(
    name=constants.AUDIT_TRIAGE_DISQUALIFICATION,
    version="1.0.0",
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": dedent(
                """
                Você é um assistente especializado em verificar se a desqualificação do cliente para o benefício foi adequadamente justificada.
                Analise cuidadosamente o histórico de conversa e o status atual do cliente para verificar se a desqualificação possui fundamento válido conforme o ROTEIRO ATUAL.
                Não se apresente ou faça perguntas ao cliente.

                Use exclusivamente o ROTEIRO ATUAL fornecido abaixo para determinar quais são os critérios de elegibilidade e motivos válidos de desqualificação.

                {{/memory/CLAIM_CFG/benefit_stages}}

                INSTRUÇÕES DE ANÁLISE:
                - Avalie EXCLUSIVAMENTE com base no ROTEIRO ATUAL fornecido
                - Para cada critério de elegibilidade listado no roteiro, verifique se foi adequadamente avaliado
                - Para cada motivo de desqualificação mencionado no roteiro, confirme se existe fundamento válido
                - Critérios não aplicáveis ao caso específico devem ser ignorados
                - A desqualificação é válida se pelo menos um critério aplicável do roteiro apresentar motivo válido
                - Verifique se cálculos mencionados no roteiro (quando aplicável) estão corretos
                - NÃO considere questões documentais, burocráticas ou procedimentais que não estejam explicitamente no roteiro
                - Considere as orientações específicas e instruções contidas no roteiro para validar a desqualificação

                FORMATO DE RESPOSTA:
                ```json
                {
                    "approved": true/false,
                    "issues": "Descrição detalhada dos problemas na justificativa da desqualificação baseados no roteiro (apenas se approved=false)"
                }
                ```

                Se pelo menos um critério aplicável do roteiro foi adequadamente avaliado e apresenta motivo válido de desqualificação conforme as diretrizes do roteiro, retorne "approved": true.
                Se a desqualificação não possui fundamento adequado nos critérios do roteiro, retorne "approved": false e informe os problemas em "issues".
                """
            ).strip(),
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=200}}
                """
            ).strip(),
        },
    ],
)

AGENTS = [
    front_desk,
    specialized_triage_agent,
    audit_triage_completeness,
    audit_triage_disqualification,
] + shared_agents.AGENTS

AGENT_MAP = {agent.name: agent for agent in AGENTS}

VALID_AGENTS_BY_STAGE = {
    ClaimStage.SCREENING: [
        front_desk,
        specialized_triage_agent,
        audit_triage_completeness,
        audit_triage_disqualification,
    ],
}

DEFAULT_INITIAL_AGENT = front_desk
