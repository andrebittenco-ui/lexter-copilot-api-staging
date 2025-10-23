# Análise Completa de Decisões INSS

## 📋 Visão Geral

Este projeto realizou uma análise completa de **186 decisões** de tribunais federais sobre benefícios assistenciais (BPC), extraindo informações estruturadas e gerando insights estatísticos e jurídicos.

## 🎯 Objetivos Alcançados

✅ **Análise de 186 decisões** consolidadas  
✅ **Extração automatizada** de informações usando IA  
✅ **Geração de sumários executivos** para cada decisão  
✅ **Análise estatística** completa dos dados  
✅ **Identificação de padrões** e tendências  
✅ **Relatórios estruturados** em múltiplos formatos  

## 📊 Principais Resultados

### Estatísticas Gerais
- **Total de decisões:** 186
- **Taxa de provimento:** 99.5% (185/186)
- **Taxa de concessão:** 96.8% (180/186)
- **Tempo médio:** 651.8 dias (1.8 anos)
- **Distribuição:** TRF-4ª (52.7%) vs TRF-3ª (47.3%)

### Patologias Mais Frequentes
1. **Artrose:** 31 casos
2. **Paralisia:** 26 casos  
3. **Cegueira:** 25 casos
4. **Neoplasia:** 25 casos
5. **Amputação:** 21 casos

## 🛠️ Ferramentas Desenvolvidas

### 1. Analisador de Decisões (`analisador_decisoes_v2.py`)
- **Função:** Extrai informações estruturadas das decisões
- **Recursos:**
  - Identificação de tribunal, recorrente, recorrido
  - Classificação do tipo de benefício (BPC Deficiente/Idoso)
  - Detecção de patologias específicas
  - Cálculo de tempo de processamento
  - Identificação de resultado do recurso e decisão final

### 2. Gerador de Estatísticas (`gerador_estatisticas.py`)
- **Função:** Gera relatórios estatísticos e análises
- **Recursos:**
  - Estatísticas gerais e distribuições
  - Análise por tribunal
  - Análise detalhada de patologias
  - Tabelas comparativas

## 📁 Arquivos Gerados

### Relatórios Principais
- `resumo_executivo_final.md` - Resumo executivo com principais insights
- `relatorio_completo_v2.md` - Sumários executivos de todas as 186 decisões
- `estatisticas_gerais.md` - Análise estatística detalhada
- `analise_patologias.md` - Análise específica de patologias
- `analise_tribunais.md` - Comparação entre tribunais

### Dados Estruturados
- `resultados_analise_v2.json` - Dados completos em formato JSON

## 🔍 Estrutura dos Sumários Executivos

Cada decisão foi analisada e gerou um sumário com:

```markdown
## Sumário Executivo - [arquivo]

- **Tribunal:** Tribunal de julgamento
- **Recorrente:** Quem é o recorrente
- **Recorrido(a):** Quem é o recorrido
- **Tipo de Benefício:** BPC Deficiente ou BPC Idoso
- **Patologias Identificadas:** Lista de patologias do requerente
- **Data do Pedido:** Data da distribuição/ano do processo
- **Resultado do Recurso:** Provido ou Improvido
- **Decisão Final:** Se o benefício foi concedido ou negado
- **Tempo de duração:** Tempo entre distribuição e publicação
```

## 📈 Insights Jurídicos Identificados

### ✅ Tendências Favoráveis
- **Alta taxa de provimento** (99.5%) indica tendência favorável aos requerentes
- **Maioria dos benefícios concedidos** (96.8%) sugere critérios bem atendidos
- **Foco em deficiências físicas** com maior taxa de aprovação

### ⚠️ Pontos de Atenção
- **Tempo médio elevado** (1.8 anos) indica morosidade processual
- **Casos extremos** com duração de até 25 anos
- **70 casos** sem patologia específica identificada

## 🚀 Como Usar

### 1. Executar Análise Completa
```bash
python3 analisador_decisoes_v2.py
```

### 2. Gerar Estatísticas
```bash
python3 gerador_estatisticas.py
```

### 3. Verificar Resultados
- `resumo_executivo_final.md` - Para visão geral
- `relatorio_completo_v2.md` - Para detalhes de cada decisão
- `estatisticas_gerais.md` - Para análises estatísticas

## 📋 Metodologia

### Processo de Análise
1. **Leitura automatizada** dos arquivos de decisões
2. **Extração de informações** usando expressões regulares
3. **Classificação automática** de tipos e resultados
4. **Cálculo de estatísticas** e métricas
5. **Geração de relatórios** estruturados

### Padrões Identificados
- **Tribunais:** TRF-3ª e TRF-4ª
- **Tipos de benefício:** BPC Deficiente (98.9%)
- **Patologias:** 20+ tipos identificados
- **Tempos:** De 0 a 9.264 dias

## 🎯 Aplicações Práticas

### Para Advogados
- **Precedentes** para casos similares
- **Tempo médio** de processamento
- **Taxa de sucesso** por tipo de deficiência

### Para Pesquisadores
- **Dados estruturados** para análise estatística
- **Padrões jurisprudenciais** identificados
- **Tendências temporais** e geográficas

### Para Gestores
- **Métricas de eficiência** processual
- **Identificação de gargalos** no sistema
- **Otimização de recursos** judiciários

## 📊 Dados Disponíveis

### Formato JSON
Todos os dados estão disponíveis em `resultados_analise_v2.json` com estrutura:

```json
{
  "arquivo": "decisao_001.md",
  "tribunal": "TRF-3ª",
  "recorrente": "Nome do recorrente",
  "recorrido": "INSS",
  "tipo_beneficio": "BPC Deficiente",
  "patologias_identificadas": ["Artrose", "Hipertensão"],
  "data_pedido": "2023-01-15",
  "resultado_recurso": "Provido",
  "decisao_final": "Benefício Concedido",
  "data_publicacao": "2024-06-25",
  "tempo_duracao": "526 dias"
}
```

## 🔄 Próximos Passos

1. **Análise temporal** das tendências ao longo do tempo
2. **Comparação inter-regional** mais detalhada
3. **Análise de casos negados** para identificar padrões
4. **Integração com dados** do INSS para validação
5. **Dashboard interativo** para visualização dos dados

---

**Análise realizada em:** 2025-02-25  
**Total de decisões processadas:** 186  
**Arquivos gerados:** 7 relatórios + dados JSON 