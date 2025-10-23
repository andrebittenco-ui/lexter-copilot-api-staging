# Scripts de Automação para Dados Legais

Esta documentação descreve os scripts disponíveis para automatizar a extração e processamento de dados de claims do sistema Lexter.

## 📋 Scripts Disponíveis

### 1. extract_claim_data.py

Script para extrair todos os dados de uma claim usando as classes de memory do sistema.

#### Uso

```bash
# Executar o script
python scripts/extract_claim_data.py --claim-id <claim_id> [opções]

# Exemplo básico
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039"

# Exemplo com diretório customizado
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" --output-dir ./exports/casos

# Exemplo com logs verbosos
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" --verbose
```

#### Parâmetros

- `--claim-id` (obrigatório): ID da claim para extrair dados
- `--output-dir` (opcional): Diretório onde salvar o arquivo (padrão: `./exports`)
- `--verbose` (opcional): Ativar logs detalhados

#### O que é extraído

O script extrai e organiza os seguintes dados:

1. **Informações da Claim**
   - Tipo de caso
   - Benefício
   - Estágio atual
   - Status
   - Nome do requerente
   - Responsáveis (assignees)
   - Status dos documentos assináveis

2. **Configurações da Claim**
   - Status dinâmico por estágio
   - Preferências de áudio
   - Mensagens alternativas do WhatsApp

3. **Análise da Conversa**
   - Estatísticas gerais (total de mensagens, por tipo de usuário)
   - Última mensagem e tempo decorrido
   - Nível de inconveniência baseado no tempo
   - Análise de comportamento (mensagens consecutivas)

4. **Histórico Completo de Mensagens**
   - Todas as mensagens da conversa formatadas
   - Conteúdo de documentos enviados
   - Transcrições de áudios
   - Divisores temporais entre mensagens

5. **Análise de Grupos de Mensagens**
   - Detecção de rajadas de mensagens
   - Score de severidade para comportamentos problemáticos
   - Densidade de mensagens (msgs/minuto)
   - Análise temporal dos grupos

#### Estrutura do Arquivo de Saída

O arquivo gerado tem o formato: `claim_data_{claim_id}_{timestamp}.txt`

Exemplo de estrutura:
```
EXTRAÇÃO DE DADOS DA CLAIM
=====================================

INFORMAÇÕES GERAIS:
- Claim ID: 683702297ba30efd6c450039
- Partner ID: xyz123
- Data/Hora da Extração: 2024-01-15 10:30:00

=====================================
DADOS DO CASO:
- Tipo de caso: Aposentadoria
- Benefício: BPC
- Estágio: Análise de Documentos
- Status: Em Andamento
[...]

=====================================
HISTÓRICO DA CONVERSA:
[mensagens formatadas...]

=====================================
ANÁLISE DE GRUPOS DE MENSAGENS CONSECUTIVAS:
[análise detalhada...]
```

## 🔧 Configuração do Ambiente

### Pré-requisitos

1. **Python 3.8+** instalado
2. **Dependências do projeto** instaladas
3. **Acesso às APIs** configurado (LAAS Core, etc.)
4. **Variáveis de ambiente** configuradas

### Instalação

1. Clone o repositório e instale as dependências:
```bash
cd lexter-copilot-api
pip install -r requirements.txt
```

2. Configure as variáveis de ambiente necessárias:
```bash
export LAAS_CORE_API_URL="..."
export LAAS_CORE_API_SECRET_KEY="..."
# ... outras variáveis necessárias
```

3. Teste o script:
```bash
python scripts/extract_claim_data.py --claim-id "example_id" --verbose
```

## 📁 Organização dos Arquivos

### Estrutura de Diretórios Recomendada

```
legal/
├── docs/
│   ├── scripts_automacao.md          # Este arquivo
│   └── criar_timeline_caso.md         # Outros documentos
├── clientes/
│   ├── cliente_01/
│   │   ├── casos/
│   │   │   ├── caso_001_data.txt     # Dados extraídos
│   │   │   └── caso_002_data.txt
│   │   └── README.md
│   └── cliente_02/
└── exports/
    ├── 20240115/                      # Por data
    │   ├── claim_data_123_20240115_103000.txt
    │   └── claim_data_456_20240115_103100.txt
    └── bulk_export_20240115.txt       # Exportações em lote
```

## 🚀 Casos de Uso

### 1. Análise Individual de Caso

Para analisar um caso específico:

```bash
# Extrair dados de uma claim específica
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" \
    --output-dir ./legal/clientes/cliente_01/casos/
```

### 2. Exportação para Análise Legal

Para casos que precisam de análise detalhada:

```bash
# Extrair com logs verbosos para debugging
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" \
    --output-dir ./legal/exports/casos_complexos/ \
    --verbose
```

### 3. Organização por Cliente

```bash
# Criar estrutura organizada por cliente
mkdir -p legal/clientes/cliente_xyz/casos/
python scripts/extract_claim_data.py --claim-id "claim123" \
    --output-dir ./legal/clientes/cliente_xyz/casos/
```

## 📊 Interpretação dos Dados

### Score de Severidade

O script calcula um score de severidade (0-100) para comportamentos problemáticos:

- **0-5**: Comportamento normal
- **5-15**: Severidade baixa - monitorar
- **15-30**: Severidade moderada - atenção recomendada
- **30+**: Severidade alta - possível comportamento problemático

### Análise de Mensagens Consecutivas

- **Grupos temporais**: Mensagens agrupadas por proximidade temporal
- **Densidade**: Mensagens por minuto (>1 = alta frequência)
- **Lado**: "user" (cliente) vs "office" (escritório)

## 🛠️ Troubleshooting

### Problemas Comuns

1. **Erro de autenticação**:
   - Verifique se as variáveis de ambiente estão configuradas
   - Confirme se as chaves de API são válidas

2. **Claim não encontrada**:
   - Verifique se o ID está correto
   - Confirme se você tem acesso à claim

3. **Erro de permissão no diretório**:
   - Verifique se o diretório de saída existe e tem permissões de escrita
   - Crie o diretório manualmente se necessário

### Debug

Use a flag `--verbose` para obter logs detalhados:

```bash
python scripts/extract_claim_data.py --claim-id "123" --verbose
```

## 🔮 Próximos Scripts Planejados

1. **batch_extract_claims.py**: Extração em lote de múltiplas claims
2. **analyze_timeline.py**: Criação de timeline de eventos de um caso
3. **generate_report.py**: Geração de relatórios formatados
4. **compare_claims.py**: Comparação entre diferentes claims

## 📞 Suporte

Para dúvidas ou problemas:

1. Verifique a documentação acima
2. Execute com `--verbose` para logs detalhados
3. Consulte os logs do sistema
4. Entre em contato com a equipe de desenvolvimento

---

**Última atualização**: 2024-01-15
**Versão**: 1.0.0
