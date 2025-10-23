# Diretrizes para Criação de Tasks em Direct Prompt

## Campos que NÃO devem estar presentes
- description
- expected_input
- expected_output
- output_template

## Campos Obrigatórios

### type
- Deve ser "direct_prompt"

### name
- Nome único da task em snake_case
- Exemplo: 'write_addressing_section'

### complete_prompt
- Lista de mensagens no formato:
  - role: "system" ou "user"
  - content: conteúdo do prompt
- O system prompt deve seguir a estrutura:

IMPORTANTE: Os campos de agent.role, agent.goal, agent.backstory e task.output_example devem ser preenchidos já na definição da task por valores apropriados. Eles não devem ser dinâmicos.

'''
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
'''

### custom_inputs
- Define as entradas dinâmicas que serão substituídas no prompt
- Cada entrada deve ter:
  - source: origem do dado (/path ou task anterior)
  - fields: lista de campos a serem extraídos
  - add_triple_backticks: booleano indicando se deve adicionar ``` ao redor do conteúdo

### params
- Parâmetros de configuração do LLM
- Campos comuns:
  - deployment_name: modelo a ser usado
  - temperature: temperatura da geração
  - timeout: tempo máximo em segundos

## Campos Opcionais

### matrix
- Configuração para processamento em matriz
- Tipos disponíveis:
  1. "items_in_list":
     - Itera sobre itens em uma lista no caso
     - Cria uma task para cada item
  2. "split_string_by_regex":
     - Divide texto por regex
     - Cria uma task para cada parte
- Exemplo:
'''
matrix:
  how: split_string_by_regex
  source: /write_strategy_section/0/output
  pattern: "^#\\s+(.+)$"
  description: Estratégia para o capítulo de mérito
'''

### validators
- Lista de validadores a serem aplicados ao output

### content_fixers
- Lista de fixers para ajustar o output após validação

### qa_task
- Nome da task QA para validar o output

## Exemplo Completo de Task em Direct Prompt

'''
write_addressing_section:
  type: direct_prompt
  complete_prompt:
    - role: system
      content: |
        Você está atuando como Redator Jurídico Sênior.

        Seu objetivo é: Elaborar documentos jurídicos persuasivos e objetivos.

        Histórico: Profissional experiente em redação jurídica com foco em clareza e precisão.

        Sua tarefa é escrever o endereçamento da petição inicial conforme o modelo padrão.

        Informações do cliente:
        {{client}}

        Detalhes do caso:
        {{case_breakdown}}
  custom_inputs:
    client:
      source: /client
      fields: ["text"]
    case_breakdown:
      source: /case_breakdown
      fields: ["text"]
  params:
    deployment_name: gpt-4
    temperature: 0.5
    timeout: 240
'''

### Boas Práticas para Menção a Documentos

- Usar formato padronizado conforme CaseDocument:
  - Identificador único: document_id no formato "DDD_[uuid12]"
  - Exemplo: DDD_abc123def456

- Padrões de citação:
  - Documento único: (DDD_abc123def456)
  - Múltiplos documentos: (DOCS. DDD_abc123def456, DDD_ghi789jkl012)
  - Incluir descrição após referência quando relevante:
    '''
    "Conforme demonstrado no contrato social (DDD_abc123def456 - Contrato Social da Empresa) e suas alterações posteriores (DOCS. DDD_def456ghi789, DDD_jkl012mno345 - 1º e 2º Aditivos)"
    '''

- Na estratégia narrativa:
  - Vincular documentos aos fatos narrados
  - Especificar document_id para cada prova documental
  - Exemplo:
    '''
    "3. Descumprimento Contratual:
       - Tipo: Narrativa factual
       - Documentos: (DOCS. DDD_abc123def456, DDD_ghi789jkl012) - notificações extrajudiciais
       - Conteúdo: Detalhamento das violações contratuais
       - Conectivos: 'Conforme demonstrado', 'Como evidenciado'"
    '''

- Campos relevantes ao citar documentos:
  - document_id: Identificador único
  - name: Nome do documento
  - document_type: Tipo/categoria
  - summary: Resumo do conteúdo
  - detailed_description: Descrição detalhada
  - case_related_description: Relevância para o caso

- Boas práticas adicionais:
  - Manter consistência no padrão de citação
  - Referenciar documentos em ordem cronológica quando aplicável
  - Usar document_type para agrupar documentos similares
  - Incluir tags relevantes para facilitar organização
