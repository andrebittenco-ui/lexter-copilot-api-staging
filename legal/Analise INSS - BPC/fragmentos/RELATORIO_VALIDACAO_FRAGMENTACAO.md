# RELATÓRIO DE VALIDAÇÃO DE FRAGMENTAÇÃO

## Resumo Executivo

**Data da Validação**: 07/08/2025 17:49:03

### 📊 Resultados da Validação

- **Total de Decisões nos Arquivos Originais**: 243
- **Total de Decisões Fragmentadas Válidas**: 18
- **Decisões Inválidas**: 197

### 🎯 Precisão da Fragmentação

- **Taxa de Precisão**: 7.4%
- **Status**: ❌ POSSÍVEL SUBFRAGMENTAÇÃO (225 decisões faltando)

### 📋 Detalhamento por Arquivo Original

- **acordaos parte 1.md**: 96 decisões
- **acordaos formatados parte 2.md**: 105 decisões
- **acordaos formatados parte 3.md**: 42 decisões

### ❌ Decisões Inválidas Detectadas

- **decisao_002_5012420_10_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1240
- **decisao_003_5021021_95_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1255
- **decisao_004_5006780_92_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1255
- **decisao_005_5006780_92_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1255
- **decisao_006_5066472_89_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1062
- **decisao_007_5002533_35_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1287
- **decisao_009_5003383_46_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1259
- **decisao_010_5000433_47_2024_4_04.md**
  - Início: True, Fim: False, Conteúdo: True, Tamanho: 10676
- **decisao_011_5000433_47_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1255
- **decisao_012_5000756_58_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1240
- **decisao_013_5000402_39_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1263
- **decisao_014_5001820_91_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1240
- **decisao_015_5024516_72_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1240
- **decisao_016_5007416_10_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1292
- **decisao_018_5021493_09_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1240
- **decisao_019_5004198_16_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1285
- **decisao_020_5001751_47_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1223
- **decisao_021_5010386_65_2023_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1198
- **decisao_022_5003652_58_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1198
- **decisao_023_5002532_95_2024_4_04.md**
  - Início: False, Fim: False, Conteúdo: True, Tamanho: 1183

### 🔍 Padrões Utilizados na Validação

- **Padrão de Início**: `Poder Judiciário.*?RECURSO CÍVEL.*?RELATOR.*?VOTO`
- **Padrão de Fim**: `Identificações de pessoas físicas foram ocultadas`

### 📝 Observações

1. **Fragmentação Baseada em Padrões**: A validação utiliza os padrões identificados pelo usuário para verificar a precisão da fragmentação
2. **Verificação de Completude**: Cada arquivo fragmentado é verificado quanto à presença dos padrões de início e fim
3. **Filtro de Conteúdo**: Apenas arquivos com mais de 1000 caracteres são considerados válidos
4. **Compatibilidade**: Suporte a diferentes codificações (UTF-8 e Latin-1)

---
**Status Final**: ⚠️ NECESSITA REVISÃO
