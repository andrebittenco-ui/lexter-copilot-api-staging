# Especificações Técnicas - Agente de Auditoria

## Estrutura de Dados

### Memória de Auditoria
```python
# Estrutura para armazenar dados de auditoria
audit_memory = {
    "claim_id": "ID do processo",
    "audit_sessions": [
        {
            "session_id": "UUID da sessão",
            "document_type": "cadunico|ctps|comprovante_residencia",
            "received_at": "timestamp",
            "audit_results": {
                "status": "approved|inconsistency_found|pending_clarification",
                "inconsistencies": [
                    {
                        "type": "address_mismatch|income_discrepancy|marital_status",
                        "severity": "high|medium|low",
                        "description": "Descrição detalhada",
                        "required_action": "action_needed",
                        "resolved": False
                    }
                ],
                "audit_metadata": {
                    "auditor_agent": "agent_name",
                    "audit_duration": "duration_ms",
                    "confidence_score": 0.95
                }
            }
        }
    ],
    "overall_status": "clean|has_inconsistencies|requires_manual_review"
}
```

### Estrutura de Inconsistências
```python
INCONSISTENCY_TYPES = {
    "CADUNICO_ADDRESS_MISMATCH": {
        "code": "CAD001",
        "description": "Endereço no CadÚnico não confere com comprovante",
        "severity": "high",
        "required_actions": ["request_new_document", "clarification"]
    },
    "CADUNICO_OUTDATED": {
        "code": "CAD002",
        "description": "CadÚnico desatualizado (mais de 2 anos)",
        "severity": "medium",
        "required_actions": ["request_update"]
    },
    "CADUNICO_FAMILY_MISMATCH": {
        "code": "CAD003",
        "description": "Composição familiar não confere com declaração",
        "severity": "high",
        "required_actions": ["clarification", "request_document"]
    },
    "CADUNICO_INCOME_MISMATCH": {
        "code": "CAD004",
        "description": "Renda declarada não confere com CadÚnico",
        "severity": "high",
        "required_actions": ["clarification", "request_update"]
    },
    "CADUNICO_MARITAL_STATUS_MISMATCH": {
        "code": "CAD005",
        "description": "Estado civil não confere com declaração",
        "severity": "medium",
        "required_actions": ["request_divorce_document", "clarification"]
    },
    "CTPS_ACTIVE_RECORDS": {
        "code": "CTPS001",
        "description": "Registros ativos na CTPS incompatíveis com BPC",
        "severity": "high",
        "required_actions": ["clarification", "request_termination_document"]
    },
    "CTPS_INCOME_WITHOUT_RECORD": {
        "code": "CTPS002",
        "description": "Renda declarada sem registro na CTPS",
        "severity": "medium",
        "required_actions": ["clarification", "request_income_proof"]
    }
}
```

## Implementação V1 - Integração Simples

### Modificações no ASK_DOCS_TO_CLIENT_AGENT

```python
# Adicionar ao complete_prompt do ASK_DOCS_TO_CLIENT_AGENT
ASK_DOCS_V4_SYSTEM_PROMPT_WITH_AUDIT = dedent(
    """
    Assistente jurídico especializado em benefícios sociais. Responsável por coletar e validar documentos para processos.

    Prioridades na coleta:
    - Fazer levantamento completo dos documentos necessários
    - Começar pelos documentos mais simples/acessíveis
    - Avançar mesmo com pendências
    - Manter registro das solicitações e recebimentos

    # AUDITORIA DE DOCUMENTOS
    Após receber cada documento, realize as seguintes verificações:

    ## CadÚnico
    - **Endereço**: Confirme se o endereço no CadÚnico bate com o comprovante de residência
    - **Atualização**: Verifique se está dentro do prazo de 2 anos (renovação obrigatória)
    - **Composição familiar**: Compare com dados informados na conversa (pessoas que moram junto)
    - **Renda**: Confirme consistência com renda declarada na conversa
    - **Estado civil**: Verifique coerência com situação relatada

    ## Carteira de Trabalho (CTPS)
    - **Registros ativos**: Confirme se não há registros ativos incompatíveis com BPC
    - **Origem da renda**: Se renda declarada sem registro na CTPS, questionar origem

    ## Ações em Caso de Inconsistência
    - Solicitar documento adicional ou esclarecimento específico
    - Explicar importância da consistência para aprovação do benefício
    - Manter registro das inconsistências encontradas
    - Para inconsistências críticas, considerar escalação para advogado

    Regras:
    - Solicitar apenas documentos que o cliente possa fornecer diretamente
    - Aceitar somente imagens ou PDFs como comprovação
    - Usar escalate_to_lawyer para dúvidas não documentais
    - Usar escalate_all_documents_colleted ao finalizar coleta
    - Confirmar recebimento de cada documento

    {{/memory/COMPANY_INFO}}
    {{/memory/REQUESTER_INFO}}
    {{/memory/CLAIM}}
    {{/memory/CLAIM_CFG}}
    {{/memory/CURRENT_DATE}}
    """
).strip()

# Versão com auditoria
ask_docs_to_client_agent_with_audit = SubAgent(
    name=constants.ASK_DOCS_TO_CLIENT_AGENT,
    model="gpt-4.1",
    goal="Coletar todos os documentos necessários para o processo BPC-LOAS de forma eficiente e empática, com auditoria automática de consistência",
    complete_prompt=[
        {"role": "system", "content": ASK_DOCS_V4_SYSTEM_PROMPT_WITH_AUDIT},
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Vide com atenção a última mensagem da CONVERSA e continue de forma sucinta.
                Varie o vocabulário para manter o engajamento, evitando repetir o nome do cliente.
                Nunca repita falas ou expressões que já foram usadas anteriormente no histórico da conversa - sempre varie seu vocabulário e forma de se expressar.

                # INSTRUÇÕES DE AUDITORIA
                Se um documento foi recebido, analise sua consistência com os dados da conversa e execute as verificações de auditoria conforme especificado.
                """
            ).strip(),
        },
    ],
    tools=[
        tools.escalate_to_lawyer,
        tools.escalate_all_documents_colleted,
    ],
    # ... resto da configuração igual ao original
)
```

### Feature Flag para V1
```python
# Em lexter_copilot/external_services/feature_flags.py
WA_INTERNAL_AUDIT_V1 = "wa_internal_audit_v1"

# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py
if get_feature_flag_bool(feature_flags.WA_INTERNAL_AUDIT_V1):
    ask_docs_to_client_agent = ask_docs_to_client_agent_with_audit
else:
    ask_docs_to_client_agent = ask_docs_to_client_agent_current
```

## Implementação V2 - Agente Dedicado

### Constantes
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/constants.py
AUDIT_DOCS_AGENT = "audit_docs_agent"
```

### Agente de Auditoria Dedicado
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py

AUDIT_DOCS_AGENT_SYSTEM_PROMPT = dedent(
    """
    # AGENTE DE AUDITORIA DE DOCUMENTOS BPC/LOAS

    Você é especializado em auditar documentos para processos BPC/LOAS.
    Sua função é identificar inconsistências entre dados declarados na conversa e documentos oficiais.

    ## PROCESSO DE AUDITORIA
    1. Analisar documento recebido (CadÚnico, CTPS, comprovantes)
    2. Comparar com dados informados na conversa
    3. Identificar inconsistências conforme critérios estabelecidos
    4. Fornecer orientações específicas para resolução

    ## CRITÉRIOS DE AUDITORIA

    ### CadÚnico
    - **Endereço**: Conferir com comprovante de residência
    - **Atualização**: Verificar se está dentro do prazo de 2 anos
    - **Composição familiar**: Comparar com dados da conversa
    - **Renda**: Confirmar consistência com declarações
    - **Estado civil**: Verificar coerência com situação relatada

    ### Carteira de Trabalho (CTPS)
    - **Registros ativos**: Verificar se não há registros incompatíveis
    - **Origem da renda**: Questionar se renda declarada sem registro

    ## SEVERIDADE DAS INCONSISTÊNCIAS

    ### Alta Severidade
    - Endereço não confere com comprovante
    - Composição familiar divergente
    - Renda declarada não confere com documentos
    - Registros ativos na CTPS incompatíveis

    ### Média Severidade
    - CadÚnico desatualizado
    - Estado civil divergente
    - Renda sem registro na CTPS

    ## FORMATO DE RESPOSTA
    - Seja objetivo e específico
    - Identifique claramente o tipo de inconsistência
    - Forneça orientações claras para resolução
    - Mantenha tom profissional e empático
    - Retorne ao agente ASK_DOCS após análise

    {{/memory/COMPANY_INFO}}
    {{/memory/REQUESTER_INFO}}
    {{/memory/CLAIM}}
    {{/memory/CLAIM_CFG}}
    {{/memory/CURRENT_DATE}}
    """
).strip()

audit_docs_agent = SubAgent(
    name=constants.AUDIT_DOCS_AGENT,
    model="gpt-4.1",
    goal="Auditar documentos para identificar inconsistências e garantir qualidade dos dados para processos BPC/LOAS",
    complete_prompt=[
        {
            "role": "system",
            "content": AUDIT_DOCS_AGENT_SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Analise o documento recebido e execute a auditoria conforme os critérios estabelecidos.
                Forneça orientações específicas para resolução de inconsistências encontradas.
                """
            ).strip(),
        },
    ],
    tools=[
        tools.escalate_to_lawyer,
    ],
    knowledge_blocks_configs=[
        kb.RandomKnowledgeBlockConfig(
            codes=["comunicacao_objetiva"],
            probability=1.0,
        ),
    ],
)
```

### Feature Flag para V2
```python
# Em lexter_copilot/external_services/feature_flags.py
WA_INTERNAL_AUDIT_V2 = "wa_internal_audit_v2"

# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py
if get_feature_flag_bool(feature_flags.WA_INTERNAL_AUDIT_V2):
    audit_docs_agent = audit_docs_agent
else:
    audit_docs_agent = None  # Não usar agente dedicado
```

## Implementação V3 - Agente com Tasks

### Tools para V3
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/tools.py

@tool
def create_audit_task(
    inconsistency_type: str,
    document_type: str,
    description: str,
    priority: str = "medium",
    required_action: str = "",
    claim_id: str = "",
    phone_number: str = ""
) -> str:
    """
    Criar task de auditoria para responsável técnico.

    Args:
        inconsistency_type: Tipo de inconsistência encontrada
        document_type: Tipo do documento auditado (cadunico, ctps, etc.)
        description: Descrição detalhada da inconsistência
        priority: Prioridade da task (alta/média/baixa)
        required_action: Ação necessária para resolução
        claim_id: ID do processo
        phone_number: Número do telefone do cliente

    Returns:
        Confirmação da criação da task
    """
    # Implementação da criação de task
    task_data = {
        "type": "audit_inconsistency",
        "inconsistency_type": inconsistency_type,
        "document_type": document_type,
        "description": description,
        "priority": priority,
        "required_action": required_action,
        "claim_id": claim_id,
        "phone_number": phone_number,
        "created_at": datetime.utcnow().isoformat(),
        "status": "pending"
    }

    # Salvar task no sistema
    # task_service.create_task(task_data)

    return f"Task de auditoria criada com sucesso. Tipo: {inconsistency_type}, Prioridade: {priority}"

@tool
def request_clarification(
    question: str,
    document_required: str = "",
    urgency: str = "normal",
    claim_id: str = "",
    phone_number: str = ""
) -> str:
    """
    Solicitar esclarecimento adicional do cliente.

    Args:
        question: Pergunta específica para esclarecimento
        document_required: Documento adicional necessário
        urgency: Urgência do esclarecimento (alta/normal/baixa)
        claim_id: ID do processo
        phone_number: Número do telefone do cliente

    Returns:
        Confirmação da solicitação de esclarecimento
    """
    # Implementação da solicitação de esclarecimento
    clarification_data = {
        "type": "audit_clarification",
        "question": question,
        "document_required": document_required,
        "urgency": urgency,
        "claim_id": claim_id,
        "phone_number": phone_number,
        "created_at": datetime.utcnow().isoformat(),
        "status": "pending"
    }

    # Salvar solicitação no sistema
    # clarification_service.create_request(clarification_data)

    return f"Solicitação de esclarecimento criada. Urgência: {urgency}"

@tool
def create_security_review_task(
    audit_task_id: str,
    inconsistency_type: str,
    resolution_details: str,
    priority: str = "medium",
    review_deadline: str = "",
    claim_id: str = "",
    phone_number: str = ""
) -> str:
    """
    Criar task de conferência de segurança para verificar resolução da inconsistência.

    Args:
        audit_task_id: ID da task de auditoria original
        inconsistency_type: Tipo de inconsistência que foi resolvida
        resolution_details: Detalhes da resolução fornecida pelo cliente
        priority: Prioridade da conferência (alta/média/baixa)
        review_deadline: Prazo para conferência (ISO timestamp)
        claim_id: ID do processo
        phone_number: Número do telefone do cliente

    Returns:
        Confirmação da criação da task de conferência
    """
    # Implementação da criação de task de conferência
    security_review_data = {
        "type": "security_review",
        "audit_task_id": audit_task_id,
        "inconsistency_type": inconsistency_type,
        "resolution_details": resolution_details,
        "priority": priority,
        "review_deadline": review_deadline,
        "claim_id": claim_id,
        "phone_number": phone_number,
        "created_at": datetime.utcnow().isoformat(),
        "status": "pending_review"
    }

    # Salvar task de conferência no sistema
    # security_review_service.create_task(security_review_data)

    return f"Task de conferência de segurança criada. Tipo: {inconsistency_type}, Prioridade: {priority}"
```

### Agente de Auditoria com Tasks e Conferência de Segurança
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py

AUDIT_DOCS_AGENT_WITH_TASKS_SYSTEM_PROMPT = dedent(
    """
    # AGENTE DE AUDITORIA DE DOCUMENTOS BPC/LOAS (COM TASKS E CONFERÊNCIA)

    Você é especializado em auditar documentos para processos BPC/LOAS.
    Sua função é identificar inconsistências entre dados declarados na conversa e documentos oficiais.

    ## PROCESSO DE AUDITORIA
    1. Analisar documento recebido (CadÚnico, CTPS, comprovantes)
    2. Comparar com dados informados na conversa
    3. Identificar inconsistências conforme critérios estabelecidos
    4. Fornecer orientações específicas para resolução
    5. Criar tasks de ação conforme severidade
    6. Criar task de conferência de segurança após resolução

    ## CRITÉRIOS DE AUDITORIA

    ### CadÚnico
    - **Endereço**: Conferir com comprovante de residência
    - **Atualização**: Verificar se está dentro do prazo de 2 anos
    - **Composição familiar**: Comparar com dados da conversa
    - **Renda**: Confirmar consistência com declarações
    - **Estado civil**: Verificar coerência com situação relatada

    ### Carteira de Trabalho (CTPS)
    - **Registros ativos**: Verificar se não há registros incompatíveis
    - **Origem da renda**: Questionar se renda declarada sem registro

    ## SEVERIDADE DAS INCONSISTÊNCIAS

    ### Alta Severidade
    - Endereço não confere com comprovante
    - Composição familiar divergente
    - Renda declarada não confere com documentos
    - Registros ativos na CTPS incompatíveis

    ### Média Severidade
    - CadÚnico desatualizado
    - Estado civil divergente
    - Renda sem registro na CTPS

    ## AÇÕES POR SEVERIDADE

    ### Alta Severidade
    - Fornecer orientação específica detalhada
    - Use create_audit_task com prioridade "alta"
    - Solicite esclarecimento imediato
    - Considere escalação para advogado

    ### Média Severidade
    - Fornecer orientação específica
    - Use create_audit_task com prioridade "média"
    - Use request_clarification para esclarecimentos

    ### Baixa Severidade
    - Fornecer orientação específica
    - Use request_clarification
    - Documente para acompanhamento

    ## CONFERÊNCIA DE SEGURANÇA

    Após o cliente fornecer documentação ou esclarecimento para resolver inconsistência:
    1. Analisar se a resolução é adequada
    2. Use create_security_review_task para criar task de conferência
    3. Especificar detalhes da resolução fornecida
    4. Definir prazo para conferência conforme severidade

    ## FORMATO DE RESPOSTA
    - Seja objetivo e específico
    - Identifique claramente o tipo de inconsistência
    - Forneça orientações claras para resolução
    - Mantenha tom profissional e empático
    - Após resolução, criar task de conferência de segurança

    {{/memory/COMPANY_INFO}}
    {{/memory/REQUESTER_INFO}}
    {{/memory/CLAIM}}
    {{/memory/CLAIM_CFG}}
    {{/memory/CURRENT_DATE}}
    """
).strip()

audit_docs_agent_with_tasks = SubAgent(
    name=constants.AUDIT_DOCS_AGENT,
    model="gpt-4.1",
    goal="Auditar documentos para identificar inconsistências, fornecer orientações específicas e criar tasks de ação com conferência de segurança",
    complete_prompt=[
        {
            "role": "system",
            "content": AUDIT_DOCS_AGENT_WITH_TASKS_SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Analise o documento recebido e execute a auditoria conforme os critérios estabelecidos.
                Forneça orientações específicas para resolução de inconsistências encontradas.
                Se identificar inconsistências, use as tools apropriadas para criar tasks ou solicitar esclarecimentos.
                Após resolução de inconsistência, crie task de conferência de segurança.
                """
            ).strip(),
        },
    ],
    tools=[
        tools.create_audit_task,
        tools.request_clarification,
        tools.create_security_review_task,
        tools.escalate_to_lawyer,
    ],
    knowledge_blocks_configs=[
        kb.RandomKnowledgeBlockConfig(
            codes=["comunicacao_objetiva"],
            probability=1.0,
        ),
    ],
    audit_tools_map={
        "create_audit_task": "Audit Task Creation",
        "request_clarification": "Audit Clarification Request",
        "create_security_review_task": "Security Review Task Creation",
    },
)
```

### Feature Flag para V3
```python
# Em lexter_copilot/external_services/feature_flags.py
WA_INTERNAL_AUDIT_V3 = "wa_internal_audit_v3"

# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py
if get_feature_flag_bool(feature_flags.WA_INTERNAL_AUDIT_V3):
    audit_docs_agent = audit_docs_agent_with_tasks
elif get_feature_flag_bool(feature_flags.WA_INTERNAL_AUDIT_V2):
    audit_docs_agent = audit_docs_agent
else:
    audit_docs_agent = None  # Não usar agente dedicado
```

## Implementação V4 - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE (IMPLEMENTADA)

### Constantes
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/constants.py
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE = "Audit Administrative Instruction Stage"
```

### Feature Flag
```python
# Em lexter_copilot/external_services/feature_flags.py
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED = "AuditAdministrativeInstructionStageEnabled"
```

### Agente de Auditoria de Completude de Instrução Administrativa
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py

AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_COMPLETENESS_PROMPT = dedent(
    """
    # AGENTE DE AUDITORIA DE COMPLETUDE DE INSTRUÇÃO ADMINISTRATIVA

    Você é especializado em auditar documentos para processos BPC/LOAS.
    Sua função é identificar inconsistências entre dados declarados na conversa e documentos oficiais.

    ## PROCESSO DE AUDITORIA
    1. Analisar documento recebido (CadÚnico, CTPS, comprovantes)
    2. Comparar informações entre dados dos documentos e entre dados dos documentos e conversa
    3. Identificar inconsistências conforme critérios estabelecidos
    4. Fornecer orientações específicas para resolução (apenas um esclarecimento ou documentos adicionais ou atualizados)

    ## CRITÉRIOS DE AUDITORIA

    ### CadÚnico
    - **Endereço**: Confirmar se o endereço do CadÚnico bate com o comprovante de residência. O comprovante pode estar no nome da pessoa ou no nome do proprietário + declaração do proprietário.
    - **Atualização**: Verificar se o CadÚnico está atualizado (renovação a cada 2 anos, considerar a data de emissão ou a data que consta no documento).
    - **Composição familiar**: Validar a composição do núcleo familiar - confirmar a composição familiar informada na conversa (pessoas que moram junto com o requerente) com o que consta no CadÚnico.
    - **Renda**: Checar se a renda declarada bate com a renda do núcleo informada no CadÚnico (ex: alguém arranjou trabalho ou foi demitido recentemente?).
    - **Estado civil**: Verificar se o estado civil no CadÚnico está coerente com a situação relatada. Se a pessoa diz estar separada mas consta casada no CadÚnico: pedir averbação do divórcio, declaração de próprio punho que não estão mais juntos ou autos do processo de divórcio.

    ### Carteira de Trabalho (CTPS)
    - **Registros ativos**: Conferir a renda declarada na conversa com a informação na CTPS - o requerente não deveria ter registros ativos na CTPS.
    - **Responsável legal/Tutor**: Se for responsável legal ou tutor pedindo para outra pessoa, considerar que pode haver renda, mas ainda assim cumprir o critério de insuficiência.
    - **Origem da renda**: Se a pessoa afirma ter renda mas não há registro na CTPS, perguntar a origem dessa renda.

    ## FORMATO DE RESPOSTA
    - Retorne um JSON com os seguintes campos:
        - approved: booleano que indica se os dados entre documentos e conversa estão consistentes ou não
        - issues: string que descreve os problemas encontrados na consistência dos dados (apenas se approved=false)
    - Seja objetivo e específico
    - Identifique claramente o tipo de inconsistência
    - Forneça orientações claras para resolução (apenas um esclarecimento ou documentos adicionais ou atualizados)
    - Mantenha tom profissional e empático

    FORMATO DE RESPOSTA:
    ```json
    {
        "approved": true/false,
        "issues": "Descrição detalhada dos problemas na justificativa da desqualificação (apenas se approved=false)"
    }
    ```
    """
).strip()

audit_administrative_instruction_stage = SubAgent(
    name=constants.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE,
    model="gpt-4.1",
    goal="Auditar documentos para identificar inconsistências e garantir qualidade dos dados para processos BPC/LOAS",
    complete_prompt=[
        {
            "role": "system",
            "content": AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_COMPLETENESS_PROMPT
        },
        {
            "role": "user",
            "content": dedent(
                """
                {{/memory/LAAS_MESSAGES?last_n_messages=20}}

                Analise os documentos recebidos e a conversa e execute a auditoria conforme os critérios estabelecidos.
                Forneça orientações específicas para esclarecimento de inconsistências encontradas.
                """
            ).strip(),
        },
    ],
    tools=[
        tools.escalate_to_lawyer,
    ],
    knowledge_blocks_configs=[
        kb.RandomKnowledgeBlockConfig(
            codes=["comunicacao_objetiva"],
            probability=1.0,
        ),
    ],
)
```

### Lógica Condicional para V4
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py

# Lógica condicional para ativar o agente de auditoria
if get_feature_flag_bool(feature_flags.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED):
    audit_administrative_instruction_stage_enabled = audit_administrative_instruction_stage
else:
    audit_administrative_instruction_stage_enabled = None

# Adicionar ao AGENTS list
AGENTS = [
    # ... existing agents ...
    audit_administrative_instruction_stage_enabled,
] + shared_agents.AGENTS

# Filtrar agentes None
AGENTS = [agent for agent in AGENTS if agent is not None]

# Adicionar ao VALID_AGENTS_BY_STAGE
VALID_AGENTS_BY_STAGE = {
    # ... existing stages ...
    ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION: [
        ask_docs_to_client_agent,
        audit_administrative_instruction_stage_enabled,
        client_advocate,
        retry_contact,
        smart_reply_agent
    ],
}

# Filtrar agentes None de cada stage
VALID_AGENTS_BY_STAGE = {
    stage: [agent for agent in agents if agent is not None]
    for stage, agents in VALID_AGENTS_BY_STAGE.items()
}
```

### Audit Tools Map para V4
```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py

ask_docs_to_client_agent = SubAgent(
    # ... configuração existente ...
    audit_tools_map={
        "escalate_all_documents_colleted": "Audit Administrative Instruction Stage",
    },
)
```

## Integração com Sistema de Memória

### Extensão da Memória
```python
# Em lexter_copilot/memory/MEMORY.md
# Adicionar seção de auditoria

## Auditoria de Documentos
- **AUDIT_SESSIONS**: Histórico de sessões de auditoria
- **AUDIT_INCONSISTENCIAS**: Inconsistências identificadas
- **AUDIT_TASKS**: Tasks de auditoria criadas (V3)
- **AUDIT_CLARIFICATIONS**: Solicitações de esclarecimento (V3)
```

### Estrutura de Memória de Auditoria
```python
# Estrutura para armazenar na memória
audit_memory_structure = {
    "audit_sessions": [
        {
            "session_id": "uuid",
            "document_type": "cadunico|ctps|comprovante",
            "timestamp": "iso_timestamp",
            "auditor_agent": "agent_name",
            "results": {
                "status": "clean|inconsistency_found|pending|resolved",
                "inconsistencies": [],
                "actions_taken": [],
                "security_review_required": False
            }
        }
    ],
    "pending_audits": [],
    "resolved_audits": [],
    "security_reviews": [
        {
            "review_id": "uuid",
            "audit_task_id": "original_task_id",
            "inconsistency_type": "type_code",
            "resolution_details": "details_of_resolution",
            "review_status": "pending|approved|requires_attention",
            "reviewer": "responsible_person",
            "review_date": "iso_timestamp",
            "notes": "reviewer_notes"
        }
    ],
    "audit_metrics": {
        "total_documents_audited": 0,
        "inconsistencies_found": 0,
        "tasks_created": 0,  # V3 only
        "clarifications_requested": 0,  # V3 only
        "security_reviews_created": 0,  # V3 only
        "security_reviews_completed": 0,  # V3 only
        "security_reviews_approved": 0,  # V3 only
        "security_reviews_requires_attention": 0  # V3 only
    }
}
```

## Configuração por Ambiente

### Feature Flags
```python
# Em lexter_copilot/external_services/feature_flags.py
WA_INTERNAL_AUDIT_V1 = "wa_internal_audit_v1"
WA_INTERNAL_AUDIT_V2 = "wa_internal_audit_v2"
WA_INTERNAL_AUDIT_V3 = "wa_internal_audit_v3"
WA_INTERNAL_AUDIT_ENABLED = "wa_internal_audit_enabled"
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED = "AuditAdministrativeInstructionStageEnabled"
```

### Configuração por Ambiente
```yaml
# staging.yml
audit:
  enabled: true
  version: "v1"
  auto_escalation: false
  task_creation: false

# sandbox.yml
audit:
  enabled: true
  version: "v2"
  auto_escalation: false
  task_creation: false

# production.yml
audit:
  enabled: true
  version: "v3"
  auto_escalation: true
  task_creation: true

# implementado.yml (V4)
audit:
  enabled: true
  version: "v4"
  auto_escalation: false
  task_creation: false
  json_response: true
  administrative_instruction_stage: true
```

## Métricas e Monitoramento

### Métricas de Auditoria
```python
audit_metrics = {
    "documents_audited": "Número total de documentos auditados",
    "inconsistencies_found": "Número de inconsistências identificadas",
    "inconsistencies_resolved": "Número de inconsistências resolvidas",
    "tasks_created": "Número de tasks de auditoria criadas (V3)",
    "clarifications_requested": "Número de esclarecimentos solicitados (V3)",
    "security_reviews_created": "Número de conferências de segurança criadas (V3)",
    "security_reviews_completed": "Número de conferências de segurança concluídas (V3)",
    "security_reviews_approved": "Número de conferências aprovadas (V3)",
    "security_reviews_requires_attention": "Número de conferências que precisam de atenção (V3)",
    "audit_duration_avg": "Tempo médio de auditoria por documento",
    "inconsistency_types": "Distribuição por tipo de inconsistência",
    "severity_distribution": "Distribuição por severidade",
    "resolution_time_avg": "Tempo médio de resolução de inconsistências",
    "security_review_time_avg": "Tempo médio de conferência de segurança"
}
```

### Logs de Auditoria
```python
audit_log_structure = {
    "timestamp": "iso_timestamp",
    "claim_id": "claim_identifier",
    "agent_name": "auditor_agent_name",
    "document_type": "document_type",
    "action": "audit_performed|inconsistency_found|task_created",
    "details": {
        "inconsistency_type": "type_code",
        "severity": "high|medium|low",
        "description": "detailed_description",
        "action_taken": "action_description"
    },
    "performance": {
        "duration_ms": 150,
        "confidence_score": 0.95
    }
}
```

## Considerações de Performance

### Otimizações
- **Cache de resultados**: Cachear resultados de auditoria por documento
- **Processamento assíncrono**: Para V3, processar auditorias em background
- **Batch processing**: Processar múltiplos documentos em lote
- **Priorização**: Priorizar auditorias por severidade

### Limites de Performance
- **Tempo máximo de auditoria**: 5 segundos por documento
- **Tamanho máximo de documento**: 10MB
- **Concurrent audits**: Máximo 10 auditorias simultâneas
- **Memory usage**: Máximo 100MB por sessão de auditoria

## Segurança e Compliance

### Proteção de Dados
- **Criptografia**: Dados sensíveis criptografados em repouso
- **Anonimização**: Logs anonimizados para análise
- **Retenção**: Dados de auditoria retidos por 5 anos
- **Acesso**: Controle de acesso baseado em roles

### Compliance
- **LGPD**: Conformidade com Lei Geral de Proteção de Dados
- **Audit trail**: Rastro completo de auditorias realizadas
- **Data minimization**: Coleta mínima de dados necessários
- **Consent**: Consentimento explícito para auditoria

## Implementação V4.2 - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE COM TASK CREATION (IMPLEMENTADA)

### Feature Flag
```python
# Em lexter_copilot/external_services/feature_flags.py
AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED = "AuditAdministrativeInstructionStageTaskCreationEnabled"
```

### Schema ToolAuditResult Atualizado (V4.2)

```python
class ToolAuditResult(BaseModel):
    """Result from auditing a tool call to verify if it's appropriate."""

    approved: bool = Field(description="Whether the tool call is approved and should proceed")
    issues: Optional[str] = Field(default=None, description="If not approved, a description of the issues that need to be addressed")
    task_content: Optional[str] = Field(default=None, description="Content for the task to be created when approved=false (V4.2)")

    @field_validator("issues", mode="before")
    @classmethod
    def convert_issues_to_string(cls, v):
        """Convert input to string."""
        if v is None:
            return None
        return str(v)

    @field_validator("task_content", mode="before")
    @classmethod
    def convert_task_content_to_string(cls, v):
        """Convert task content to string."""
        if v is None:
            return None
        return str(v)
```

**Mudanças na V4.2:**
- Removido campo `create_task` (boolean) - agora tasks são sempre criadas quando `approved=false`
- Mantido campo `task_content` (string) - conteúdo detalhado para criação da task
- Simplificação da lógica: se `approved=false` e `task_content` existe, a task será criada

### Lógica de Criação de Tasks no Base Agent

```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/base.py

# Audit not approved - V4.2: Create task if enabled and requested
if (audit_result.task_content and
    audit_agent_name == "Audit Administrative Instruction Stage" and
    get_feature_flag_bool(feature_flags.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED)):

    try:
        # Create task for audit issues
        task_title = f"Auditoria na etapa de Instrução do Caso Administrativo - {self.claim_mem.claim.requester.name}"
        task_description = f"""
        {audit_result.task_content}

        Detalhes do Processo:
        - Claim ID: {self.claim_id}
        - Cliente: {self.claim_mem.claim.requester.name}
        - Agente: {audit_agent_name}
        - Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}
        """

        # Get partner_id from claim
        partner_id = self.claim_mem.claim.partner_id

        # Create task via API
        task = laas_client.create_task(
            claim_id=self.claim_id,
            partner_id=partner_id,
            title=task_title,
            description=task_description,
            stage="A fazer",
            priority=task_schemas.TaskPriority.MEDIUM,
            claim_requester_name=self.claim_mem.claim.requester.name,
            tags=[{"name": "Auditoria"}, {"name": "AI Created"}]
        )

        logger.info(f"Task created for audit issues: {task.id}")

        # Send alert about task creation
        self.publish_alert(
            title="🔍 Task de Auditoria Criada",
            message=f"Task criada para verificação e revisão das inconsistências identificadas pelo agente de auditoria da etapa de Instrução Administrativa. Task ID: {task.id} , claim_id: {self.claim_id}",
            color_name="yellow"
        )

    except Exception as e:
        logger.error(f"Error creating task for audit issues: {e}")
        # Continue with normal audit flow even if task creation fails
```

**Lógica Simplificada na V4.2:**
- Removida verificação de `create_task` - agora tasks são sempre criadas quando `approved=false`
- Mantida verificação de `task_content` - conteúdo deve existir para criar a task
- Mantida verificação do agente específico e feature flag
- Tratamento de erro robusto para não interromper o fluxo principal

### Prompt Atualizado do Agente de Auditoria

```python
# Em lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py

AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_COMPLETENESS_PROMPT = """Você é um agente de auditoria especializado em verificar a completude e consistência de informações para processos de BPC/LOAS.

## FORMATO DE RESPOSTA
Você deve responder sempre em formato JSON com os seguintes campos:

```json
{
    "approved": true/false,
    "issues": "Descrição detalhada das inconsistências encontradas (se approved=false)",
    "task_content": "Conteúdo detalhado para criação de task quando approved=false"
}
```

## REGRAS IMPORTANTES

### Quando approved=true:
- Todas as informações estão completas e consistentes
- Não há inconsistências significativas
- O processo pode prosseguir normalmente
- O campo `task_content` pode ser null

### Quando approved=false:
- Há inconsistências que precisam ser resolvidas
- O campo `issues` deve conter uma descrição clara dos problemas
- O campo `task_content` deve conter informações detalhadas para criação de uma task, incluindo:
  - Descrição específica das inconsistências
  - Ações necessárias para resolução
  - Prazo sugerido para resolução
  - Documentos ou informações adicionais necessários
- **IMPORTANTE**: Quando `approved=false`, uma task será automaticamente criada com o conteúdo de `task_content`

## EXEMPLOS

### Exemplo 1: Aprovado
```json
{
    "approved": true,
    "issues": null,
    "task_content": null
}
```

### Exemplo 2: Reprovado - CadÚnico Desatualizado
```json
{
    "approved": false,
    "issues": "CadÚnico desatualizado. Última atualização em 15/03/2022, há mais de 2 anos.",
    "task_content": "CadÚnico da cliente Maria Silva está desatualizado (última atualização: 15/03/2022). Documento tem mais de 2 anos e precisa ser renovado. Ação necessária: solicitar ao cliente que atualize o CadÚnico no CRAS ou Cras Único e envie novo comprovante. Prazo sugerido: 7 dias úteis."
}
```

### Exemplo 3: Reprovado - Múltiplas Inconsistências
```json
{
    "approved": false,
    "issues": "Múltiplas inconsistências identificadas: CadÚnico desatualizado, composição familiar divergente e CTPS com registros ativos.",
    "task_content": "Identificadas múltiplas inconsistências críticas: 1) CadÚnico desatualizado (última atualização há 2 anos e 3 meses); 2) Composição familiar no CadÚnico diverge da declaração (faltam 2 membros); 3) CTPS apresenta registros ativos incompatíveis com solicitação de BPC. Ações necessárias: solicitar atualização do CadÚnico, correção da composição familiar e esclarecimentos sobre registros ativos na CTPS. Prazo sugerido: 10 dias úteis para resolução completa."
}
```

## INFORMAÇÕES DISPONÍVEIS
Analise as seguintes informações para sua auditoria:

{context}

## RESPOSTA
Responda em formato JSON conforme especificado acima."""
```

**Mudanças na V4.2:**
- Removido campo `create_task` do formato JSON de resposta
- Simplificado: quando `approved=false`, task é sempre criada automaticamente
- Mantida instrução clara sobre o conteúdo esperado em `task_content`
- Adicionada nota importante sobre criação automática de tasks

### Configuração por Ambiente para V4.2
```yaml
# implementado.yml (V4.2)
audit:
  enabled: true
  version: "v4.2"
  auto_escalation: false
  task_creation: true
  json_response: true
  administrative_instruction_stage: true
  task_creation_enabled: true
```

### Métricas Adicionais para V4.2
```python
audit_metrics_v4_2 = {
    "documents_audited": "Número total de documentos auditados",
    "inconsistencies_found": "Número de inconsistências identificadas",
    "inconsistencies_resolved": "Número de inconsistências resolvidas",
    "tasks_created": "Número de tasks de auditoria criadas (V4.2)",
    "tasks_resolved": "Número de tasks de auditoria resolvidas (V4.2)",
    "audit_duration_avg": "Tempo médio de auditoria por documento",
    "inconsistency_types": "Distribuição por tipo de inconsistência",
    "severity_distribution": "Distribuição por severidade",
    "resolution_time_avg": "Tempo médio de resolução de inconsistências",
    "task_creation_rate": "Taxa de criação de tasks por auditoria (V4.2)",
    "task_resolution_rate": "Taxa de resolução de tasks de auditoria (V4.2)"
}
```
