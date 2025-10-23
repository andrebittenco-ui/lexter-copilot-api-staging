# ESTRUTURA DETALHADA - PASTA LEGAL

## 📁 ESTRUTURA COMPLETA DOS DIRETÓRIOS

```
legal/
├── README.md                           # Documentação principal dos scripts
├── RESUMO_ESTRUTURADO.md              # Resumo geral da pasta (este arquivo)
├── ESTRUTURA_DETALHADA.md             # Estrutura detalhada (este arquivo)
├── boas_praticas/
│   └── peticao_inicial/
│       ├── 01_DOS_FATOS_boas_praticas.md
│       ├── 02_DO_DIREITO_boas_praticas.md
│       └── 03_DOS_PEDIDOS_boas_praticas.md
├── clientes/
│   └── wilder/
│       ├── 01_ENDERECAMENTO.html
│       ├── 01_dump.txt
│       ├── 02_DOS_FATOS.html
│       ├── 02_timeline_caso.md
│       ├── 03_DO_DIREITO.html
│       ├── 04_DOS_PEDIDOS.html
│       ├── EMAIL_PONTOS_ATENCAO_PROTOCOLO.md
│       ├── PETICAO_INICIAL_COMPLETA.html
│       ├── README_PETICAO_WILDER.md
│       └── RESUMO_FATOS_COM_QUOTES.md
├── docs/
│   └── scripts_automacao.md
├── helper/
│   └── pastas.txt
├── prompts/
│   ├── INSTURCOES_TIMELINE_CASO_BPC.md
│   └── PROMPT_PETICAO_INICIAL_BPC_LOAS.md
└── scripts/
    ├── claim_data_utils.py
    ├── extract_claim_data.py
    └── simple_extract_example.py
```

## 🔍 ANÁLISE DETALHADA POR SEÇÃO

### 1. **boas_praticas/peticao_inicial/**
**Propósito**: Padronização e qualidade na redação jurídica

#### Arquivos:
- **`01_DOS_FATOS_boas_praticas.md`** (6.7KB, 159 linhas)
  - Guia para redação da seção "Dos Fatos"
  - Estrutura recomendada
  - Exemplos práticos
  - Pontos de atenção

- **`02_DO_DIREITO_boas_praticas.md`** (9.4KB, 228 linhas)
  - Fundamentação jurídica
  - Citação de leis e jurisprudência
  - Estrutura argumentativa
  - Boas práticas de argumentação

- **`03_DOS_PEDIDOS_boas_praticas.md`** (9.5KB, 259 linhas)
  - Formatação de pedidos
  - Tipos de pedidos
  - Estrutura recomendada
  - Exemplos práticos

### 2. **clientes/wilder/**
**Propósito**: Caso prático completo para referência

#### Arquivos:
- **`PETICAO_INICIAL_COMPLETA.html`** (23KB, 201 linhas)
  - Petição completa formatada em HTML
  - Estrutura completa de uma petição real

- **`01_ENDERECAMENTO.html`** (1KB, 8 linhas)
  - Seção de endereçamento da petição

- **`02_DOS_FATOS.html`** (6.3KB, 44 linhas)
  - Seção "Dos Fatos" formatada

- **`03_DO_DIREITO.html`** (10KB, 89 linhas)
  - Seção "Do Direito" com fundamentação

- **`04_DOS_PEDIDOS.html`** (5.2KB, 42 linhas)
  - Seção "Dos Pedidos" formatada

- **`02_timeline_caso.md`** (8.6KB, 126 linhas)
  - Cronologia dos fatos do caso
  - Eventos importantes documentados

- **`RESUMO_FATOS_COM_QUOTES.md`** (4.8KB, 125 linhas)
  - Resumo dos fatos com citações
  - Análise estruturada

- **`EMAIL_PONTOS_ATENCAO_PROTOCOLO.md`** (4.9KB, 158 linhas)
  - Pontos de atenção para protocolo
  - Checklist de verificação

- **`README_PETICAO_WILDER.md`** (5.4KB, 142 linhas)
  - Documentação específica do caso Wilder
  - Contexto e instruções

- **`01_dump.txt`** (254KB, 272 linhas)
  - Dump completo de dados do caso
  - Informações brutas para análise

### 3. **docs/**
**Propósito**: Documentação técnica

#### Arquivos:
- **`scripts_automacao.md`** (6.6KB, 245 linhas)
  - Documentação completa dos scripts
  - Guias de uso
  - Exemplos práticos
  - Configuração de ambiente

### 4. **helper/**
**Propósito**: Arquivos auxiliares e referências

#### Arquivos:
- **`pastas.txt`** (993B, 29 linhas)
  - Mapeamento da estrutura de pastas
  - Referência para geração de petições
  - Localização dos arquivos de configuração

### 5. **prompts/**
**Propósito**: Instruções e prompts para IA

#### Arquivos:
- **`INSTURCOES_TIMELINE_CASO_BPC.md`** (9.1KB, 237 linhas)
  - Instruções para criação de timeline
  - Específico para casos BPC
  - Estrutura recomendada

- **`PROMPT_PETICAO_INICIAL_BPC_LOAS.md`** (11KB, 223 linhas)
  - Prompt para geração de petições
  - Específico para BPC/LOAS
  - Instruções detalhadas

### 6. **scripts/**
**Propósito**: Automação e extração de dados

#### Arquivos:
- **`claim_data_utils.py`** (11KB, 350 linhas)
  - Módulo utilitário principal
  - Classe `ClaimDataExtractor`
  - Funções de processamento
  - Utilitários para análise

- **`extract_claim_data.py`** (6.8KB, 205 linhas)
  - Script principal de extração
  - Interface de linha de comando
  - Geração de relatórios TXT
  - Análise completa de claims

- **`simple_extract_example.py`** (6.0KB, 173 linhas)
  - Exemplo simplificado
  - Demonstração de uso
  - Exportação em JSON
  - Casos de uso básicos

## 📊 ESTATÍSTICAS DOS ARQUIVOS

### Por Tamanho:
- **Maior arquivo**: `01_dump.txt` (254KB) - Dados brutos do caso Wilder
- **Arquivos médios**: Scripts Python (6-11KB cada)
- **Arquivos pequenos**: Documentação e prompts (1-10KB cada)

### Por Tipo:
- **Markdown**: 8 arquivos (documentação e guias)
- **HTML**: 5 arquivos (petições formatadas)
- **Python**: 3 arquivos (scripts de automação)
- **TXT**: 2 arquivos (dados e referências)

### Por Funcionalidade:
- **Documentação**: 10 arquivos
- **Scripts**: 3 arquivos
- **Templates**: 5 arquivos
- **Dados**: 2 arquivos

## 🔗 RELACIONAMENTOS ENTRE ARQUIVOS

### Fluxo de Geração de Petições:
1. `prompts/` → Instruções para IA
2. `boas_praticas/` → Padrões de qualidade
3. `clientes/wilder/` → Exemplo prático
4. `scripts/` → Automação de extração

### Fluxo de Análise de Claims:
1. `scripts/extract_claim_data.py` → Extração principal
2. `scripts/claim_data_utils.py` → Utilitários
3. `docs/scripts_automacao.md` → Documentação
4. `clientes/wilder/01_dump.txt` → Exemplo de dados

### Fluxo de Documentação:
1. `README.md` → Visão geral
2. `docs/` → Documentação técnica
3. `helper/` → Referências
4. `clientes/wilder/README_PETICAO_WILDER.md` → Caso específico 