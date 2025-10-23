# Status Dinamico por Etapa

Objetivo: Implementar forma de alterar o status dinamico dependendo do contexto (a principio, dependendo da etapa do lead e do tipo de caso)

Implementação atual está no arquivo [docs/APPLICANT_CONFIG/DYNAMIC_STATUS.md](docs/APPLICANT_CONFIG/DYNAMIC_STATUS.md)

## Exemplo de Implementação

O `dynamic_status_by_lead_stage` é um dicionário que permite definir diferentes status dinâmicos baseados na etapa atual do lead. Isso possibilita uma experiência mais contextualizada e relevante para cada fase do processo.

### Estrutura do Dicionário

```python
# applicant_config.dynamic_status_by_lead_stage

# Exemplo de estrutura do dynamic_status_by_lead_stage
{
    "Triagem": {
        "order": 1,
        "content": """
# FASE 1: TRIAGEM INICIAL
Status Dinâmico:
- ⏳ Tipo de demanda: A definir
- ⏳ Subcategoria: A definir
- ⏳ Verificação de requisitos mínimos:
    - ⏳ Documentação básica
    - ⏳ Comprovação inicial de elegibilidade
    - ⏳ Documentos pessoais
"""
    },

    "Em Fechamento Comercial": {
        "order": 2,
        "content": """
# FASE 2: CONTRATAÇÃO
Status Dinâmico:
- ⏳ Apresentação da proposta
- ⏳ Alinhamento de honorários
- ⏳ Assinatura do contrato:
    - ⏳ Envio da minuta
    - ⏳ Revisão pelo cliente
    - ⏳ Coleta de assinaturas
"""
    },

    "documentacao": {
        "order": 3,
        "content": """
# FASE 3: DOCUMENTAÇÃO COMPLETA
Status Dinâmico:
- ⏳ Documentação específica do caso:
    - ⏳ Documentos principais
    - ⏳ Documentos complementares
- ⏳ Documentação pessoal:
    - ⏳ Documentos de identificação
    - ⏳ Comprovantes de residência e renda
"""
    }
}
```

### Uso no Sistema

Quando um lead muda de etapa, o sistema automaticamente atualiza o status dinâmico exibido, carregando o template correspondente à nova etapa. Por exemplo:

1. Durante a `Triagem`, o sistema exibe o status focado em identificação da demanda
2. Ao avançar para contratação, o status muda para focar em aspectos contratuais
3. Na fase de documentação, o status se concentra nos documentos necessários

### Exemplo para BPC/LOAS

```
# Exemplo específico para caso de BPC/LOAS
dynamic_status_by_lead_stage = {
    "Triagem": """
# FASE 1: TRIAGEM INICIAL - BPC/LOAS
Status Dinâmico:
- ⏳ Tipo de demanda: BPC/LOAS
- ⏳ Subcategoria: Por idade ou deficiência
- ⏳ Verificação de requisitos mínimos:
    - ⏳ Documentação médica (para deficiência)
    - ⏳ Comprovação de renda familiar
    - ⏳ Verificação de idade (para BPC idoso)
""",

    "Em Fechamento Comercial": """
# FASE 2: CONTRATAÇÃO - BPC/LOAS
Status Dinâmico:
- ⏳ Apresentação da proposta de honorários
- ⏳ Explicação do processo junto ao INSS
- ⏳ Assinatura do contrato e procuração
""",

    "documentacao": """
# FASE 3: DOCUMENTAÇÃO - BPC/LOAS
Status Dinâmico:
- ⏳ Documentação específica:
    - ⏳ Laudos médicos detalhados (para deficiência)
    - ⏳ Comprovantes de renda de todos os familiares
    - ⏳ Inscrição/atualização no CadÚnico
- ⏳ Documentação pessoal:
    - ⏳ RG, CPF e comprovante de residência
    - ⏳ Composição familiar documentada
"""
}
```

Esta implementação permite que o assistente mantenha o contexto apropriado em cada etapa do processo, melhorando a experiência do usuário e a eficiência do atendimento.


### Roteiros e detalhamento por etapa

`guidelines_by_stage.json`
```python
{
  "unknown": {
    "Triagem": {
      "roteiro": """
# Triagem Inicial
Identificar o tipo de demanda jurídica do cliente para direcionar ao fluxo correto.
Tipos de demanda válidos: BPC Loas, Maternidade, Aposentadoria, Auxílio Doença, Pensão por Morte.
É obrigatório classificar a demanda em um desses tipos.
""",
      "formato_output": """
#### TRIAGEM INICIAL:
- ⏳ __Tipo de demanda:__ {{tipo_de_demanda}}
- ⏳ __Subcategoria:__ Pendente

Onde tipo_de_demanda deve ser um dos seguintes valores:
- BPC Loas
- Maternidade
- Aposentadoria
- Auxílio Doença
- Pensão por Morte
"""
    }
  },
  "BPC Loas": {
    "Triagem": {
      "roteiro": """
# BPC/LOAS - Benefício de Prestação Continuada
O BPC/LOAS é um benefício assistencial que garante um salário mínimo mensal a idosos com 65 anos ou mais e pessoas com deficiência de qualquer idade, que comprovem não possuir meios de prover a própria manutenção nem de tê-la provida por sua família.

## Requisitos mínimos:
- Idade mínima de 65 anos ou deficiência comprovada
- Renda familiar per capita inferior a 1/4 do salário mínimo
- Inscrição no CadÚnico atualizada
- Documentação médica (para deficiência)
- Comprovação de renda familiar
""",
      "formato_output": """
#### TRIAGEM INICIAL:
- ⏳ __Tipo de demanda:__ BPC Loas
- ⏳ __Subcategoria:__ Pendente
- ⏳ __Verificação de requisitos mínimos:__
    - ⏳ Idade mínima de 65 anos ou deficiência comprovada
    - ⏳ Renda familiar per capita inferior a 1/4 do salário mínimo
    - ⏳ Inscrição no CadÚnico atualizada
    - ⏳ Documentação médica (para deficiência)
    - ⏳ Comprovação de renda familiar
"""
    },
    "Em Fechamento Comercial": {
      "roteiro": """
# Fechamento Comercial - BPC/LOAS
Nesta fase, apresentamos a proposta de honorários e explicamos o processo de contratação para casos de BPC/LOAS.

## Pontos importantes:
- Apresentação detalhada dos honorários
- Explicação dos custos processuais
- Processo de contratação e documentação necessária
- Próximos passos após a contratação
""",
      "formato_output": """
#### FECHAMENTO COMERCIAL:
- ⏳ __Apresentação da proposta:__ Pendente
    - ⏳ Honorários explicados
    - ⏳ Custos processuais detalhados
- ⏳ __Contratação:__ Pendente
    - ⏳ Contrato enviado
    - ⏳ Procuração enviada
    - ⏳ Documentos assinados
- ⏳ __Próximos passos:__ Pendente
    - ⏳ Agendamento de coleta de documentos
    - ⏳ Explicação do processo junto ao INSS
"""
    }
  },
  "Maternidade": {
    "Triagem": {
      "roteiro": """
# Salário Maternidade
O Salário Maternidade é um benefício previdenciário pago às seguradas do INSS durante o período de afastamento por nascimento de filho, adoção ou guarda judicial para fins de adoção.

## Requisitos mínimos:
- Comprovação de segurada do INSS
- Situação atual (gravidez/nascimento/adoção/guarda judicial)
- Data prevista ou ocorrida do parto/adoção/guarda judicial
- Comprovação de atividade/contribuição
- Documentação comprobatória necessária
- Status de procedimentos junto ao empregador ou INSS
""",
      "formato_output": """
#### TRIAGEM INICIAL:
- ⏳ __Tipo de demanda:__ Maternidade
- ⏳ __Subcategoria:__ Pendente
- ⏳ __Verificação de requisitos mínimos:__
    - ⏳ Comprovação de segurada do INSS
    - ⏳ Situação atual (gravidez/nascimento/adoção/guarda judicial)
    - ⏳ Data prevista ou ocorrida do parto/adoção/guarda judicial
    - ⏳ Comprovação de atividade/contribuição
    - ⏳ Documentação comprobatória necessária
    - ⏳ Status de procedimentos junto ao empregador ou INSS
"""
    }
  }
}
```


Por agora, todo chat iniciado do Carreira Advogados vai comecar com a etapa `Triagem` e o tipo de demanda `BPC/LOAS`, mas o `lexter-whatsapp-server-bsp` quem vai fazer isso.


## Subtasks
- [] `lexter-copilot-api`: Alterar o codigo que hoje atualiza o `dynamic_status` para atualizar tambem o `dynamic_status_by_lead_stage`
- [] `lexter-copilot-addin`: Implementar o front para mostrar o dynamic_status_by_lead_stage
- [] `lexter-whatsapp-server-bsp`: Adicionar o `Chat.legal_matter_category` e o `Chat.lead_stage` no `Chat` e disponibilizar a rota no `lexter_copilot/external_services/bsp_server/api_client.py`
- [] `lexter-copilot-api`: Criar script de migração que atualiza o `applicant_config.dynamic_status_by_lead_stage` com base no `applicant_config.dynamic_status`
- [] `lexter-copilot-api`: Criar script que remove o `applicant_config.dynamic_status` (rodar depois que o front estiver apontando para o `dynamic_status_by_lead_stage` estavel por um tempo)

---

- [] `lexter-copilot-api`: Implemntar agente que atualiza o `legal_matter_category` caso ele seja None
- [] `lexter-whatsapp-server-bsp`: Disponibilizar rota para atualizar o `Chat.legal_matter_category`
