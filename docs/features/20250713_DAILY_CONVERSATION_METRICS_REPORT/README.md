# Daily Conversation Metrics Report

## Visão Geral

Feature para geração automatizada de relatórios diários de métricas de conversas no sistema LAAS, fornecendo insights sobre atividade, performance e engajamento das conversas.

## Objetivo

Criar um job automatizado que roda diariamente às 9h (horário de Brasília) para analisar todas as conversas que tiveram atividade no dia anterior, gerando um relatório HTML com métricas detalhadas e compartilhando via Slack.

## Estrutura da Documentação

### 📋 [0_REQUISITOS.md](./0_REQUISITOS.md)
Especificações completas do sistema, incluindo:
- Objetivos e contexto do negócio
- Estrutura de dados e APIs
- Requisitos funcionais detalhados
- Casos de uso práticos
- Diretrizes de implementação

### ⚙️ [1_IMPLEMENTACAO.md](./1_IMPLEMENTACAO.md)
Detalhes técnicos de implementação, incluindo:
- Arquitetura do sistema
- Configuração de deploy
- Estrutura de arquivos
- Integração com APIs
- Geração e distribuição do relatório

## Cronograma de Implementação

### 🔧 Etapa 1: Configuração e Deploy
- Configuração do job no sistema
- Deploy via stack de jobs
- Configuração por ambiente

### 📊 Etapa 2: Coleta e Processamento
- Implementação da coleta de dados
- Processamento de métricas
- Análise de conversas

### 📄 Etapa 3: Geração do Relatório
- Criação do template HTML
- Integração com documents pipeline
- Distribuição via Slack

## Arquivos Relacionados

- `lexter_copilot/jobs/daily_conversation_metrics/`
- `cdk/stacks/jobs_stack.py`
- `lexter_copilot/core/config.py`
- `lexter_copilot/config_files/staging.yml`
- `lexter_copilot/config_files/production.yml`

## Contato

Para dúvidas ou sugestões sobre esta feature, entre em contato com a equipe de desenvolvimento.
