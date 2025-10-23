# Scripts para Ajuste do Campo previous_lead_stage

Este conjunto de scripts foi criado para padronizar os valores do campo `previous_lead_stage` nas classificações de abandono, mapeando valores "sujos" (em português ou variações) para os valores padronizados da enum `ClaimStage`.

## Arquivos

### 1. `analisar_previous_stage.py`
Script para análise dos valores atuais no banco de dados.
- Lista todos os valores únicos encontrados
- Mostra a contagem de ocorrências de cada valor
- Útil para entender os dados antes do ajuste

### 2. `ajuste_previous_stage.py`
Script principal que executa o mapeamento DE PARA.
- Contém o dicionário `MAPEAMENTO_PREVIOUS_STAGE` com todos os mapeamentos
- Atualiza apenas registros que realmente precisam de mudança
- Gera relatório detalhado das operações realizadas

### 3. `runner.py`
Script orchestrador que permite executar análise e ajuste de forma organizada.

## Mapeamento DE PARA

O script mapeia os seguintes valores:

| Valor Original | Valor Padronizado |
|---|---|
| "Triagem" | "SCREENING" |
| "1 Triagem" | "SCREENING" |
| "Em fechamento comercial" | "COMMERCIAL_CLOSURE" |
| "2 Em fechamento comercial" | "COMMERCIAL_CLOSURE" |
| "Em instrução do caso administrativo" | "ADMINISTRATIVE_CASE_INSTRUCTION" |
| "3 Em instrução do caso administrativo" | "ADMINISTRATIVE_CASE_INSTRUCTION" |
| "Abandonado" | "ABANDONED" |
| "ADMINISTRATIVE CASE INSTRUCTION" | "ADMINISTRATIVE_CASE_INSTRUCTION" |
| "IN COLLECTION" | "IN_COLLECTION" |

## Como Usar

### Opção 1: Usando o runner (Recomendado)

```bash
# Apenas análise
python runner.py analisar

# Apenas ajuste (com confirmação)
python runner.py ajustar

# Análise + ajuste
python runner.py ambos

# Ajuste sem confirmação
python runner.py ajustar --confirmar
```

### Opção 2: Executando scripts individualmente

```bash
# Análise dos dados
python analisar_previous_stage.py

# Ajuste dos dados
python ajuste_previous_stage.py
```

## Segurança

- O script só atualiza valores que realmente precisam ser alterados
- Gera logs detalhados de todas as operações
- Mostra relatório final com contadores de:
  - Registros atualizados
  - Registros já corretos
  - Registros não mapeados
- Lista valores não mapeados para revisão

## Extensão

Para adicionar novos mapeamentos, edite o dicionário `MAPEAMENTO_PREVIOUS_STAGE` no arquivo `ajuste_previous_stage.py`.

## Logs

O script utiliza o logger padrão do sistema, então todos os logs ficarão disponíveis nos logs da aplicação.
