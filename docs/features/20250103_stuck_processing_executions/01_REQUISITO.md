# Requisito: Detecção e Alerta para Execuções de Claims "Presas" em PROCESSING

## Problema Identificado

### Situação Atual
Atualmente, o job de execução de claims (`lexter_copilot/jobs/claim_execution/lambda_handler.py`) processa apenas execuções com status `ACCEPTED`. Quando uma claim já possui uma execução em status `PROCESSING`, o job pula esta claim (retorna `SKIPPED`).

### Problema
Algumas execuções ficam "presas" no status `PROCESSING`, ou seja:
- Nunca completam (status `COMPLETED`)
- Nunca falham (status `FAILED`)
- Permanecem indefinidamente em `PROCESSING`

**Consequência**: Claims com execuções presas nunca mais serão processadas, pois o job sempre as pula.

## Fluxo Atual dos Status

```
ACCEPTED → PROCESSING → COMPLETED/FAILED
```

### Estados Problemáticos
- `PROCESSING` há mais de X tempo (ex: 30 minutos, 1 hora, 2 horas)
- Execuções órfãs que perderam conexão com o Step Function

## Plano de Melhoria

### 1. Detecção de Execuções Presas
Adicionar nova funcionalidade no job para:
- Buscar execuções com status `PROCESSING`
- Verificar há quanto tempo estão nesse status
- Identificar quais estão há mais tempo que o limite aceitável

### 2. Sistema de Alertas
Implementar alertas no Slack quando detectar execuções presas:
- Usar o sistema existente (`external_services/slack/send_message.py`)
- Enviar alerta com informações da claim afetada
- Incluir timestamp de quando ficou em `PROCESSING`
- Sugerir ações para o time

### 3. Ações Automáticas (Opcional)
Considerar implementar ações automáticas:
- Marcar execuções muito antigas como `FAILED`
- Criar nova execução `ACCEPTED` para reprocessar
- Logs detalhados para análise posterior

## Implementação Proposta

### 1. Nova Função no Job
```python
def check_stuck_processing_executions(max_processing_time_hours: int = 2):
    """
    Verifica execuções presas em PROCESSING há mais tempo que o limite.
    Envia alerta no Slack se encontrar execuções presas.
    """
```

### 2. Integração com Job Existente
- Adicionar verificação no início do job atual
- Executar em paralelo com o processamento de `ACCEPTED`
- Não interferir no fluxo normal

### 3. Configuração
- Tempo limite configurável (ex: 2 horas)
- Canal do Slack configurável
- Frequência de verificação

## Métricas e Monitoramento

### Alertas no Slack
- **Cor**: Amarelo (warning)
- **Informações**: claim_id, tempo em PROCESSING, execution_id
- **Ação sugerida**: Verificar logs do Step Function

### Logs
- Quantas execuções presas foram encontradas
- Detalhes de cada execução presa
- Ações tomadas (se houver)

## Benefícios

1. **Detecção Proativa**: Identificar problemas antes que afetem outros processos
2. **Visibilidade**: Time ciente de execuções problemáticas
3. **Recuperação**: Possibilidade de ação manual ou automática
4. **Análise**: Dados para identificar causas raiz

## Próximos Passos

1. Implementar função de detecção
2. Configurar alertas no Slack
3. Testar com dados reais
4. Definir processo de recuperação manual
5. Considerar implementar recuperação automática
