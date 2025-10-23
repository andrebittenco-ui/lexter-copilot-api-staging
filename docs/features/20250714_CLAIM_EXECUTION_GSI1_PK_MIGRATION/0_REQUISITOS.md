# Migração GSI1_PK para Claim Executions

## Objetivo
Corrigir inconsistências no GSI1_PK das claim executions onde o valor não reflete o status atual do registro, garantindo que consultas por status funcionem corretamente.

## Contexto
Durante a evolução do sistema, identificamos que a função `update_claim_execution_status` estava atualizando apenas o campo `status` sem atualizar o correspondente `GSI1_PK`. Isso causava inconsistência nos dados, pois o GSI1_PK deve sempre refletir o status atual no formato `STATUS#{status.value}`.

### Problema Identificado
- Registros com status alterado mantinham o GSI1_PK antigo
- Consultas por status via GSI1 retornavam resultados incorretos
- Possível perda de dados em filtros por status

## Esquema/Estrutura

### DynamoDB - Tabela Assistant
```
PK: CLAIM#{claim_id}
SK: EXECUTION#{execution_id}
GSI1_PK: STATUS#{status.value}  # ← Este campo precisa ser corrigido
GSI1_SK: {timestamp}
status: {ClaimExecutionStatus}
```

### Estrutura das Chaves (keys.py)
```python
def claim_execution_gsi1_pk(status: ClaimExecutionStatus) -> str:
    """Generates the GSI1 partition key for a claim execution."""
    return f"STATUS#{status.value}"
```

### Possíveis Status
- `ACCEPTED`: GSI1_PK = `STATUS#ACCEPTED`
- `PROCESSING`: GSI1_PK = `STATUS#PROCESSING`
- `COMPLETED`: GSI1_PK = `STATUS#COMPLETED`
- `FAILED`: GSI1_PK = `STATUS#FAILED`

## Requisitos Funcionais

### 1. Identificação de Registros Inconsistentes
- Escanear todos os registros com SK iniciando em `EXECUTION#`
- Comparar `GSI1_PK` atual com `STATUS#{status.value}` esperado
- Catalogar registros que precisam de correção

### 2. Script de Migração
- Função para identificar registros inconsistentes
- Função para corrigir GSI1_PK individual
- Processamento em lotes para não sobrecarregar o DynamoDB
- Logging detalhado das operações

### 3. Função de Update Corrigida
- ✅ Atualizar `update_claim_execution_status` para incluir GSI1_PK
- Garantir que mudanças futuras de status mantenham consistência

### 4. Validação Pós-Migração
- Verificar se todos os registros têm GSI1_PK consistente
- Testar consultas por status via GSI1
- Relatório de migração com estatísticas

## Casos de Uso

### Caso 1: Registro com Status Alterado
```python
# Antes da migração
{
    "pk": "CLAIM#123",
    "sk": "EXECUTION#456",
    "status": "PROCESSING",
    "gsi1_pk": "STATUS#ACCEPTED"  # ← Inconsistente
}

# Após migração
{
    "pk": "CLAIM#123",
    "sk": "EXECUTION#456",
    "status": "PROCESSING",
    "gsi1_pk": "STATUS#PROCESSING"  # ← Corrigido
}
```

### Caso 2: Consulta por Status
```python
# Antes: Retorna resultados incorretos
get_claim_executions_by_status(status=ClaimExecutionStatus.PROCESSING)

# Após: Retorna todos os registros com status PROCESSING
get_claim_executions_by_status(status=ClaimExecutionStatus.PROCESSING)
```

## Implementação

### 1. Script de Migração
```python
def migrate_claim_execution_gsi1_pk(table, dry_run=True):
    """
    Migra registros inconsistentes do GSI1_PK.

    Args:
        table: Tabela DynamoDB
        dry_run: Se True, apenas identifica sem alterar
    """
    # Implementação detalhada no script
```

### 2. Função de Identificação
```python
def find_inconsistent_records(table) -> List[dict]:
    """
    Identifica registros com GSI1_PK inconsistente.

    Returns:
        Lista de registros que precisam correção
    """
    # Implementação detalhada no script
```

## DOs e DON'Ts

### DOs ✅
1. **Execute em ambiente de teste primeiro**: Valide o script antes de produção
2. **Use dry_run inicialmente**: Identifique todos os registros antes de alterar
3. **Implemente rate limiting**: Evite throttling do DynamoDB
4. **Faça backup**: Mantenha backup dos dados antes da migração
5. **Monitore a operação**: Acompanhe logs e métricas durante execução
6. **Valide pós-migração**: Confirme que todos os dados foram corrigidos
7. **Teste consultas GSI1**: Verifique se filtros por status funcionam

### DON'Ts ❌
1. **Não execute sem teste**: Migração sem validação pode corromper dados
2. **Não processe todos de uma vez**: Use lotes para evitar timeout
3. **Não ignore erros**: Trate exceções e documente falhas
4. **Não modifique outros campos**: Foque apenas no GSI1_PK
5. **Não execute em horário de pico**: Escolha janela de menor uso
6. **Não esqueça de logs**: Registre todas as operações para auditoria

## Roadmap/Próximos Passos

### Fase 1: Preparação
- [ ] Criar script de migração
- [ ] Implementar função de identificação
- [ ] Adicionar logging detalhado
- [ ] Testar em ambiente de desenvolvimento

### Fase 2: Validação
- [ ] Executar dry_run em staging
- [ ] Revisar registros identificados
- [ ] Validar script de correção
- [ ] Preparar rollback se necessário

### Fase 3: Execução
- [ ] Executar migração em produção
- [ ] Monitorar operação
- [ ] Validar resultados
- [ ] Documentar estatísticas

### Fase 4: Pós-Migração
- [ ] Verificar consistência dos dados
- [ ] Testar consultas por status
- [ ] Remover scripts temporários
- [ ] Atualizar documentação

## Riscos e Mitigações

### Riscos
- **Throttling DynamoDB**: Migração pode exceder limites de RCU/WCU
- **Dados inconsistentes**: Alterações durante migração podem causar problemas
- **Timeout**: Processo muito longo pode falhar

### Mitigações
- **Rate limiting**: Implementar delays entre operações
- **Processamento em lotes**: Quebrar em chunks menores
- **Retry logic**: Tentar novamente em caso de falha
- **Monitoramento**: Acompanhar métricas do DynamoDB
