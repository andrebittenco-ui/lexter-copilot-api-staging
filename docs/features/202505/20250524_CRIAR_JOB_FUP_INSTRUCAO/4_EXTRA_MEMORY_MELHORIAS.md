## Melhorias Extra Memory com Knowledge Blocks

## Objetivo
Evoluir o sistema Extra Memory atual integrando-o com a arquitetura padronizada dos Knowledge Blocks, mantendo a funcionalidade existente e expandindo para uma solução escalável para todos os agentes.

## Visão Geral da Integração

### Estado Atual vs. Proposta

**Atual:**
- Extra Memory específico para detecção de questionamentos sobre credibilidade
- Lógica hardcoded para situações específicas
- Implementação individual por agente

**Proposta:**
- Integração com Knowledge Blocks para padronização
- Sistema híbrido mantendo detecção automática + acesso a conhecimentos estruturados
- Arquitetura escalável para todos os SubAgents

## Arquitetura da Solução

### 1. Extensão do SubAgent com Knowledge Blocks

```python
class SubAgent(BaseModel):
    # ... campos existentes ...
    dynamic_memory_reliability: bool = True  # Mantém funcionalidade atual
    knowledge_blocks_codes: List[str] = []   # Novos blocos de conhecimento
    auto_select_knowledge: bool = True       # Seleção automática de blocos
```

### 2. Novo Fluxo Integrado

```python
def _generate_extra_message(self) -> Optional[dict]:
    """Gera mensagem extra integrando detecção automática + knowledge blocks."""

    # 1. Verifica flags e configurações
    if not self.is_flag_enabled(feature_flags.DYNAMIC_MEMORY):
        return None
    if not self.current_agent.dynamic_memory_reliability:
        return None

    # 2. Extrai mensagens recentes (mantém lógica atual)
    last_msgs_context = self._extract_recent_messages()
    if not last_msgs_context:
        return None

    # 3. Sistema híbrido de detecção
    context_message = self._generate_hybrid_context(last_msgs_context)
    if not context_message:
        return None

    # 4. Cria e armazena extra memory
    extra_message = {"role": "developer", "content": context_message}
    self._store_extra_memory(context_message)

    return extra_message

def _generate_hybrid_context(self, last_msgs_context: str) -> Optional[str]:
    """Gera contexto híbrido combinando detecção automática + knowledge blocks."""

    # Etapa 1: Verifica se precisa de contexto adicional (mantém lógica atual)
    needs_extra_context = self.check_and_create_extra_message_str(last_msgs_context)

    # Etapa 2: Busca knowledge blocks relevantes
    relevant_blocks = self._select_relevant_knowledge_blocks(last_msgs_context)

    # Etapa 3: Combina contextos
    if needs_extra_context or relevant_blocks:
        return self._combine_contexts(needs_extra_context, relevant_blocks)

    return None
```

### 3. Seleção Inteligente de Knowledge Blocks

```python
def _select_relevant_knowledge_blocks(self, context: str) -> List[KnowledgeBlock]:
    """Seleciona knowledge blocks relevantes baseado no contexto."""

    if not self.current_agent.knowledge_blocks_codes:
        return []

    # Busca blocos configurados para o agente
    available_blocks = knowledge_blocks_crud.get_many(
        self.current_agent.knowledge_blocks_codes
    )

    if not self.current_agent.auto_select_knowledge:
        # Retorna todos os blocos configurados
        return available_blocks

    # Seleção inteligente baseada no contexto
    return self._intelligent_block_selection(context, available_blocks)

def _intelligent_block_selection(
    self,
    context: str,
    available_blocks: List[KnowledgeBlock]
) -> List[KnowledgeBlock]:
    """Seleciona blocos mais relevantes usando LLM."""

    if not available_blocks:
        return []

    # Cria prompt para seleção
    block_descriptions = "\n".join([
        f"- {block.code}: {block.name} - {block.description}"
        for block in available_blocks
    ])

    selection_prompt = f"""
    Contexto da conversa: {context}

    Blocos disponíveis:
    {block_descriptions}

    Selecione até 3 blocos mais relevantes para este contexto.
    Retorne apenas os códigos separados por vírgula.
    """

    response = self.invoke(
        agent=agents.knowledge_block_selector,
        messages=[{"role": "user", "content": selection_prompt}]
    )

    selected_codes = [code.strip() for code in response.content.split(",")]
    return [block for block in available_blocks if block.code in selected_codes]
```

### 4. Combinação de Contextos

```python
def _combine_contexts(
    self,
    legacy_context: Optional[str],
    knowledge_blocks: List[KnowledgeBlock]
) -> str:
    """Combina contexto legado do Extra Memory com Knowledge Blocks."""

    combined_context = ""

    # Adiciona contexto do sistema legado (credibilidade, etc.)
    if legacy_context:
        combined_context += f"## CONTEXTO ESPECÍFICO:\n{legacy_context}\n\n"

    # Adiciona knowledge blocks formatados
    if knowledge_blocks:
        kb_context = knowledge_blocks_crud.format_knowledge_blocks_for_prompt(
            knowledge_blocks, max_examples_per_block=2
        )
        combined_context += kb_context

    return combined_context.strip()
```

## Knowledge Blocks para Extra Memory

### Categoria: Credibilidade (credibilidade.yml)

```yaml
credibilidade_escritorio:
  name: Credibilidade do Escritório
  description: Informações para estabelecer confiança e credibilidade
  content: |
    ## Estabelecendo Credibilidade

    Quando clientes questionam a legitimidade ou confiabilidade do escritório:
    - Mencione registro na OAB e anos de experiência
    - Cite casos de sucesso sem identificar clientes
    - Explique transparência processual
    - Ofereça verificação de credenciais
  examples:
    - "Somos um escritório registrado na OAB com mais de X anos de experiência em benefícios previdenciários. Você pode verificar nossa inscrição no site da OAB."
    - "Trabalhamos com total transparência. Todos os nossos processos são acompanháveis e você recebe atualizações constantes."
    - "Já ajudamos centenas de pessoas a conquistar seus benefícios. Nossa especialidade é justamente casos como o seu."

legitimidade_servicos:
  name: Legitimidade dos Serviços
  description: Esclarecimentos sobre legalidade e regulamentação
  content: |
    ## Legalidade dos Serviços

    Para dúvidas sobre legitimidade do processo:
    - Explique regulamentação legal dos serviços
    - Mencione normas e leis aplicáveis
    - Esclareça sobre honorários e contratos
  examples:
    - "Todos os nossos serviços são regulamentados pela OAB e seguem rigorosamente a legislação vigente."
    - "O que fazemos é completamente legal: análise técnica, elaboração de documentos e representação junto ao INSS."
    - "Nossos honorários seguem a tabela da OAB e são estabelecidos em contrato transparente."

comprovacao_competencia:
  name: Comprovação de Competência
  description: Demonstração de expertise e qualificação técnica
  content: |
    ## Demonstrando Competência

    Para mostrar qualificação técnica:
    - Cite especializações e certificações
    - Mencione experiência específica na área
    - Explique metodologia de trabalho
  examples:
    - "Nossa equipe é especializada exclusivamente em direito previdenciário, com foco em benefícios assistenciais."
    - "Utilizamos uma metodologia própria que aumenta significativamente as chances de aprovação."
    - "Cada caso é analisado individualmente por advogados especializados na área."
```

### Categoria: Reengajamento (reengajamento.yml)

```yaml
sinais_desconfianca:
  name: Sinais de Desconfiança
  description: Técnicas para lidar com ceticismo e desconfiança
  content: |
    ## Abordando Desconfiança

    Quando detectar sinais de desconfiança:
    - Valide as preocupações do cliente
    - Ofereça informações verificáveis
    - Seja transparente sobre limitações
    - Forneça referências verificáveis
  examples:
    - "Entendo sua preocupação, é natural ter dúvidas. Que tal verificar nossa inscrição na OAB para ficar mais tranquilo?"
    - "Suas dúvidas são completamente válidas. Posso te passar referências de clientes que autorizaram contato?"
    - "Prefere falar com nosso supervisor? Posso organizar uma conversa para esclarecer todas as dúvidas."

recuperacao_confianca:
  name: Recuperação de Confiança
  description: Estratégias para reestabelecer confiança perdida
  content: |
    ## Recuperando Confiança

    Para reestabelecer confiança:
    - Reconheça preocupações específicas
    - Ofereça soluções concretas
    - Demonstre transparência total
    - Proponha verificações independentes
  examples:
    - "Vejo que ficou preocupado. Que tal eu te enviar nossa documentação oficial para análise?"
    - "Entendo a desconfiança. Posso organizar uma reunião presencial ou por vídeo para conhecer nossa equipe?"
    - "Suas dúvidas são legítimas. Vou te passar todos os dados para verificação independente."
```

## Configuração por Agente

### Front Desk Agent
```python
front_desk = SubAgent(
    name="Front Desk",
    # ... configurações existentes ...
    dynamic_memory_reliability=True,  # Mantém sistema atual
    knowledge_blocks_codes=[
        "credibilidade_escritorio",
        "legitimidade_servicos",
        "sinais_desconfianca"
    ],
    auto_select_knowledge=True,
)
```

### Negotiation Agent
```python
negotiation_agent = SubAgent(
    name="Negotiation Agent",
    # ... configurações existentes ...
    dynamic_memory_reliability=True,
    knowledge_blocks_codes=[
        "comprovacao_competencia",
        "recuperacao_confianca",
        "legitimidade_servicos"
    ],
    auto_select_knowledge=True,
)
```

## Implementação Técnica

### 1. Novo Agente de Seleção
```python
knowledge_block_selector = SubAgent(
    name="Knowledge Block Selector",
    instructions="""
    Analise o contexto da conversa e selecione os knowledge blocks mais relevantes.
    Considere:
    - Tipo de questionamento do cliente
    - Sinais de desconfiança ou dúvidas
    - Necessidade de estabelecer credibilidade
    - Situações de reengajamento

    Retorne apenas os códigos dos blocos mais relevantes, máximo 3.
    """,
    temperature=0.1,
)
```

### 2. Extensão do Agente Principal
```python
# Adicionar ao agent map
self.agent_map["knowledge_block_selector"] = agents.knowledge_block_selector
```

### 3. Fallback e Compatibilidade
```python
def _generate_extra_message(self) -> Optional[dict]:
    """Mantém compatibilidade com sistema atual."""
    try:
        # Tenta novo sistema híbrido
        return self._generate_hybrid_extra_message()
    except Exception as e:
        logger.warning(f"Erro no sistema híbrido, usando fallback: {e}")
        # Fallback para sistema atual
        return self._generate_legacy_extra_message()
```

## Migração e Rollout

### Fase 1: Implementação Base
- [ ] Adicionar campos knowledge_blocks_codes aos SubAgents
- [ ] Implementar seleção automática de blocos
- [ ] Criar knowledge blocks de credibilidade

### Fase 2: Integração Híbrida
- [ ] Implementar combinação legacy + knowledge blocks
- [ ] Adicionar agente seletor de blocos
- [ ] Testes com agentes específicos

### Fase 3: Expansão
- [ ] Migrar outros casos de uso para knowledge blocks
- [ ] Expandir para todos os agentes
- [ ] Otimizar seleção automática

### Fase 4: Consolidação
- [ ] Deprecar lógica hardcoded quando possível
- [ ] Documentar novos padrões
- [ ] Treinar equipe

## Benefícios da Solução

### Padronização
- Arquitetura consistente entre agentes
- Reutilização de conhecimento
- Manutenção centralizada

### Flexibilidade
- Configuração por agente
- Seleção automática ou manual
- Exemplos randomizados

### Escalabilidade
- Fácil adição de novos conhecimentos
- Suporte a novos casos de uso
- Crescimento incremental

### Compatibilidade
- Mantém funcionalidade atual
- Migração gradual
- Fallback automático

## Monitoramento e Métricas

### Logs Específicos
```python
logger.info(f"Extra Memory: Legacy context generated")
logger.info(f"Extra Memory: Knowledge blocks selected: {selected_codes}")
logger.info(f"Extra Memory: Combined context length: {len(combined_context)}")
```

### Métricas de Eficácia
- Taxa de uso de knowledge blocks vs. sistema legado
- Impacto na qualidade das respostas
- Redução em questionamentos sobre credibilidade
- Melhoria no engajamento de clientes

### A/B Testing
- Grupo controle: apenas sistema atual
- Grupo teste: sistema híbrido
- Métricas: conversão, satisfação, reengajamento

## Arquivos relacionados - Implementação por Etapas

### **Etapa 1: Infraestrutura Base** (Preparar estrutura para integração)

1. **`lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py`**
   - Adicionar campos `knowledge_blocks_codes` e `auto_select_knowledge` aos SubAgents
   - Criar agente `knowledge_block_selector`

2. **`lexter_copilot/config_files/knowledge_blocks/credibilidade.yml`** *(novo)*
   - Criar blocos: `credibilidade_escritorio`, `legitimidade_servicos`, `comprovacao_competencia`

3. **`lexter_copilot/config_files/knowledge_blocks/reengajamento.yml`** *(novo)*
   - Criar blocos: `sinais_desconfianca`, `recuperacao_confianca`

4. **`lexter_copilot/external_services/knowledge_blocks_crud.py`**
   - Verificar/implementar métodos `get_many()` e `format_knowledge_blocks_for_prompt()`

5. **`lexter_copilot/models/knowledge_block.py`**
   - Validar estrutura do modelo KnowledgeBlock

---

### **Etapa 2: Lógica Híbrida** (Implementar sistema integrado)

1. **`lexter_copilot/agents/communication/whatsapp_internal/v4/chat_runner.py`**
   - Implementar `_generate_hybrid_context()`, `_select_relevant_knowledge_blocks()`
   - Modificar `_generate_extra_message()` para suportar sistema híbrido
   - Adicionar fallback para compatibilidade

2. **`lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py`** *(refinamento)*
   - Configurar agente `knowledge_block_selector` com instruções específicas
   - Ajustar parâmetros de temperatura e prompt

3. **`lexter_copilot/external_services/knowledge_blocks_crud.py`** *(refinamento)*
   - Otimizar métodos para seleção inteligente de blocos
   - Implementar cache se necessário

4. **`docs/features/20250524_CRIAR_JOB_FUP_INSTRUCAO/3_EXTRA_MEMORY_ATUAL.md`**
   - Consultar implementação atual para garantir compatibilidade

5. **`lexter_copilot/config_files/knowledge_blocks/credibilidade.yml`** *(refinamento)*
   - Ajustar exemplos baseado nos testes iniciais

---

### **Etapa 3: Configuração e Ativação** (Configurar agentes e monitoramento)

1. **`lexter_copilot/agents/communication/whatsapp_internal/v4/__init__.py`**
   - Adicionar `knowledge_block_selector` ao agent_map
   - Configurar knowledge_blocks para agentes específicos (Front Desk, Negotiation)

2. **`lexter_copilot/agents/communication/whatsapp_internal/v4/chat_runner.py`** *(finalização)*
   - Adicionar logs específicos para monitoramento
   - Implementar métricas de uso

3. **`lexter_copilot/external_services/feature_flags.py`**
   - Criar flag `HYBRID_EXTRA_MEMORY` se necessário para rollout gradual

4. **`lexter_copilot/config_files/knowledge_blocks/reengajamento.yml`** *(refinamento)*
   - Ajustar blocos baseado em feedback dos testes

5. **`lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py`** *(configuração final)*
   - Configurar `knowledge_blocks_codes` para Front Desk e Negotiation Agent
   - Ativar `auto_select_knowledge` conforme necessário

---

### **Arquivos de Consulta** (Necessários em todas as etapas)

- **`docs/features/20250524_CRIAR_JOB_FUP_INSTRUCAO/3_EXTRA_MEMORY_ATUAL.md`** - Referência da implementação atual
- **`lexter_copilot/agents/communication/whatsapp_internal/v4/chat_runner.py`** - Arquivo principal de modificação
- **`lexter_copilot/external_services/knowledge_blocks_crud.py`** - Interface com Knowledge Blocks
