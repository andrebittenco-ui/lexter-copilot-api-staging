# Como Criar um Roteiro de Triagem de Benefício

## 🎯 OBJETIVO MACRO E DIRETRIZES FUNDAMENTAIS

### Propósito do Roteiro
O roteiro de triagem tem como **objetivo principal** realizar a **classificação e triagem técnica** do caso, determinando:
- ✅ **Elegibilidade legal** do cliente para o benefício
- ✅ **Viabilidade jurídica** da demanda
- ✅ **Documentação necessária** para prosseguir
- ✅ **Critérios técnicos** que devem ser atendidos
- ✅ **Estratégia de abordagem comercial** adequada ao perfil do caso

### O Que o Roteiro NÃO Deve Conter
- ❌ **Valores específicos de honorários** ou tabelas de preços
- ❌ **Informações financeiras internas** do escritório
- ❌ **Promessas de resultado** ou garantias de sucesso
- ❌ **Orientações sobre contratação** sem base técnica

### Seção de Estratégia de Vendas - Diretrizes
A seção de estratégia de vendas **DEVE CONTER:**
- ✅ **Perfil do cliente** ideal para este tipo de benefício
- ✅ **Pontos de dor** comuns que o benefício resolve
- ✅ **Argumentos técnicos** que sustentam a viabilidade
- ✅ **Objeções frequentes** e como respondê-las tecnicamente
- ✅ **Diferenciais jurídicos** do escritório para este benefício
- ✅ **Timing ideal** para abordagem comercial durante a triagem

### Foco Balanceado
O roteiro deve ser **técnico-jurídico** na triagem, mas **comercialmente inteligente** na condução do processo, garantindo que casos viáveis sejam adequadamente convertidos.

---

## 📋 PROCESSO DE CRIAÇÃO EM ETAPAS

### Metodologia Recomendada
Para gerar a estrutura e o arquivo, siga estas etapas obrigatórias:

#### 1️⃣ **Primeira Versão - Draft Detalhado**
- Criar arquivo inicial com sufixo `_draft_detalhado`
- Estruturar com base nos templates e exemplos existentes
- Incluir todos os critérios legais conhecidos
- **Arquivo:** `[nome_beneficio]_draft_detalhado.yml`

#### 2️⃣ **Pesquisas Online Especializadas**
Realizar **4 buscas distintas** para enriquecer o conteúdo:

**A) Detalhamentos Específicos**
- Buscar legislação atual, jurisprudência recente, mudanças normativas
- Foco: aspectos técnicos, requisitos legais, prazos, valores atualizados
- **Arquivo:** `[nome_beneficio]_web_detalhamento.md`

**B) Ferramentas e Soluções Existentes**
- Pesquisar sistemas, plataformas, ferramentas disponíveis para o benefício
- Foco: meios de solicitação, documentos digitais, processos online
- **Arquivo:** `[nome_beneficio]_web_solutions_and_tools.md`

**C) Casos Reais e Curiosidades**
- Buscar casos práticos, situações atípicas, precedentes relevantes
- Foco: exceções, casos limítrofes, situações não convencionais
- **Arquivo:** `[nome_beneficio]_real_cases_and_intriguing_cases.md`

**D) Estratégias de Vendas e Abordagem Comercial**
- Pesquisar perfis de clientes, objeções comuns, argumentos de vendas
- Foco: como outros escritórios abordam este benefício, pontos de dor do cliente
- **Arquivo:** `[nome_beneficio]_web_sales_strategy.md`

#### 3️⃣ **Relatório Final**
- Consolidar todas as informações coletadas
- **Garantir concisão** e eliminar redundâncias
- Validar contra checklist de qualidade
- **Arquivo final:** `[nome_beneficio]_triagem.yml`

### ⚠️ Requisitos de Qualidade Final
- **Conciso:** Informações essenciais sem repetições
- **Atual:** Dados atualizados e legislação vigente
- **Prático:** Aplicável por qualquer agente
- **Completo:** Cobrindo todos os cenários relevantes
- **Comercialmente efetivo:** Com estratégia de conversão clara

---

## Estrutura de Pastas e Localização dos Arquivos

### Organização das Pastas

A estrutura de pastas em `lexter_copilot/services/benefits/assets/benefit_stages/` é organizada por área do direito:

```
benefit_stages/
├── consumidor/
│   ├── disputa_aerea/
│   │   └── disputa_aerea_triagem.yml
│   └── plano_saude_negativa/
│       └── plano_saude_negativa_triagem.yml
├── previdenciarios/
│   ├── auxilio_maternidade/
│   │   └── auxilio_maternidade_triagem.yml
│   ├── bpc_idoso/
│   │   └── bpc_idoso_triagem.yml
│   └── bpc_pcd/
│       └── bpc_pcd_triagem.yml
└── trabalhista/
    └── vinculo_empregaticio/
        └── vinculo_empregaticio_triagem.yml
```

### Como Criar um Novo Arquivo

1. **Identifique a categoria jurídica:**
   - `consumidor/` - Direito do consumidor (disputas aéreas, planos de saúde, etc.)
   - `previdenciarios/` - Benefícios previdenciários e assistenciais (BPC, aposentadoria, etc.)
   - `trabalhista/` - Direito do trabalho (vínculos, rescisões, etc.)

2. **Crie a pasta do benefício:**
   ```bash
   mkdir -p lexter_copilot/services/benefits/assets/benefit_stages/[categoria]/[nome_beneficio]/
   ```

3. **Crie o arquivo de triagem:**
   ```bash
   touch lexter_copilot/services/benefits/assets/benefit_stages/[categoria]/[nome_beneficio]/[nome_beneficio]_triagem.yml
   ```

### Exemplos de Criação

**Para um novo benefício previdenciário (ex: aposentadoria):**
```bash
mkdir -p lexter_copilot/services/benefits/assets/benefit_stages/previdenciarios/aposentadoria_idade/
touch lexter_copilot/services/benefits/assets/benefit_stages/previdenciarios/aposentadoria_idade/aposentadoria_idade_triagem.yml
```

**Para um novo benefício de consumidor (ex: danos morais banco):**
```bash
mkdir -p lexter_copilot/services/benefits/assets/benefit_stages/consumidor/danos_morais_banco/
touch lexter_copilot/services/benefits/assets/benefit_stages/consumidor/danos_morais_banco/danos_morais_banco_triagem.yml
```

**Para um novo benefício trabalhista (ex: horas extras):**
```bash
mkdir -p lexter_copilot/services/benefits/assets/benefit_stages/trabalhista/horas_extras/
touch lexter_copilot/services/benefits/assets/benefit_stages/trabalhista/horas_extras/horas_extras_triagem.yml
```

### Convenções de Nomenclatura

- **Pasta da categoria**: minúscula, sem acentos
- **Pasta do benefício**: snake_case, descritiva
- **Arquivo**: `[nome_beneficio]_triagem.yml`
- **ID no arquivo**: `"[nome_beneficio]_triagem"`

## Estrutura Obrigatória do Arquivo YAML

Todos os arquivos de triagem devem seguir esta estrutura:

```yaml
id: "nome_beneficio_triagem"
benefit_id: "nome_beneficio"
stage: "SCREENING"
next_benefit_stage_id: null  # ou próximo estágio
guideline: |
  # [CONTEÚDO DO ROTEIRO AQUI]
initial_required_tasks:
  - title: "..."
    description: "..."
    priority: "HIGH|MEDIUM|LOW"
    due_date_config:
      business_days_from_now: X
      time_of_day: [HH, MM]
      time_zone: "America/Sao_Paulo"
```

## Estrutura Obrigatória da Guideline

### 1. Título Principal
```markdown
# ROTEIRO PARA TRIAGEM [NOME DO BENEFÍCIO]
```

### 2. Critérios de Elegibilidade
Lista clara e objetiva dos requisitos básicos:
```markdown
## CRITÉRIOS DE ELEGIBILIDADE
- Critério 1 (idade, renda, etc.)
- Critério 2 (documentação)
- Critério 3 (situação específica)
- Critério N (prazos, limitações)
```

### 3. Perguntas-Chave
Perguntas diretas para verificação rápida:
```markdown
## PERGUNTAS-CHAVE
- "Pergunta direta sobre critério principal?"
- "Pergunta sobre documentação?"
- "Pergunta sobre situação atual?"
```

### 4. Questões Comuns
Problemas frequentes que podem desqualificar:
```markdown
## QUESTÕES COMUNS
- Problema comum 1 - como lidar
- Problema comum 2 - orientação
- Problema comum 3 - verificação necessária
```

### 5. Seções Numeradas (Fluxo de Triagem)
Detalhamento passo a passo do processo:
```markdown
## 1. VERIFICAÇÃO INICIAL
**Objetivo:** O que verificar nesta etapa
- Perguntas específicas
- Orientações para o agente
- Critérios de aprovação/reprovação

## 2. DOCUMENTAÇÃO
**Documentos necessários:**
- Lista de documentos obrigatórios
- Documentos opcionais
- Alternativas aceitas

## N. OUTRAS VERIFICAÇÕES...
```

### 6. Conclusão
```markdown
## CONCLUSÃO
Use as tools corretas para finalizar a triagem.
```

### 7. Informações Importantes
Resumo dos dados-chave:
```markdown
## INFORMAÇÕES IMPORTANTES
- Valor de referência atual: R$ X
- Prazo prescricional: X anos
- Idade mínima/máxima: X anos
- Outras informações críticas
```

### 8. Instruções Específicas
Checklist final e diferenças importantes:
```markdown
## INSTRUÇÕES ESPECÍFICAS PARA TRIAGEM DE [BENEFÍCIO]

**ETAPAS DE TRIAGEM:**
1. Tipo de demanda: [Nome da demanda]
2. Subcategoria: [Categorias específicas]
3. Verificação de requisitos mínimos:
   - ✅ Requisito 1
   - ✅ Requisito 2
   - ✅ Requisito N

**DIFERENÇAS IMPORTANTES:**
- Diferença 1 vs outros benefícios
- Diferença 2 específica
- Diferença N crítica
```

## Padrões de Sucesso dos Exemplos Analisados

### A. Linguagem Empática e Orientativa
**Exemplo BPC Idosos:**
- ✅ `"Saber quem mora com você e quanto cada um ganha é importante..."`
- ✅ `"Fique tranquilo que quando chegar a hora poderemos te auxiliar"`

**Exemplo Disputas Aéreas:**
- ✅ `"A Resolução 400 da ANAC garante assistência..."`
- ✅ `"Nunca prometer valor exato; explicar que o juiz definirá"`

### B. Perguntas Bem Estruturadas
**Abertas para contexto:**
- "Qual foi o principal problema que você enfrentou?"
- "Quanto mais ou menos você recebe dessa renda?"

**Fechadas para critérios:**
- "Você tem mais de 65 anos?"
- "Possui laudos médicos que comprovem a deficiência?"

**Esclarecedoras:**
- "Quando você diz X, pode explicar melhor?"
- "Se adoção: qual a idade da criança?"

### C. Orientações Técnicas Claras
**Para agentes:**
- `"É importante sempre fazer essa pergunta se a renda per capita da família for maior que o permitido"`
- `"Se o consumidor assinou quitação ou aceitou acordo final, desqualificar"`

**Para cálculos:**
- `"Limite: 1/4 do salário mínimo = R$ 379,50"`
- `"No cálculo da renda per capita são desconsiderados..."`

### D. Tratamento de Exceções
**Casos especiais identificados:**
- Gastos com saúde (BPC)
- Perda de qualidade de segurada (Auxílio Maternidade)
- Assistência adequada prestada (Disputas Aéreas)
- Documentação incompleta vs documentação pendente

## Elementos Essenciais para Qualidade

### A. Linguagem e Tom
- **Clara e acessível**: Evite jargão jurídico excessivo
- **Empática**: Use linguagem que tranquilize o cliente
- **Direta**: Perguntas objetivas que gerem respostas úteis
- **Explicativa**: Sempre explique o "porquê" dos critérios

### B. Estrutura de Perguntas
- **Abertas para contexto**: "Qual sua situação atual?"
- **Fechadas para critérios**: "Você tem mais de 65 anos?"
- **Esclarecedoras**: "Quando você diz X, pode explicar melhor?"
- **Orientativas**: "Para este benefício, é necessário que..."

### C. Tratamento de Exceções
- **Casos limítrofes**: Quando a renda está no limite
- **Documentação incompleta**: O que fazer quando falta documentação
- **Situações especiais**: Casos que fogem do padrão
- **Recursos alternativos**: Outras opções se não qualificar

### D. Informações de Contexto
- **Valores atualizados**: Salário mínimo, limites de renda
- **Prazos legais**: Prescrição, decadência, carência
- **Alterações recentes**: Mudanças na legislação
- **Jurisprudência relevante**: Entendimentos consolidados

## Aspectos Técnicos Detalhados

### 1. Cálculos e Fórmulas
**Exemplos dos roteiros analisados:**
- **BPC PCD**: R$ 379,50 (1/4 salário mínimo)
- **BPC Idoso**: R$ 759,00 (1/2 salário mínimo)
- **Disputas Aéreas**: R$ 60.720 (limite Juizado Especial)
- **Auxílio Maternidade**: 10 meses carência

### 2. Descontos e Abatimentos
**Gastos com saúde (BPC):**
- Medicamentos: R$ 40,00
- Consultas não-SUS: R$ 81,00
- Serviços não-SUAS: R$ 29,00
- Fraldas: R$ 89,00
- Alimentação especial: R$ 109,00

### 3. Prazos Críticos
- **BPC**: Não há prazo prescricional
- **Disputas Aéreas**: 5 anos
- **Auxílio Maternidade**: Até final do período de 120/14 dias
- **Geral**: Cadastro Único deve estar atualizado nos últimos 2 anos

### 4. Diferenciação por Categoria
**BPC:**
- PCD: 1/4 salário mínimo + laudo médico obrigatório
- Idoso: 1/2 salário mínimo + 65+ anos

**Auxílio Maternidade:**
- CLT: Sem carência, pago pela empresa
- Contribuinte Individual: 10 meses carência, pago pelo INSS

### 5. Órgãos e Competências
- **INSS**: Benefícios previdenciários e assistenciais
- **ANAC**: Regulamentação aérea (Resolução 400)
- **PROCON/Consumidor.gov.br**: Reclamações prévias
- **Cadastro Único**: Programas sociais

### 6. Documentação Específica por Tipo
**Geral:**
- Documentos pessoais com foto
- CPF
- Comprovante de residência

**Por benefício:**
- **BPC**: Laudos médicos (PCD), Cadastro Único
- **Auxílio Maternidade**: Certidão nascimento, termo guarda
- **Disputas Aéreas**: Bilhete aéreo, comprovantes gastos

### 7. Qualificação vs Desqualificação
**Critérios comuns de desqualificação:**
- Renda acima do limite
- Documentação insuficiente
- Prazo prescricional ultrapassado
- Processo em andamento sobre mesmo evento
- Acordo final já assinado

### 8. Tasks Obrigatórias Iniciais
**Padrões identificados:**
- Prioridade HIGH para critérios eliminatórios
- Prioridade MEDIUM para verificações complementares
- business_days_from_now: 1-5 dias
- time_zone: "America/Sao_Paulo"

## Boas Práticas dos Exemplos

### 1. Explicações Didáticas
```markdown
**Explicação para o Cliente:**
"Para pessoas com deficiência, o limite é de um quarto do salário mínimo por pessoa da família (R$ 379,50). Se a família gasta muito com tratamentos médicos, isso pode ser considerado no cálculo."
```

### 2. Orientações Técnicas
```markdown
**Orientações para o agente:**
- Para idosos (65+ anos), o limite é de metade do salário mínimo por pessoa (R$ 759,00)
- É importante conseguir extrair um valor numérico da renda
```

### 3. Estrutura de Fluxo Condicional
```markdown
"Se sim: Continuar com o próximo bloco de perguntas"
"Se não: 'Você tem alguma residência fixa aqui no Brasil?'"
```

### 4. Tabelas de Referência
Incluir tabelas quando necessário (ex: tabela de assistência ANAC)

### 5. Categorização Clara
```markdown
### PARTO
- Pergunta específica
- Orientação específica

### ADOÇÃO OU GUARDA JUDICIAL
- Pergunta específica
- Orientação específica
```

## Checklist Final

### Antes de Finalizar o Roteiro:
- [ ] Todos os critérios legais estão cobertos?
- [ ] As perguntas são claras e objetivas?
- [ ] Os valores estão atualizados?
- [ ] As instruções são seguíveis por qualquer agente?
- [ ] Os casos de exceção estão previstos?
- [ ] A linguagem é acessível ao cliente?
- [ ] As orientações técnicas estão corretas?
- [ ] O fluxo é lógico e sequencial?
- [ ] Há explicações didáticas para o cliente?
- [ ] As orientações para agentes são claras?
- [ ] Os cálculos têm exemplos numéricos?
- [ ] As tasks iniciais estão bem definidas?

### Validação Técnica:
- [ ] Revisão por especialista na área
- [ ] Teste com casos reais
- [ ] Verificação de legislação atual
- [ ] Alinhamento com jurisprudência
- [ ] Compatibilidade com sistema

### Validação de Usabilidade:
- [ ] Teste com agentes
- [ ] Feedback de clientes
- [ ] Tempo médio de execução
- [ ] Clareza das instruções
- [ ] Facilidade de navegação

## Template Prático

Para criar um novo roteiro, use este template baseado nos padrões analisados:

```yaml
id: "novo_beneficio_triagem"
benefit_id: "novo_beneficio"
stage: "SCREENING"
next_benefit_stage_id: null
guideline: |
  # ROTEIRO PARA TRIAGEM [NOME DO BENEFÍCIO]

  ## CRITÉRIOS DE ELEGIBILIDADE
  - [Liste todos os requisitos básicos]

  ## PERGUNTAS-CHAVE
  - "[Pergunta sobre critério principal]"
  - "[Pergunta sobre documentação]"
  - "[Pergunta sobre situação atual]"

  ## QUESTÕES COMUNS
  - [Problemas frequentes e orientações]

  ## 1. [PRIMEIRA VERIFICAÇÃO]
  **[Objetivo da verificação]:**
  - "[Pergunta específica]"

  **Orientação:** [Explicação técnica]

  ## N. OUTRAS SEÇÕES...

  ## CONCLUSÃO
  Use as tools corretas para finalizar a triagem.

  ## INFORMAÇÕES IMPORTANTES
  - [Valores, prazos e dados críticos]

  ## INSTRUÇÕES ESPECÍFICAS PARA TRIAGEM DE [BENEFÍCIO]

  **ETAPAS DE TRIAGEM:**
  1. Tipo de demanda: [Nome]
  2. Subcategoria: [Categorias]
  3. Verificação de requisitos mínimos:
     - ✅ [Requisito 1]
     - ✅ [Requisito 2]

  **DIFERENÇAS IMPORTANTES:**
  - [Diferenças vs outros benefícios]

initial_required_tasks:
  - title: "[Tarefa principal]"
    description: "[Descrição detalhada]"
    priority: "HIGH"
    due_date_config:
      business_days_from_now: 1
      time_of_day: [9, 0]
      time_zone: "America/Sao_Paulo"
```
