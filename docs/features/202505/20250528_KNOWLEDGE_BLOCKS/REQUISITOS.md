# Feature: Knowledge Blocks (Blocos de Conhecimento)

## Arquitetura

### Conceito

Os Knowledge Blocks são blocos de texto com conhecimentos, técnicas e estratégias que podem ser dinamicamente fornecidos aos agentes durante o processamento. Diferente dos Support Docs que são documentos enviados ao cliente, os Knowledge Blocks são informações textuais que enriquecem o contexto do agente.

**Funcionalidade de Exemplos Aleatórios:** Cada knowledge block pode conter múltiplos exemplos que são randomicamente selecionados ao serem incluídos no prompt, garantindo variação na comunicação e evitando repetitividade dos agentes.

### Estrutura de Dados

- > `Request` (request_id) tem `Loops`
- > `Loop` tem:
    - **Preprocessamento** (seleção de knowledge blocks relevantes + seleção aleatória de exemplos)
    - **Processamento** (prompt principal + knowledge blocks com exemplos randomizados)
    - **Pós Processamento** (tool audit > tool call, conversao do texto para audio)

### Estrutura do Service

```
lexter_copilot/services/knowledge_blocks/
├── __init__.py
├── schemas.py          # Modelos Pydantic dos blocos
├── crud.py            # Funções GET MANY e GET ONE
└── assets/            # YAML files organizados por grupos
    ├── engajamento.yml
    ├── procedimentos.yml
    ├── faq.yml
    └── tecnicas.yml
```

### Configuração de Knowledge Blocks

- Múltiplos arquivos YAML organizados por categoria em `lexter_copilot/services/knowledge_blocks/assets/`
- Estrutura do bloco com exemplos aleatórios:
  ```yaml
  # assets/engajamento.yml
  urgencia_prazo_responsavel:
    name: Urgência de Prazo Responsável
    description: Técnicas para comunicar urgência de forma responsável
    content: |
      ## Comunicação sobre Prazos Críticos

      Use uma abordagem direta mas empática para comunicar urgência.
      Sempre forneça contexto específico sobre as consequências.
    examples:
      - |
        "Olá [Nome], notamos que faltam apenas 15 dias para o prazo final do seu recurso.
        Podemos ajudar a garantir que seus direitos sejam preservados."
      - |
        "Oi [Nome], seu prazo para apresentar documentação vence em 2 semanas.
        Vamos organizar tudo hoje para não perder essa oportunidade?"
      - |
        "Olá! Identificamos que você tem apenas 15 dias para finalizar seu processo.
        Que tal resolvermos isso agora para garantir que tudo corra bem?"

  estrategias_reativacao:
    name: Estratégias de Reativação
    description: Técnicas para reengajar clientes desengajados
    content: |
      ## Reengajamento de Clientes

      **Identificar sinais de desengajamento:**
      - Respostas curtas ou monossilábicas
      - Demora crescente entre respostas
      - Questionamentos sobre necessidade do processo

      **Técnicas de reativação:**
      - Relembrar benefícios concretos
      - Compartilhar casos de sucesso similares
      - Explicar consequências da não ação
    examples:
      - |
        "Entendo suas preocupações. A Dona Maria tinha dúvidas similares, mas após receber o BPC,
        conseguiu custear seus medicamentos sem comprometer a alimentação da família."
      - |
        "Sei que pode parecer burocrático, mas o Sr. João, que tem limitações parecidas com as suas,
        hoje recebe R$ 1.320 mensais que transformaram sua qualidade de vida."
      - |
        "Compreendo que é um processo longo. Mas lembre-se: cada mês sem o benefício são R$ 1.320
        que você deixa de receber e que não voltarão depois da aprovação."
  ```

### Vinculação aos Agents

Os agents terão knowledge blocks vinculados através de códigos, similar aos support docs:

```python
class SubAgent(BaseModel):
    # ... campos existentes ...
    knowledge_blocks_codes: List[str] = []  # Códigos dos blocos disponíveis
    auto_select_knowledge: bool = True       # Se deve selecionar automaticamente
```

## Cenários de Uso

### Cenário 1: Engajamento e Urgência

**Trigger:** Cliente em estágio específico e agente precisa de técnicas de engajamento

**Fluxo:**
1. Agent tem `knowledge_blocks_codes: ["urgencia_prazo_responsavel", "estrategias_reativacao"]`
2. `knowledge_blocks_crud.get_many(codes)` busca os blocos relevantes
3. Sistema seleciona aleatoriamente 1-2 exemplos de cada bloco
4. Blocos com exemplos randomizados são adicionados ao contexto do LLM
5. Agente usa as técnicas com variação natural na comunicação

### Cenário 2: Procedimentos Específicos

**Trigger:** Agente precisa executar procedimento específico (ex: explicar documentação)

**Fluxo:**
1. Agent "Ask Docs" tem códigos de procedimentos de documentação
2. Sistema carrega blocos através de `knowledge_blocks_crud.get_many()`
3. Exemplos são randomicamente selecionados para cada sessão
4. Agente tem acesso a scripts variados, evitando mensagens idênticas

### Cenário 3: FAQ Dinâmico

**Trigger:** Cliente faz pergunta que pode ser respondida com conhecimento específico

**Fluxo:**
1. LLM analisa pergunta do cliente
2. Sistema busca blocos de FAQ através dos códigos do agent
3. Exemplos de resposta são randomicamente selecionados
4. Agente usa informações variadas para resposta mais natural

## Implementação Técnica

### Classes e Modelos (`schemas.py`)

```python
from typing import List, Optional
from pydantic import BaseModel

class KnowledgeBlock(BaseModel):
    """Model for a knowledge block."""

    code: str                    # Identificador único
    name: str                   # Nome legível
    description: str            # Descrição do conteúdo
    content: str               # Texto completo do conhecimento
    examples: List[str] = []   # Lista de exemplos para seleção aleatória
    file_source: Optional[str] = None  # Arquivo YAML de origem (para debug)
```

### CRUD Operations (`crud.py`)

Principais funções necessárias:

- `get_one(code: str) -> Optional[KnowledgeBlock]` - Busca um bloco específico
- `get_many(codes: List[str]) -> List[KnowledgeBlock]` - Busca múltiplos blocos
- `get_all() -> List[KnowledgeBlock]` - Retorna todos os blocos disponíveis
- `load_all_knowledge_blocks() -> Dict[str, KnowledgeBlock]` - Carrega de todos os YAMLs

### Integração com Agents

Métodos principais no agent:

- `select_relevant_knowledge_blocks() -> List[KnowledgeBlock]` - Seleciona blocos do agent
- `format_knowledge_blocks_for_prompt(blocks) -> str` - Formata para o prompt com exemplos aleatórios
- `randomize_examples(block: KnowledgeBlock, max_examples: int = 2) -> List[str]` - Seleciona exemplos aleatoriamente

### Seleção Aleatória de Exemplos

```python
import random

def format_knowledge_blocks_for_prompt(blocks: List[KnowledgeBlock], max_examples_per_block: int = 2) -> str:
    """Formata knowledge blocks para inclusão no prompt com exemplos randomizados."""
    if not blocks:
        return ""

    formatted = "\n## CONHECIMENTOS E TÉCNICAS DISPONÍVEIS:\n\n"

    for block in blocks:
        formatted += f"### {block.name}\n"
        formatted += f"{block.content}\n\n"

        if block.examples:
            # Seleciona aleatoriamente até max_examples_per_block exemplos
            selected_examples = random.sample(
                block.examples,
                min(len(block.examples), max_examples_per_block)
            )
            formatted += "**Exemplos:**\n"
            for example in selected_examples:
                formatted += f"- {example}\n"
            formatted += "\n"

    formatted += "---\n"
    formatted += "Use essas informações e exemplos para enriquecer suas respostas de forma natural e variada.\n\n"

    return formatted
```

## Organização dos Arquivos YAML

### `assets/engajamento.yml`
- Técnicas de urgência responsável (com múltiplos exemplos de frases)
- Estratégias de reativação (com casos de sucesso variados)
- Motivação por benefícios tangíveis (com diferentes cálculos e exemplos)

### `assets/procedimentos.yml`
- Scripts de primeira interação (com variações de apresentação)
- Fluxo de solicitação de documentos (com diferentes abordagens)
- Orientações de assinatura digital (com exemplos variados de explicação)

### `assets/faq.yml`
- Informações sobre prazos e cronogramas (com diferentes formas de explicar)
- Documentação necessária por tipo de caso (com exemplos variados)
- Esclarecimentos sobre benefícios (com múltiplas formas de explicação)

### `assets/tecnicas.yml`
- Comunicação empática (com diferentes frases empáticas)
- Manejo de objeções (com variações de resposta)
- Linguagem simples e clara (com exemplos de simplificação)

## Fluxo de Integração

1. **Preprocessamento:**
   - `select_relevant_knowledge_blocks()` executa antes do invoke
   - `knowledge_blocks_crud.get_many()` busca blocos dos códigos do agent
   - Exemplos são randomicamente selecionados para cada bloco
   - Blocos com exemplos randomizados são formatados e adicionados ao contexto

2. **Processamento:**
   - LLM recebe prompt enriquecido com knowledge blocks e exemplos variados
   - Agente pode referenciar técnicas e usar exemplos como inspiração
   - Melhora qualidade, consistência e variação das respostas

3. **Pós-processamento:**
   - Log de quais blocos foram utilizados
   - Log de quais exemplos foram selecionados (para análise de efetividade)
   - Métricas de efetividade dos blocos e exemplos

## Configuração de Agents

### Exemplo: Front Desk
```python
front_desk = SubAgent(
    name="Front Desk",
    knowledge_blocks_codes=[
        "apresentacao_inicial",
        "solicitacao_documentos",
        "prazos_processos",
        "documentacao_necessaria"
    ],
    auto_select_knowledge=True
)
```

### Exemplo: Client Advocate
```python
client_advocate = SubAgent(
    name="Client Advocate",
    knowledge_blocks_codes=[
        "urgencia_prazo_responsavel",
        "estrategias_reativacao",
        "beneficios_tangveis",
        "comunicacao_empatica",
        "manejo_objecoes"
    ],
    auto_select_knowledge=True
)
```

## Migração Futura para Database

### Preparação
- Estrutura atual já está otimizada para operações GET
- Schemas Pydantic facilitarão migração para ORM
- CRUD separado permite trocar implementação facilmente

### Estratégia de Migração
1. **Fase 1:** Manter YAML como source of truth
2. **Fase 2:** Sincronizar YAML → Database
3. **Fase 3:** Database como source of truth
4. **Fase 4:** Interface de administração para edição
