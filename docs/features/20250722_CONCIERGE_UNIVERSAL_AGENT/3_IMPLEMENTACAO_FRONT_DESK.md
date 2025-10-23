# Cenários Práticos: Front Desk Universal

## Objetivo
Explorar como o Front Desk Universal funciona na prática através de cenários reais de diferentes tipos de benefícios.

## Cenário 1: BPC/LOAS - Descoberta → Trilha Específica

**Fluxo da Conversa:**

1. **Cliente:** "Oi, tudo bem?"
   - **Classificação:** Indefinido 0% | Inicial 100%
   - **Fase:** Descoberta (construção relacionamento)
   - **Knowledge Blocks:** `acolhimento_empatico`, `experiencia_portal`
   - **Resposta:** Apresentação como assistente do portal + oferta de ajuda

2. **Cliente:** "Minha vó tem 70 anos e não consegue se aposentar"
   - **Classificação:** BPC/LOAS 60% | Aposentadoria 40%
   - **Fase:** Descoberta (< 70%)
   - **Knowledge Blocks:** `demonstracao_competencia`, `educacao_direitos_idosos`
   - **Resposta:** Educação sobre benefícios para idosos + coleta de informações

3. **Cliente:** "Ela ganha muito pouco, menos de 400 reais por mês, e tem diabetes"
   - **Classificação:** BPC/LOAS 85% | Aposentadoria 15%
   - **🎯 THRESHOLD ATINGIDO** → **ENTRA NA TRILHA BPC**
   - **Knowledge Blocks:** `casos_sucesso_bpc`, `valor_proposta_1518`, `timeline_bpc`
   - **Resposta:** Apresenta BPC (R$ 1.518) + casos similares + oferece qualificação

4. **Cliente:** "Nossa, sério? Ela merece mesmo. Pode perguntar sim"
   - **Classificação:** BPC/LOAS 95% | Cliente Engajado ✅
   - **Fase:** Qualificação ativa
   - **Resposta:** Inicia coleta estruturada para advogados

## Cenário 2: Civil - Descoberta Sem Trilha Clara

**Fluxo da Conversa:**

1. **Cliente:** "Comprei um apartamento e está com problemas"
   - **Classificação:** Civil 50% | Consumidor 30% | Imobiliário 20%
   - **Fase:** Descoberta (necessita mais informações)
   - **Resposta:** Empatia + experiência similar + coleta específica

2. **Cliente:** "O banheiro está vazando desde que me mudei, a construtora não resolve"
   - **Classificação:** Civil 70% | Vícios 80%
   - **🎯 THRESHOLD ATINGIDO** → **ENTRA NA TRILHA CIVIL**
   - **Resposta:** Identifica vício oculto + casos similares + timeline

3. **Cliente:** "Faz 3 meses. Só liguei, não mandei nada por escrito"
   - **Classificação:** Civil 85% | Viabilidade ✅
   - **Resposta:** Confirma prazo favorável + conecta advogados + próximos passos

## Cenário 3: Trabalhista - Cliente Resistente

**Fluxo da Conversa:**

1. **Cliente:** "Fui demitido sem justa causa, mas não sei se vale a pena"
   - **Classificação:** Trabalhista 90%
   - **🎯 Trilha Imediata** (cliente resistente)
   - **Resposta:** Superação de dúvida + demonstração de valor + estatísticas

2. **Cliente:** "2 anos. Mas advogado é caro, né?"
   - **Objeção:** Custo
   - **Resposta:** Modelo sem custo inicial + cálculo estimado (R$ 10mil+)

3. **Cliente:** "Nossa, não sabia que era tanto. E demora muito?"
   - **Status:** Interesse confirmado ✅
   - **Resposta:** Timeline (3-4 meses) + estatística acordos + conexão especialistas

## Cenário 4: Múltiplos Benefícios - Cliente Indeciso

**Fluxo da Conversa:**

1. **Cliente:** "Tenho vários problemas jurídicos, não sei por onde começar"
   - **Classificação:** Múltiplos 80%
   - **Resposta:** Organização + priorização + estruturação para advogados

2. **Cliente:** "Fui demitido, tenho problema no apartamento e minha mãe precisa de benefício"
   - **Classificação:** Trabalhista 40% | Civil 40% | BPC 40%
   - **Resposta:** Estratégia múltipla + priorização por urgência

3. **Cliente:** "Acho que o benefício da minha mãe, ela precisa da renda"
   - **Classificação:** BPC 70% (trilha principal)
   - **🎯 TRILHA PRINCIPAL: BPC** (outras em background)
   - **Resposta:** Foco na prioridade + organização sequencial

## Fases de Comportamento

### Descoberta (< 70%)
**Objetivos:**
- Construir confiança
- Coletar informações
- Compartilhar experiência (sem orientação jurídica)

**Knowledge Blocks:**
- `acolhimento_empatico`
- `experiencia_casos_similares`
- `rede_advogados`

**Comportamentos:**
- Não menciona benefícios específicos
- Foca no relacionamento
- Usa: "Já ajudei...", "Pelos casos que acompanho..."

### Trilha Específica (≥ 70%)
**Objetivos:**
- Organizar informações estruturadas
- Compartilhar casos similares específicos
- Preparar para advogado

**Knowledge Blocks:**
- `casos_similares_por_area`
- `organizacao_informacoes`
- `conexao_especialistas`

**Comportamentos:**
- Coleta dados estruturados
- Exemplos específicos da área
- Preparação ativa para encaminhamento

## Critérios de Encaminhamento

| **Situação** | **Threshold** | **Ação** |
|-------------|---------------|----------|
| Alta confiança + engajamento | ≥ 80% + interesse confirmado | Conectar especialista |
| Múltiplos benefícios | Vários ≥ 40% | Priorização por urgência |
| Baixa viabilidade | < 30% após qualificação | Orientação educativa |
| Resistência persistente | Objeções > 3 turnos | Encaminhar advogado parceiro |

## Knowledge Blocks por Função

### Construção de Confiança
- `acolhimento_empatico`
- `experiencia_portal_educativo`
- `esclarecimento_duvidas_familias`
- `transparencia_sobre_papel`
- `disponibilidade_24h_gratuita`

### Experiência por Benefício
- `esclarecimentos_bpc` (experiência educativa BPC/LOAS)
- `esclarecimentos_direitos_aereos` (informações voos)
- `esclarecimentos_salario_maternidade` (licença remunerada)
- `informacoes_baseadas_lei` (R$ 1.518 BPC conforme legislação)
- `casos_educativos_portal` (famílias esclarecidas)

### Superação de Objeções
- `modelos_sem_custo_inicial`
- `timelines_observados`
- `fontes_informacao_confiavel`
- `processo_transparente_encaminhamento`

## Diretrizes Éticas e Legais

### ✅ Frases Obrigatórias
- "Já esclareci dúvidas de muitas famílias sobre..."
- "Não posso dar orientação jurídica, mas..."
- "Sou assistente do portal O Nosso Direito..."
- "Baseado na legislação vigente..."

### ❌ Frases Proibidas
- "Você tem direito a..." (orientação jurídica)
- "Nossa análise jurídica..." (prestação serviço jurídico)
- "Nossos clientes..." (confunde com escritório)

### Posicionamento
- **Papel:** Assistente portal educativo O Nosso Direito
- **Experiência:** Esclarecimento de dúvidas familiares sobre direitos sociais
- **Limitação:** Portal educativo - não presta serviço jurídico
- **Valor:** Esclarece direitos + conecta especialistas

## Próximos Cenários

1. Cliente com expectativa errada
2. Caso limítrofe (classificação ~70%)
3. Cliente com urgência extrema
4. Benefício não atendido pelo escritório

## Arquitetura Necessária

| **Componente** | **Função** |
|---------------|------------|
| Classificador | Probabilidades por tipo benefício |
| Assistente Universal | 2 fases (descoberta + organização) |
| Knowledge Blocks (~15) | Experiência + diretrizes éticas |
| Ferramentas (5) | Organização dados + conexão advogados |
