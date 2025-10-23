# Claim Executions - Controle de Status e Jobs de Limpeza

## Contexto
O sistema de execuções paralelas (Claim Execution Queue) controla múltiplas execuções para um mesmo claim através de status e job periódico de limpeza.

## Status de Execução

Inicialmente planejado com status transitórios (ACCEPTED, PROCESSING), o sistema foi expandido para incluir:

### ACCEPTED
- Status inicial ao enfileirar uma nova execução
- Aguardando processamento

### PROCESSING
- Execução em andamento
- Monitorado para identificar execuções travadas (>12h)

### COMPLETED
- Execução finalizada com sucesso
- Mantido temporariamente para rastreabilidade
- Removido após 24h

### FAILED
- Execução com falha ou travada
- Permite troubleshooting e alertas
- Removido após 7 dias

## Job de Manutenção

### Limpeza e Monitoramento de Execuções
- `cleanup_and_monitor_executions`: Job unificado que:
  - Frequência: A cada 15 minutos
  - Calcula diferença entre timestamp atual e timestamp de criação de cada execução
  - Remove COMPLETED com mais de 24h
  - Remove FAILED com mais de 7 dias
  - Move para FAILED se PROCESSING por mais de 12h
  - Gera alerta no Slack para execuções travadas

## Integração
- Utiliza tabela DynamoDB com GSI para consultas por status
- APIs para gerenciamento de execuções via agentes
- Monitoramento via CloudWatch
