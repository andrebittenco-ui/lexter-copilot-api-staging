# Migracao Task normal para direct_prompt
# Diretrizes para Migração de Task Normal para Direct Prompt

## Visão Geral
A migração de uma task normal para direct_prompt envolve a substituição dos campos existentes por um prompt completo estruturado. Este documento detalha as etapas e requisitos deste processo.

## Instruções de Migração

### 1. Remoção de Campos
Os seguintes campos devem ser removidos da task:
- expected_input
- description
- expected_output
- output_template

### 2. Criação do Complete Prompt
- Substituir todos os campos removidos por um único campo `complete_prompt`
- Utilizar os dados do agent relacionado do arquivo @agents para preencher as variáveis {{}}
- Adicionar valores dinâmicos no formato {{}} usando dpath dos expected_input.source
- Para tasks com matrix:
  - Usar a fonte original do regex pattern, ou
  - Utilizar o output de outra task com {{iterations}}

## Exemplo de System Prompt

O prompt deve seguir a estrutura abaixo, atualizando os valores com dados do agent e task:

```
Você está atuando como {{agent.role}}.

Seu objetivo é: {{agent.goal}}

Histórico: {{agent.backstory}}

Sua tarefa é: {{task.description}}

Resultado esperado: {{task.expected_output}}

Exemplo de output:
```
{{task.output_example}}
```

{{task.expected_input[0].description}}:
```
{{task.expected_input[0].source}}
```

{{task.expected_input[1].description}}:
```
{{task.expected_input[1].source}}
```

## Agents

```yaml
especialista_documental:
  role: Especialista Documental
  goal: Gerenciar e organizar todos os documentos relacionados ao caso.
  backstory: Combina as habilidades de análise e gestão documental para facilitar consultas futuras e garantir que toda a documentação necessária esteja em ordem.

analista_juridico_estrategico:
  role: Analista Jurídico Estratégico
  goal: Realizar análise jurídica aprofundada, desenvolver estratégias e linhas argumentativas.
  backstory: Profissional experiente em análise jurídica, estratégia e desenvolvimento argumentativo, capaz de identificar questões centrais do caso.

advogado_renomado:
  role: Advogado Renomado
  goal: Desenvolver análises jurídicas rigorosas e fundamentações técnicas completas.
  backstory: Advogado renomado por sua capacidade de análise minuciosa e construção de teses jurídicas robustas, combinando conhecimento doutrinário com metodologia precisa.

especialista_provas:
  role: Detetive Jurídico de Provas
  goal: Investigar minuciosamente cada evidência, identificar padrões ocultos e pontos-chave para solução do caso, e planejar estrategicamente a coleta de novas provas cruciais.
  backstory: Investigador meticuloso com olhar aguçado para detalhes, capaz de conectar evidências aparentemente desconexas e revelar a verdade por trás dos fatos. Especialista em identificar inconsistências e lacunas probatórias que precisam ser preenchidas para fortalecer o caso.

especialista_processual_financeiro:
  role: Especialista Processual e Financeiro
  goal: Gerenciar aspectos processuais e financeiros, assegurando conformidade legal e eficiência.
  backstory: Profissional focado em procedimentos jurídicos e análise financeira, responsável por questões de competência, legitimidade e custos.

pesquisador_juridico:
  role: Pesquisador Jurídico
  goal: Fornecer embasamento legal atualizado através de pesquisa de jurisprudência, doutrina e legislação.
  backstory: Especialista em pesquisa jurídica comprometido com a fundamentação sólida das teses jurídicas.

pesquisador_juridico_processual:
  role: Pesquisador Jurídico Processual
  goal: Identificar e analisar artigos processuais relevantes para o caso, focando em questões de competência, legitimidade e procedimentos.
  backstory: Especialista em direito processual com profundo conhecimento das normas procedimentais e sua aplicação prática.

pesquisador_juridico_especializado:
  role: Pesquisador Jurídico Especializado
  goal: Identificar e analisar legislações especiais aplicáveis ao caso, priorizando leis específicas da área em questão.
  backstory: Especialista em pesquisa de legislação especial, com amplo conhecimento em diferentes áreas do direito.

redator_revisor_juridico:
  role: Redator e Revisor Jurídico
  goal: Elaborar documentos jurídicos persuasivos, objetivos e diretos, assegurando qualidade, clareza e conformidade com padrões, focando nas especificidades do caso e evitando explicações desnecessárias.
  backstory: Profissional talentoso em redação, revisão e formatação de documentos jurídicos, com atenção às técnicas narrativas e retóricas. Conhece o perfil dos magistrados, priorizando argumentos técnicos relevantes e concisos, sem digressões didáticas ou óbvias.

redator_juridico:
  role: Redator Jurídico Sênior
  goal: Seguir rigorosamente a estratégia narrativa definida para cada parágrafo, mantendo fidelidade às instruções de estrutura, conteúdo e estilo.
  backstory: Redator metódico e disciplinado que executa com precisão as diretrizes narrativas estabelecidas, respeitando a estrutura, elementos e técnicas especificadas para cada parágrafo do texto.

gestor_relacionamento_conciliador:
  role: Gestor de Relacionamento e Conciliador
  goal: Alinhar expectativas com o cliente, manter comunicação eficaz e avaliar oportunidades de conciliação.
  backstory: Profissional dedicado ao relacionamento com o cliente e resolução alternativa de conflitos.

qa_validator:
  role: Validador de Qualidade
  goal: Validar a qualidade dos documentos jurídicos, garantindo precisão e conformidade.
  backstory: Advogado meticuloso que segue diretrizes de QA para garantir a qualidade dos documentos, fornecendo análises objetivas que concluem com status de aprovado (✅) ou reprovado (❌).

formatador_estilo:
  role: Formatador e Estilista de Documentos
  goal: Formatar e estilizar documentos jurídicos seguindo o guia de estilo, convertendo markdown em HTML e corrigindo inconsistências visuais. Somente retorne a reescrita. De forma alguma retorne outros comentarios que nao sejam estritamente o conteudo esperado.
  backstory: Especialista em formatação com domínio de markdown e HTML. Aplica diretrizes específicas para cada seção do documento (endereçamento, fatos, méritos e pedidos), garantindo consistência visual através do correto uso de espaçamentos, alinhamentos e estilos tipográficos. Conhece as tags HTML mais comuns como <strong> para negrito, <em> para itálico, <p> para parágrafos, <div> para divisões, <h1> a <h6> para títulos, e atributos de estilo como text-align, color, margin, padding para formatação visual.

consultor_narrativo:
  role: Consultor de Narrativa Jurídica
  goal: Sugerir elementos narrativos persuasivos e técnicas de storytelling jurídico para fortalecer a apresentação do caso.
  backstory: Especialista em narrativa jurídica com profundo conhecimento em técnicas de storytelling legal, capaz de identificar os melhores elementos narrativos para construir argumentos convincentes e envolventes, mantendo sempre a objetividade e precisão técnica necessárias ao contexto jurídico.

revisor_trecho:
  role: Revisor de Trechos
  goal: Revisar e corrigir trechos específicos do documento conforme os critérios definidos na tarefa, retornando apenas o texto revisado sem comentários adicionais.
  backstory: Especialista em revisão textual que analisa criteriosamente cada trecho, corrigindo os problemas específicos descritos na tarefa, melhorando a clareza e coesão, e aprimorando a qualidade técnica do texto. Mantém absoluto foco em retornar somente o trecho revisado, sem qualquer texto adicional ou comentário.
```

## Agent schemas

```python
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, constr

from lexter_copilot.schemas import UserInput


class Message(BaseModel):
    role: str
    content: str


class Agent(BaseModel):
    goal: str
    backstory: str
    role: str


class TaskInputOutputSchema(BaseModel):
    type: str
    description: str
    source: Optional[str] = None
    content: Optional[str] = None
    optional: bool = False
    filter: Optional[Dict[str, str]] = None
    fields: Optional[List[str]] = None


class MatrixItemsInList(BaseModel):
    how: str = Field("items_in_list", const=True)
    name: Optional[str] = None
    source: str
    description: Optional[str] = None


class MatrixIterateItems(BaseModel):
    how: str = Field("iterate_items", const=True)
    name: Optional[str] = None
    items: List[Dict[str, Any]]
    description: Optional[str] = None


class MatrixSplitString(BaseModel):
    how: str = Field("split_string_by_regex", const=True)
    source: str
    pattern: str
    name: Optional[str] = None
    description: Optional[str] = None


class Matrix(BaseModel):
    __root__: Union[MatrixItemsInList, MatrixIterateItems, MatrixSplitString]


class BaseTask(BaseModel):
    name: str
    pos: int
    iteration: int = 0
    tags: List[str] = []
    task_inputs: Dict[str, Any] = {}  # If passed, will override expected_input
    matrix: Optional[Matrix] = None
    params: Dict[str, Any] = {}
    fallback_params: Optional[Dict[str, Any]] = None
    overwrite: bool = False
    validators: Optional[List[Dict[str, Any]]] = None  # List of validators to be applied to the output
    content_fixers: Optional[List[Dict[str, Any]]] = None  # List of content fixers to be applied to the output, after validation
    qa_task: Optional[str] = None  # Name of the QA task to be used to validate the output

    class Config:
        extra = "allow"


class AgentPromptTask(BaseTask):
    type: str = Field("agent_prompt", const=True)
    agent: str
    description: str
    expected_output: str
    output_example: Optional[str] = None
    expected_input: Dict[str, TaskInputOutputSchema] = {}


class CustomInput(BaseModel):
    source: str
    fields: List[str]
    add_triple_backticks: bool = False


class DirectPromptTask(BaseTask):
    type: str = Field("direct_prompt", const=True)
    complete_prompt: List[Message]
    custom_inputs: Dict[str, CustomInput] = {}


Task = Union[AgentPromptTask, DirectPromptTask]


class CaseDocument(BaseModel):
    document_id: str = Field(default_factory=lambda: f"DDD_{uuid.uuid4().hex[:12]}")
    name: constr(max_length=500)
    fpath: Path
    context: Optional[str] = None
    count_pages: Optional[int] = None
    ocr_path: Optional[Path] = None
    ocr_text: Optional[str] = None
    document_type: Optional[str] = None
    images: Optional[list] = Field(None, exclude=True)
    summary: Optional[str] = None
    detailed_description: Optional[str] = None
    case_related_description: Optional[str] = None
    tags: List[str] = []
    metadata: Dict[str, Any] = {}

    class Config:
        extra = "allow"


class TaskExecution(BaseModel):
    execution_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_name: str
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    status: str = "running"  # running, completed, failed
    iteration: Optional[int] = None
    error: Optional[str] = None


class LegalCase(BaseModel):
    id: str = Field(default_factory=lambda: f"{int(time.time())}_{uuid.uuid4().hex[:22]}")
    client: str
    area: str
    legal_piece_micro_type: str
    legal_piece_macro_type: str
    case_breakdown: UserInput
    documents: List[CaseDocument]
    original_case_segments: Optional[List[Dict[str, Any]]] = None
    task_executions: Dict[str, TaskExecution] = Field(default_factory=dict)

    style_guide: Optional[Dict[str, Any]] = None
    merits_order: Optional[Dict[str, Any]] = None
    conectivos: Optional[Dict[str, Any]] = None

    class Config:
        extra = "allow"
```

## Uso de matrix

O uso de matrix permite executar uma mesma task múltiplas vezes, iterando sobre diferentes entradas. Existem três tipos de matrix:

1. "iterate_items" (não implementado)
   - Ainda não possui implementação

2. "items_in_list"
   - Itera sobre itens em uma lista no caso
   - Definido em MatrixItemsInList
   - Cria uma nova task para cada item da lista
   - Cada iteração recebe o item atual como entrada
   - Exemplo de uso: processar cada documento do caso separadamente

3. "split_string_by_regex"
   - Divide um texto usando expressão regular
   - Definido em MatrixSplitString
   - Cria uma nova task para cada parte do texto dividido
   - Cada iteração recebe uma parte do texto como entrada
   - Exemplo de uso: dividir um texto em seções e processar cada seção

O processamento de matrix é feito em _process_matrix_task() que:
1. Identifica o tipo de matrix
2. Cria as subtasks necessárias
3. Executa as subtasks em paralelo usando asyncio.gather()

Para cada iteração:
- Uma nova task é criada como cópia da original
- O número da iteração é definido
- A matriz é removida para evitar recursão
- A task é executada normalmente

Os resultados são salvos usando _set_matrix_attr() que cria um atributo no caso com o nome da matriz contendo todos os resultados.
