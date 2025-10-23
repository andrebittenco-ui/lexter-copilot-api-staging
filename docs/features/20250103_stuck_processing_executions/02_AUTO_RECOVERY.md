# Funcionalidade: Recuperação Automática de Execuções Presas

## 🔄 Recuperação Automática

A partir da implementação inicial, adicionei a funcionalidade de **recuperação automática** das execuções presas, que permite marcar automaticamente execuções como `FAILED` quando detectadas como presas.

## 🎯 Benefícios

### ✅ Vantagens
- **Recuperação Automática**: Claims presas voltam a ser elegíveis para processamento
- **Reduz Intervenção Manual**: Time não precisa agir manualmente em cada caso
- **Evita Acúmulo**: Previne acúmulo indefinido de execuções presas
- **Melhora Throughput**: Claims não ficam bloqueadas indefinidamente

### ⚠️ Cuidados
- **Falsos Positivos**: Execução pode ainda estar rodando legitimamente
- **Análise Posterior**: Logs detalhados são essenciais para investigação
- **Configuração**: Deve ser habilitada conscientemente

## 🛠️ Implementação

### Parâmetro Configurável
```python
def _check_stuck_processing_executions(
    max_processing_time_hours: int = 2,
    auto_fail_stuck: bool = False
) -> None:
```

### Uso Básico
```python
# Apenas alerta (comportamento padrão)
_check_stuck_processing_executions()

# Com recuperação automática
_check_stuck_processing_executions(auto_fail_stuck=True)

# Com tempo customizado + recuperação automática
_check_stuck_processing_executions(max_processing_time_hours=4, auto_fail_stuck=True)
```

## 📋 Fluxo de Execução

1. **Detecção**: Identifica execuções presas
2. **Alerta**: Envia notificação no Slack
3. **Recuperação** (se habilitada): Marca execuções como `FAILED`
4. **Logging**: Registra todas as ações realizadas

## 🔧 Função de Recuperação

```python
def _mark_stuck_executions_as_failed(stuck_executions: List[ClaimExecutionOut]) -> None:
    """Mark stuck executions as FAILED to allow reprocessing."""
```

### Ações Realizadas
- Atualiza status para `FAILED`
- Adiciona mensagem de erro explicativa
- Registra logs detalhados
- Informa sucesso/falha de cada operação

## 📱 Alertas no Slack

### Mensagem Padrão
```
⚠️ {N} execuções presas em PROCESSING

Claim: {claim_id}
Execution ID: {execution_id}
Stuck for: {hours}h
```

### Com Recuperação Automática
```
⚠️ {N} execuções presas em PROCESSING

Claim: {claim_id}
Execution ID: {execution_id}
Stuck for: {hours}h

🔄 Ação Automática
Execuções serão marcadas como FAILED automaticamente

Footer: Verificar logs do Step Function • Recuperação automática ativada
```

## 📊 Logs Gerados

### Detecção
```
INFO: Found {N} stuck executions
```

### Recuperação
```
INFO: Marking stuck execution as FAILED: claim_id={claim_id}, execution_id={execution_id}
INFO: Successfully marked execution as FAILED: {execution_id}
INFO: Finished marking {N} stuck executions as FAILED
```

### Erros
```
ERROR: Failed to mark execution as FAILED: {execution_id}
ERROR: Error marking stuck executions as FAILED: {error}
```

## ⚙️ Configurações Recomendadas

### Ambiente de Desenvolvimento
```python
# Apenas alertas para observar padrões
_check_stuck_processing_executions(max_processing_time_hours=1, auto_fail_stuck=False)
```

### Ambiente de Produção
```python
# Recuperação automática após análise
_check_stuck_processing_executions(max_processing_time_hours=2, auto_fail_stuck=True)
```

## 🚀 Implementação Gradual

### Fase 1: Observação
- Implementar apenas com `auto_fail_stuck=False`
- Monitorar padrões de execuções presas
- Ajustar `max_processing_time_hours` conforme necessário

### Fase 2: Recuperação Automática
- Habilitar `auto_fail_stuck=True` após análise
- Monitorar impacto na recuperação de claims
- Ajustar configurações conforme necessário

### Fase 3: Otimização
- Implementar diferentes timeouts por tipo de claim
- Adicionar métricas de recuperação
- Otimizar alertas baseado em feedback

## 🔍 Monitoramento

### Métricas Importantes
- Taxa de falsos positivos
- Tempo médio de recuperação
- Número de execuções recuperadas automaticamente
- Impacto no throughput de claims

### Alertas de Acompanhamento
- Volume alto de execuções presas
- Falhas na recuperação automática
- Padrões temporais de problemas

## 📈 Resultados Esperados

- **Redução**: Execuções presas indefinidamente
- **Melhoria**: Throughput de processamento de claims
- **Redução**: Intervenção manual necessária
- **Aumento**: Visibilidade de problemas sistêmicos
