# Scripts de Extração de Dados de Claims

Este diretório contém scripts para automatizar a extração de dados de claims usando as classes de memory do sistema.

## 📁 Arquivos Criados

### 🔧 Módulos Utilitários

- **`claim_data_utils.py`** - Módulo com classes e funções utilitárias para extração de dados
  - Classe `ClaimDataExtractor` para extração estruturada
  - Funções utilitárias para resumos rápidos e análise de comportamento
  - Processamento em lote de múltiplas claims

### 🚀 Scripts Executáveis

- **`extract_claim_data.py`** - Script principal completo para extração de dados
  - Extrai todos os dados de uma claim e salva em arquivo TXT formatado
  - Interface de linha de comando com argumentos
  - Análise detalhada de comportamento e insights

- **`simple_extract_example.py`** - Exemplo simplificado de uso dos utilitários
  - Demonstra como usar o módulo `claim_data_utils`
  - Exemplos de extração programática
  - Exportação em formato JSON

## 🚀 Uso Rápido

### Extração Completa (TXT)

```bash
# Extração básica
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039"

# Com diretório customizado
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" --output-dir ./legal/casos/

# Com logs detalhados
python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" --verbose
```

### Exemplo Programático (JSON)

```bash
# Executar exemplo com uma claim específica
python scripts/simple_extract_example.py "683702297ba30efd6c450039"

# Ver exemplos disponíveis
python scripts/simple_extract_example.py
```

### Uso Programático

```python
from scripts.claim_data_utils import ClaimDataExtractor, quick_extract_claim_summary

# Extração rápida
summary = quick_extract_claim_summary("claim_id")
print(summary)

# Extração detalhada
extractor = ClaimDataExtractor("claim_id")
data = extractor.get_complete_extraction()
```

## 📊 Tipos de Dados Extraídos

- **Informações da Claim**: tipo, benefício, estágio, status, requerente
- **Configurações**: preferências de áudio, status dinâmico
- **Histórico de Mensagens**: conversa completa formatada
- **Análise de Comportamento**: padrões problemáticos, scores de severidade
- **Insights da Conversa**: estatísticas e recomendações
- **Dados Técnicos**: metadados e informações de sistema

## 📋 Estrutura dos Outputs

### Arquivo TXT (extract_claim_data.py)
```
EXTRAÇÃO DE DADOS DA CLAIM
=====================================
INFORMAÇÕES GERAIS: [metadados]
DADOS DO CASO: [info da claim]
ANÁLISE DA CONVERSA: [insights]
HISTÓRICO DA CONVERSA: [mensagens]
```

### JSON (simple_extract_example.py)
```json
{
  "basic_info": {...},
  "conversation_stats": {...},
  "message_analysis": {...},
  "formatted_content": {...}
}
```

## 🔗 Documentação Completa

Para documentação detalhada, consulte:
- `legal/docs/scripts_automacao.md` - Documentação completa dos scripts
- Docstrings nos próprios arquivos Python

## ⚙️ Pré-requisitos

- Python 3.8+
- Dependências do projeto instaladas
- Acesso configurado às APIs (LAAS Core, etc.)
- Variáveis de ambiente configuradas

## 🛠️ Desenvolvimento

Para criar novos scripts baseados nos utilitários:

1. Importe o módulo: `from scripts.claim_data_utils import ClaimDataExtractor`
2. Use a classe ou funções utilitárias
3. Implemente sua lógica específica
4. Documente o novo script neste README

---

**Nota**: Estes scripts foram criados para automatizar o processo de extração de dados legais e podem ser estendidos conforme necessário.
