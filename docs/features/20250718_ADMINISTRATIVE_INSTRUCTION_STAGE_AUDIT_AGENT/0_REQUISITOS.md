# Agente de Auditoria para ASK_DOCS_TO_CLIENT_AGENT

## Objetivo

Garantir a consistência e integridade das informações e documentos fornecidos pelos requerentes, cruzando dados das conversas com documentos oficiais como CadÚnico e Carteira de Trabalho (CTPS), a fim de reduzir riscos de inconsistências, exigências posteriores ou indeferimentos nos processos.

## Contexto

Na operação de contencioso previdenciário da Lexter, identificamos que:

- Muitas informações críticas para o protocolo do BPC/LOAS aparecem de forma fragmentada: parte na conversa com o requerente, parte em documentos oficiais.
- Divergências entre dados declarados e documentos oficiais podem gerar exigências do INSS, atrasar processos ou causar indeferimentos.
- Hoje, grande parte desse cruzamento é feito manualmente pela equipe de operações, consumindo tempo e aumentando o risco de falhas humanas.

## Arquitetura da Solução

### Versão Simples (V1)
Integração direta de instruções de auditoria no agente `ASK_DOCS_TO_CLIENT_AGENT`, similar ao padrão usado no `SOCIAL_SECURITY_TRIAGE_AGENT`.

### Versão Agente Dedicado (V2)
Criação de agente de auditoria dedicado que funciona de forma semelhante ao `AUDIT_TRIAGE_COMPLETENESS`, analisando documentos e fornecendo orientações diretas.

### Versão Completa (V3)
Além do agente dedicado, criação de tasks de ação para responsáveis técnicos quando inconsistências forem identificadas, incluindo conferência de segurança para verificar se a inconsistência foi resolvida adequadamente.

### Versão Implementada (V4) - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE
Agente de auditoria dedicado para o stage de instrução administrativa, focado na análise de completude e consistência de documentos, retornando resposta em formato JSON para integração com o sistema.

### Versão Implementada (V4.2) - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE COM TASK CREATION
Agente de auditoria dedicado para o stage de instrução administrativa, focado em análise de completude e consistência, com **criação automática de tasks** quando `approved=false`.

```mermaid
flowchart TD
    A[ASK_DOCS_TO_CLIENT_AGENT] --> B{Documento Recebido?}
    B -->|Sim| C[Agente de Auditoria]
    C --> D[Análise de Consistência]
    D --> E{Inconsistência Encontrada?}
    E -->|Não| F[Documento Aprovado]
    E -->|Sim| G[V1: Instruções Extras]
    E -->|Sim| H[V2: Orientação Direta]
    E -->|Sim| I[V3: Task de Ação]
    E -->|Sim| J[V4: Análise JSON]
    E -->|Sim| K[V4.2: Análise JSON + Task Automática]
    G --> L[Solicitar Documento/Esclarecimento]
    H --> M[Fornecer Orientação Específica]
    I --> N[Criar Task para Responsável]
    J --> O[Retornar JSON com Issues]
    K --> P[Criar Task Automática + JSON]
    L --> Q[Continuar Coleta]
    M --> R[Retornar ao ASK_DOCS]
    N --> S[Aguardar Resolução]
    O --> T[Processar Issues]
    P --> U[Task Criada + Alertas]
    S --> V[Reavaliar Documento]
    V --> W[Conferência de Segurança]
    W --> X{Inconsistência Resolvida?}
    X -->|Sim| Y[Documento Aprovado]
    X -->|Não| Z[Criar Task de Acompanhamento]
    Z --> S
    V --> D

    style C fill:#e1f5fe
    style G fill:#f3e5f5
    style H fill:#e8f5e8
    style I fill:#fff3e0
    style J fill:#e3f2fd
    style K fill:#fce4ec
    style N fill:#ffebee
```

## Informações para Auditoria

### Cadastro Único (CadÚnico)

#### 1. Endereço
- **Verificação**: Confirmar se o endereço do CadÚnico bate com o comprovante de residência
- **Documentos Aceitos**:
  - Comprovante no nome da pessoa
  - Comprovante no nome do proprietário + declaração do proprietário

#### 2. Atualização
- **Critério**: CadÚnico deve estar atualizado (renovação a cada 2 anos)
- **Validação**: Considerar data de emissão ou data que consta no documento

#### 3. Composição Familiar
- **Verificação**: Confirmar composição familiar informada na conversa com o CadÚnico
- **Dados**: Pessoas que moram junto com o requerente
- **Validação**: Cruzamento com dados oficiais

#### 4. Renda
- **Verificação**: Checar se a renda declarada bate com a renda do núcleo informada no CadÚnico
- **Atenção**: Mudanças recentes (ex: alguém arranjou trabalho ou foi demitido)

#### 5. Estado Civil
- **Verificação**: Estado civil no CadÚnico deve estar coerente com situação relatada
- **Caso Especial**: Se pessoa diz estar separada mas consta casada no CadÚnico
  - **Solução**: Pedir averbação do divórcio, declaração de próprio punho ou autos do processo de divórcio

### Carteira de Trabalho (CTPS)

#### 1. Renda vs CTPS
- **Verificação**: Conferir renda declarada na conversa com informação na CTPS
- **Regra**: Requerente não deveria ter registros ativos na CTPS
- **Exceção**: Responsável legal ou tutor pedindo para outra pessoa (pode haver renda, mas ainda assim cumprir critério de insuficiência)

#### 2. Renda sem Registro
- **Caso**: Se pessoa afirma ter renda mas não há registro na CTPS
- **Ação**: Perguntar origem dessa renda

## Implementação

### Versão Simples (V1)

#### Modificações no Agente Atual
```python
# Adicionar ao complete_prompt do ASK_DOCS_TO_CLIENT_AGENT
{
    "role": "system",
    "content": """
    # AUDITORIA DE DOCUMENTOS

    Após receber cada documento, realize as seguintes verificações:

    ## CadÚnico
    - Endereço: Confirme se bate com comprovante de residência
    - Atualização: Verifique se está dentro do prazo de 2 anos
    - Composição familiar: Compare com dados da conversa
    - Renda: Confirme consistência com declarações
    - Estado civil: Verifique coerência com situação relatada

    ## Carteira de Trabalho
    - Renda: Confirme se não há registros ativos incompatíveis
    - Origem da renda: Se declarada sem registro, questionar origem

    ## Ações em Caso de Inconsistência
    - Solicitar documento adicional ou esclarecimento
    - Explicar importância da consistência para o processo
    - Manter registro das inconsistências encontradas
    """
}
```

#### Estrutura de Auditoria
```python
audit_instructions = {
    "cadunico": {
        "address_validation": "Verificar endereço vs comprovante",
        "update_validation": "Verificar atualização (2 anos)",
        "family_composition": "Comparar com dados da conversa",
        "income_validation": "Confirmar renda declarada",
        "marital_status": "Verificar estado civil"
    },
    "ctps": {
        "income_check": "Verificar registros ativos",
        "income_source": "Questionar origem se sem registro"
    }
}
```

### Versão Agente Dedicado (V2)

#### Agente de Auditoria Dedicado
```python
audit_docs_agent = SubAgent(
    name=constants.AUDIT_DOCS_AGENT,
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": """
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
        }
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

### Versão Completa (V3)

#### Tools Necessárias
```python
# Novas tools para V3
create_audit_task = Tool(
    name="create_audit_task",
    description="Criar task de auditoria para responsável técnico",
    parameters={
        "inconsistency_type": "Tipo de inconsistência encontrada",
        "document_type": "Tipo do documento auditado (cadunico, ctps, etc.)",
        "description": "Descrição detalhada da inconsistência",
        "priority": "Prioridade da task (alta/média/baixa)",
        "required_action": "Ação necessária para resolução"
    }
)

request_clarification = Tool(
    name="request_clarification",
    description="Solicitar esclarecimento adicional do cliente",
    parameters={
        "question": "Pergunta específica para esclarecimento",
        "document_required": "Documento adicional necessário",
        "urgency": "Urgência do esclarecimento"
    }
)

create_security_review_task = Tool(
    name="create_security_review_task",
    description="Criar task de conferência de segurança para verificar resolução da inconsistência",
    parameters={
        "audit_task_id": "ID da task de auditoria original",
        "inconsistency_type": "Tipo de inconsistência que foi resolvida",
        "resolution_details": "Detalhes da resolução fornecida pelo cliente",
        "priority": "Prioridade da conferência (alta/média/baixa)",
        "review_deadline": "Prazo para conferência"
    }
)
```

#### Agente de Auditoria com Tasks e Conferência de Segurança
```python
audit_docs_agent_with_tasks = SubAgent(
    name=constants.AUDIT_DOCS_AGENT,
    model="gpt-4.1",
    complete_prompt=[
        {
            "role": "system",
            "content": """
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
        }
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

### Versão Implementada (V4) - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE

#### Agente de Auditoria de Completude de Instrução Administrativa
```python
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
            "content": """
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

#### Características da V4
- **Foco**: Análise de completude e consistência para o stage de instrução administrativa
- **Formato de Resposta**: JSON estruturado para integração com o sistema
- **Critérios Específicos**: Baseados nos requisitos exatos do BPC/LOAS
- **Orientação Clara**: Instruções específicas para resolução de inconsistências
- **Integração**: Compatível com o fluxo existente do `ASK_DOCS_TO_CLIENT_AGENT`

### Versão Implementada (V4.2) - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE COM TASK CREATION

#### Descrição
Agente de auditoria dedicado para o stage de instrução administrativa, focado em análise de completude e consistência, com **criação automática de tasks** quando `approved=false`.

#### Características Principais
- **Análise especializada**: Foco em critérios específicos do BPC/LOAS
- **Formato JSON estruturado**: Resposta padronizada para integração
- **Criação automática de tasks**: Quando `approved=false`, task é criada automaticamente
- **Conteúdo detalhado**: Tasks com informações específicas sobre inconsistências
- **Priorização inteligente**: Tasks com prioridade média
- **Alertas automáticos**: Notificações para equipe via Slack
- **Contexto completo**: Tasks com histórico da situação

#### Benefícios Esperados
- **Redução de inconsistências**: 60% (vs 55% na V4)
- **Tempo de resolução**: 4-8h (vs 6-12h na V4)
- **Indeferimentos**: 4% (vs 5% na V4)
- **Acompanhamento estruturado**: 100% das inconsistências críticas
- **Automação completa**: Criação automática de tasks sem intervenção manual

#### Implementação
- **Schema atualizado**: `ToolAuditResult` com campo `task_content`
- **Feature Flag**: `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED`
- **Lógica simplificada**: Tasks sempre criadas quando `approved=false`
- **Integração**: Sistema de tasks com `laas_client.create_task`
- **Alertas**: Notificações automáticas via Slack
- **Priorização**: Tasks com prioridade MEDIUM e tags específicas

## Fluxo de Integração

### V1 - Integração Simples
```python
# Modificar ASK_DOCS_TO_CLIENT_AGENT
if get_feature_flag_bool(feature_flags.WA_INTERNAL_AUDIT_V1):
    ask_docs_to_client_agent = ask_docs_to_client_agent_with_audit
else:
    ask_docs_to_client_agent = ask_docs_to_client_agent_current
```

### V2 - Agente Dedicado
```python
# Adicionar ao AGENTS list
AGENTS = [
    # ... existing agents ...
    audit_docs_agent,  # V2 only
]

# Adicionar ao VALID_AGENTS_BY_STAGE
VALID_AGENTS_BY_STAGE = {
    ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION: [
        ask_docs_to_client_agent,
        audit_docs_agent,  # V2 only
        # ... other agents ...
    ],
}
```

### V3 - Agente com Tasks
```python
# Adicionar ao AGENTS list
AGENTS = [
    # ... existing agents ...
    audit_docs_agent_with_tasks,  # V3 only
]

# Adicionar ao VALID_AGENTS_BY_STAGE
VALID_AGENTS_BY_STAGE = {
    ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION: [
        ask_docs_to_client_agent,
        audit_docs_agent_with_tasks,  # V3 only
        # ... other agents ...
    ],
}
```

### V4 - Agente Implementado (AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE)
```python
# Adicionar ao AGENTS list
AGENTS = [
    # ... existing agents ...
    audit_administrative_instruction_stage_enabled,  # V4 only
]

# Adicionar ao VALID_AGENTS_BY_STAGE
VALID_AGENTS_BY_STAGE = {
    ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION: [
        ask_docs_to_client_agent,
        audit_administrative_instruction_stage_enabled,  # V4 only
        # ... other agents ...
    ],
}

# Lógica condicional para ativação
if get_feature_flag_bool(feature_flags.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED):
    audit_administrative_instruction_stage_enabled = audit_administrative_instruction_stage
else:
    audit_administrative_instruction_stage_enabled = None
```

### V4.2 - Agente Implementado com Task Creation
```python
# Lógica de criação automática de tasks no base.py
if (audit_result.task_content and
    audit_agent_name == "Audit Administrative Instruction Stage" and
    get_feature_flag_bool(feature_flags.AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED)):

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

    # Send alert about task creation
    self.publish_alert(
        title="🔍 Task de Auditoria Criada",
        message=f"Task criada para verificação e revisão das inconsistências identificadas pelo agente de auditoria da etapa de Instrução Administrativa. Task ID: {task.id} , claim_id: {self.claim_id}",
        color_name="yellow"
    )
```

## Configuração por Ambiente

| Ambiente | Versão | Feature Flag | Comportamento |
|----------|--------|--------------|---------------|
| `staging` | V1 | `WA_INTERNAL_AUDIT_V1` | Auditoria integrada |
| `sandbox` | V2 | `WA_INTERNAL_AUDIT_V2` | Agente dedicado |
| `production` | V3 | `WA_INTERNAL_AUDIT_V3` | Agente dedicado + tasks |
| **`implementado`** | **V4** | **`AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED`** | **Agente dedicado + JSON response** |
| **`implementado`** | **V4.2** | **`AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED`** | **Agente dedicado + JSON response + Task Creation** |

## Benefícios Esperados

### Redução de Riscos
- **Inconsistências**: Identificação precoce de divergências
- **Exigências**: Redução de solicitações posteriores do INSS
- **Indeferimentos**: Maior precisão nos dados enviados

### Eficiência Operacional
- **Automação**: Redução do trabalho manual de auditoria
- **Velocidade**: Identificação rápida de problemas
- **Padronização**: Processo consistente de verificação

### Qualidade do Atendimento
- **Precisão**: Dados mais confiáveis para o processo
- **Transparência**: Cliente informado sobre inconsistências
- **Orientação**: Direcionamento claro para resolução

## Próximos Passos

### Fase 1 - V1 (Simples)
1. Implementar instruções de auditoria no agente atual
2. Testar em ambiente de staging
3. Validar eficácia das verificações
4. Coletar feedback da equipe

### Fase 2 - V2 (Agente Dedicado)
1. Desenvolver agente de auditoria dedicado
2. Implementar análise similar ao AUDIT_TRIAGE_COMPLETENESS
3. Testar em ambiente de sandbox
4. Validar eficácia da análise

### Fase 3 - V3 (Com Tasks)
1. Implementar tools de criação de tasks
2. Integrar com sistema de gestão de tarefas
3. Implementar métricas de auditoria
4. Deploy em produção

### ✅ Fase 4 - V4 (Implementada) - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE
1. ✅ **Agente de auditoria dedicado implementado**
2. ✅ **Formato JSON para integração com sistema**
3. ✅ **Critérios específicos do BPC/LOAS**
4. ✅ **Feature flag configurada**
5. ✅ **Integração com stage ADMINISTRATIVE_CASE_INSTRUCTION**
6. 🔄 **Testes em ambiente de produção**
7. 🔄 **Validação de eficácia**
8. 🔄 **Ajustes baseados em feedback**

### ✅ Fase 5 - V4.2 (Implementada) - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE COM TASK CREATION
1. ✅ **Schema ToolAuditResult atualizado com task_content**
2. ✅ **Feature flag para criação automática de tasks**
3. ✅ **Lógica de criação automática implementada no base.py**
4. ✅ **Integração com sistema de tasks via laas_client**
5. ✅ **Alertas automáticos via Slack**
6. ✅ **Priorização de tasks (MEDIUM)**
7. ✅ **Tags específicas para auditoria**
8. 🔄 **Testes e validação em produção**

### Fase 6 - Otimização
1. Machine Learning para identificação de padrões
2. Dashboard de métricas de auditoria
3. Integração com outros documentos oficiais
4. Automação completa do processo

## Arquivos a Serem Modificados

### V1
- `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py`
- `lexter_copilot/external_services/feature_flags.py`

### V2
- `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/constants.py`
- `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py`

### V3
- `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/tools.py`
- `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/constants.py`
- `lexter_copilot/services/task_management.py` (novo)

### ✅ V4 (Implementada)
- ✅ `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/constants.py`
- ✅ `lexter_copilot/external_services/feature_flags.py`
- ✅ `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py`

### ✅ V4.2 (Implementada)
- ✅ `lexter_copilot/schemas/whatsapp.py` (ToolAuditResult atualizado)
- ✅ `lexter_copilot/agents/communication/laas_whatsapp_internal/base.py` (lógica de criação de tasks)
- ✅ `lexter_copilot/external_services/feature_flags.py` (nova feature flag)
- ✅ `lexter_copilot/agents/communication/laas_whatsapp_internal/crew/bpc_loas/v1/agents.py` (prompt atualizado)

## Considerações Técnicas

### Performance
- Auditoria deve ser rápida para não impactar UX
- Processamento assíncrono para V3
- Cache de resultados de auditoria

### Segurança
- Dados sensíveis devem ser tratados adequadamente
- Logs de auditoria para compliance
- Controle de acesso às tasks criadas (V3)

### Escalabilidade
- Arquitetura deve suportar aumento de volume
- Possibilidade de auditoria em lote
- Integração com sistemas externos

## Status da Implementação

### ✅ V4.2 - AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE COM TASK CREATION (IMPLEMENTADA)

#### Componentes Implementados
- ✅ **Constante**: `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE = "Audit Administrative Instruction Stage"`
- ✅ **Feature Flags**:
  - `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_ENABLED = "AuditAdministrativeInstructionStageEnabled"`
  - `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_TASK_CREATION_ENABLED = "AuditAdministrativeInstructionStageTaskCreationEnabled"`
- ✅ **Agente**: `audit_administrative_instruction_stage` SubAgent
- ✅ **Prompt**: `AUDIT_ADMINISTRATIVE_INSTRUCTION_STAGE_COMPLETENESS_PROMPT`
- ✅ **Integração**: Adicionado ao `VALID_AGENTS_BY_STAGE` para `ADMINISTRATIVE_CASE_INSTRUCTION`
- ✅ **Lógica Condicional**: Ativação baseada na feature flag
- ✅ **Schema Atualizado**: `ToolAuditResult` com campo `task_content`
- ✅ **Criação Automática de Tasks**: Implementada no `base.py`
- ✅ **Alertas Automáticos**: Notificações via Slack
- ✅ **Integração com Sistema**: Tasks criadas via `laas_client.create_task`

#### Características Técnicas
- **Modelo**: gpt-4.1
- **Formato de Resposta**: JSON estruturado
- **Tools**: `escalate_to_lawyer`
- **Knowledge Blocks**: `comunicacao_objetiva`
- **Audit Tools Map**: `"escalate_all_documents_colleted": "Audit Administrative Instruction Stage"`

#### Critérios de Auditoria Implementados
- **CadÚnico**: Endereço, atualização, composição familiar, renda, estado civil
- **CTPS**: Registros ativos, responsável legal/tutor, origem da renda
- **Documentos de Identificação**: Verificação de entrega para cada integrante da família
- **Formato JSON**: `{"approved": true/false, "issues": "descrição", "task_content": "conteúdo da task"}`

#### Funcionalidades da V4.2
- **Criação Automática de Tasks**: Quando `approved=false` e `task_content` existe
- **Priorização**: Tasks com prioridade MEDIUM
- **Tags Específicas**: "Auditoria" e "AI Created"
- **Alertas**: Notificações automáticas via Slack
- **Tratamento de Erros**: Continua fluxo mesmo se criação de task falhar

#### Próximos Passos para V4.2
1. 🔄 **Ativar feature flags** no LaunchDarkly
2. 🔄 **Testes em ambiente de produção**
3. 🔄 **Validação de eficácia da análise**
4. 🔄 **Coletar feedback da equipe**
5. 🔄 **Ajustes baseados em resultados**
6. 🔄 **Monitoramento de métricas de tasks criadas**

---

**Status**: ✅ V4.2 IMPLEMENTADA
**Versão**: 4.2
**Última Atualização**: 18/07/2024
**Próxima Fase**: Testes e Validação
