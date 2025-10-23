# Diretrizes para Criação de Tasks de QA em Direct Prompt

Se for uma task de QA padrão:
- Ela deve ter TODOS os mesmos inputs da task que será validada. Ou seja, qualquer campo em {{}} ou no expected_input ou custom_inputs tambem devem estar presentes na task de QA.
- Alem disso, ela deve seguir exatamente o mesmo `matrix`.
- Por fim, ela deve analisar se o output da task que será validada está de acordo com o solicitado.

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
- Exemplo: 'qa_check_facts'

### complete_prompt
- Lista de mensagens no formato:
  - role: "system" ou "user"
  - content: conteúdo do prompt
- O system prompt deve seguir a estrutura:


IMPORTANTE: Os campos de agent.role, agent.goal, agent.backstory e task.output_example devem ser preenchidos ja na definicao da task por valores apropriados. Eles não devem ser dinâmicos.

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
  - deployment_name: 'claude-3-5-sonnet' para QA
  - temperature: temperatura baixa (0.0-0.3)
  - timeout: tempo máximo em segundos

### tags
- Lista de tags para categorização
- Sempre incluir tag 'qa'
- Exemplo: '["qa", "facts_validation"]'

## Exemplo Completo de Task QA em Direct Prompt

'''
qa_check_facts:
  type: direct_prompt
  complete_prompt:
    - role: system
      content: |
        Você está atuando como {{agent.role}}.

        Seu objetivo é: {{agent.goal}}

        Histórico: {{agent.backstory}}

        Sua tarefa é verificar se existem fatos na petição que não constam no input original do caso.

        Texto original do caso:
        {{case_breakdown}}

        Capítulo de fatos da petição:
        {{facts_section}}
  custom_inputs:
    case_breakdown:
      source: /case_breakdown
      fields: ["text"]
    facts_section:
      source: /write_facts_section/0/output
      fields: ["content"]
  params:
    deployment_name: claude-3-5-sonnet
    temperature: 0.1
    timeout: 120
  tags: ["qa", "facts_validation"]
'''
