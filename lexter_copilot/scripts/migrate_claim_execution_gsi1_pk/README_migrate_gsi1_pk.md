# Script de Migração GSI1_PK

Este script corrige inconsistências no GSI1_PK das claim executions onde o valor não reflete o status atual do registro.

## Uso

### 1. Identificar registros inconsistentes (modo DRY RUN)
```bash
python lexter_copilot/scripts/migrate_claim_execution_gsi1_pk.py --dry-run
```

### 2. Executar migração real
```bash
python lexter_copilot/scripts/migrate_claim_execution_gsi1_pk.py --execute
```

## O que o script faz

1. **Identifica registros inconsistentes**: Escaneia todas as claim executions e compara o GSI1_PK atual com o esperado baseado no status
2. **Corrige GSI1_PK**: Atualiza o campo `gsi1_pk` para refletir o status atual no formato `STATUS#{status.value}`
3. **Rate limiting**: Implementa delays para evitar throttling do DynamoDB

## Exemplo de saída

```
==================================================
MIGRAÇÃO GSI1_PK - CLAIM EXECUTIONS
Modo: DRY RUN
==================================================
Iniciando busca por registros inconsistentes...
Inconsistência encontrada: CLAIM#123
  Status: PROCESSING
  GSI1_PK atual: STATUS#ACCEPTED
  GSI1_PK esperado: STATUS#PROCESSING
Busca concluída: 1500 registros escaneados
Encontrados 1 registros inconsistentes
DRY RUN: Nenhuma alteração será feita.
Registros que seriam corrigidos: 1
```

## Importante

- **Sempre execute primeiro em modo `--dry-run`** para identificar os registros que serão alterados
- O script implementa rate limiting para evitar throttling do DynamoDB
- Monitore os logs durante a execução para acompanhar o progresso
