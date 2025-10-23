# Exemplo de Script de Migração - GSI1_PK

## Script de Migração

### Arquivo: `scripts/migrate_claim_execution_gsi1_pk.py`

```python
#!/usr/bin/env python3
"""
Script para migrar GSI1_PK inconsistentes em claim executions.

Usage:
    python scripts/migrate_claim_execution_gsi1_pk.py --dry-run
    python scripts/migrate_claim_execution_gsi1_pk.py --execute
"""

import argparse
import time
from datetime import datetime
from typing import List, Dict, Optional

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from lexter_copilot.constants import GSI1_PK, PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.services.claim_execution import keys
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus


class MigrationStats:
    """Classe para rastrear estatísticas da migração."""

    def __init__(self):
        self.total_scanned = 0
        self.inconsistent_found = 0
        self.successfully_updated = 0
        self.failed_updates = 0
        self.start_time = datetime.now()

    def print_stats(self):
        """Imprime estatísticas da migração."""
        elapsed = datetime.now() - self.start_time
        logger.info("=" * 50)
        logger.info("ESTATÍSTICAS DA MIGRAÇÃO")
        logger.info("=" * 50)
        logger.info(f"Tempo decorrido: {elapsed}")
        logger.info(f"Total de registros escaneados: {self.total_scanned}")
        logger.info(f"Registros inconsistentes encontrados: {self.inconsistent_found}")
        logger.info(f"Registros atualizados com sucesso: {self.successfully_updated}")
        logger.info(f"Registros com falha na atualização: {self.failed_updates}")
        logger.info("=" * 50)


def find_inconsistent_records(table, limit: int = 100) -> List[Dict]:
    """
    Identifica registros com GSI1_PK inconsistente.

    Args:
        table: Tabela DynamoDB
        limit: Limite de registros por scan

    Returns:
        Lista de registros que precisam correção
    """
    inconsistent_records = []
    last_evaluated_key = None
    stats = MigrationStats()

    logger.info("Iniciando busca por registros inconsistentes...")

    while True:
        scan_kwargs = {
            "FilterExpression": Key(SK).begins_with("EXECUTION#"),
            "Limit": limit
        }

        if last_evaluated_key:
            scan_kwargs["ExclusiveStartKey"] = last_evaluated_key

        try:
            response = table.scan(**scan_kwargs)
            items = response.get("Items", [])

            for item in items:
                stats.total_scanned += 1

                # Extrair informações do item
                status_value = item.get("status")
                current_gsi1_pk = item.get("gsi1_pk")

                if not status_value:
                    logger.warning(f"Registro sem status encontrado: {item.get('pk', 'N/A')}")
                    continue

                # Verificar se o status é válido
                try:
                    status = ClaimExecutionStatus(status_value)
                except ValueError:
                    logger.warning(f"Status inválido encontrado: {status_value}")
                    continue

                # Calcular GSI1_PK esperado
                expected_gsi1_pk = keys.claim_execution_gsi1_pk(status)

                # Verificar se está inconsistente
                if current_gsi1_pk != expected_gsi1_pk:
                    logger.info(f"Inconsistência encontrada: {item.get('pk')}")
                    logger.info(f"  Status: {status_value}")
                    logger.info(f"  GSI1_PK atual: {current_gsi1_pk}")
                    logger.info(f"  GSI1_PK esperado: {expected_gsi1_pk}")

                    inconsistent_records.append({
                        "pk": item.get("pk"),
                        "sk": item.get("sk"),
                        "status": status_value,
                        "current_gsi1_pk": current_gsi1_pk,
                        "expected_gsi1_pk": expected_gsi1_pk
                    })
                    stats.inconsistent_found += 1

            # Verificar se há mais páginas
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break

            # Rate limiting para evitar throttling
            time.sleep(0.1)

        except ClientError as e:
            logger.error(f"Erro ao escanear tabela: {e}")
            break

    logger.info(f"Busca concluída. Encontrados {len(inconsistent_records)} registros inconsistentes.")
    stats.print_stats()

    return inconsistent_records


def fix_single_record(table, record: Dict, stats: MigrationStats) -> bool:
    """
    Corrige um único registro inconsistente.

    Args:
        table: Tabela DynamoDB
        record: Registro a ser corrigido
        stats: Objeto de estatísticas

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        key = {
            "pk": record["pk"],
            "sk": record["sk"]
        }

        response = table.update_item(
            Key=key,
            UpdateExpression="SET #gsi1_pk = :gsi1_pk",
            ExpressionAttributeNames={
                "#gsi1_pk": "gsi1_pk"
            },
            ExpressionAttributeValues={
                ":gsi1_pk": record["expected_gsi1_pk"]
            },
            ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
            ReturnValues="UPDATED_NEW"
        )

        logger.info(f"Registro corrigido: {record['pk']} -> {record['expected_gsi1_pk']}")
        stats.successfully_updated += 1
        return True

    except ClientError as e:
        logger.error(f"Erro ao corrigir registro {record['pk']}: {e}")
        stats.failed_updates += 1
        return False


def migrate_claim_execution_gsi1_pk(table, dry_run: bool = True) -> None:
    """
    Executa a migração dos registros inconsistentes.

    Args:
        table: Tabela DynamoDB
        dry_run: Se True, apenas identifica sem alterar
    """
    logger.info("=" * 50)
    logger.info("MIGRAÇÃO GSI1_PK - CLAIM EXECUTIONS")
    logger.info(f"Modo: {'DRY RUN' if dry_run else 'EXECUÇÃO'}")
    logger.info("=" * 50)

    # Encontrar registros inconsistentes
    inconsistent_records = find_inconsistent_records(table)

    if not inconsistent_records:
        logger.info("Nenhum registro inconsistente encontrado. Migração não necessária.")
        return

    if dry_run:
        logger.info("DRY RUN: Nenhuma alteração será feita.")
        logger.info(f"Registros que seriam corrigidos: {len(inconsistent_records)}")
        return

    # Executar correções
    logger.info(f"Iniciando correção de {len(inconsistent_records)} registros...")
    stats = MigrationStats()

    for i, record in enumerate(inconsistent_records, 1):
        logger.info(f"Processando registro {i}/{len(inconsistent_records)}")

        success = fix_single_record(table, record, stats)

        if not success:
            logger.error(f"Falha ao corrigir registro {i}")

        # Rate limiting
        time.sleep(0.05)  # 50ms entre operações

    logger.info("Migração concluída!")
    stats.print_stats()


def validate_migration(table) -> None:
    """
    Valida se a migração foi bem-sucedida.

    Args:
        table: Tabela DynamoDB
    """
    logger.info("Validando migração...")

    inconsistent_records = find_inconsistent_records(table)

    if not inconsistent_records:
        logger.info("✅ Validação bem-sucedida: Nenhum registro inconsistente encontrado!")
    else:
        logger.error(f"❌ Validação falhou: {len(inconsistent_records)} registros ainda inconsistentes")

        # Mostrar alguns exemplos
        for record in inconsistent_records[:5]:
            logger.error(f"  - {record['pk']}: {record['current_gsi1_pk']} -> {record['expected_gsi1_pk']}")


def main():
    """Função principal do script."""
    parser = argparse.ArgumentParser(
        description="Migração GSI1_PK para Claim Executions"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Executar em modo dry-run (apenas identificar registros)"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Executar migração real"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validar migração existente"
    )

    args = parser.parse_args()

    if not any([args.dry_run, args.execute, args.validate]):
        logger.error("Especifique uma ação: --dry-run, --execute ou --validate")
        return

    # Obter tabela DynamoDB
    table = get_assistant_table()

    try:
        if args.validate:
            validate_migration(table)
        else:
            migrate_claim_execution_gsi1_pk(table, dry_run=args.dry_run)

    except KeyboardInterrupt:
        logger.info("Migração interrompida pelo usuário")
    except Exception as e:
        logger.error(f"Erro durante migração: {e}")


if __name__ == "__main__":
    main()
```

## Como Usar

### 1. Identificar Registros Inconsistentes
```bash
python scripts/migrate_claim_execution_gsi1_pk.py --dry-run
```

### 2. Executar Migração
```bash
python scripts/migrate_claim_execution_gsi1_pk.py --execute
```

### 3. Validar Migração
```bash
python scripts/migrate_claim_execution_gsi1_pk.py --validate
```

## Exemplo de Saída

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
Busca concluída. Encontrados 1 registros inconsistentes.
==================================================
ESTATÍSTICAS DA MIGRAÇÃO
==================================================
Tempo decorrido: 0:00:05.123456
Total de registros escaneados: 1500
Registros inconsistentes encontrados: 1
Registros atualizados com sucesso: 0
Registros com falha na atualização: 0
==================================================
```

## Considerações Importantes

### Rate Limiting
- Script implementa delays entre operações para evitar throttling
- Ajuste os valores de `time.sleep()` conforme necessidade

### Monitoramento
- Acompanhe métricas do DynamoDB durante execução
- Monitore logs para identificar problemas

### Rollback
- Mantenha backup dos dados antes da execução
- Documente alterações para possível reversão

### Testes
- Execute sempre em ambiente de desenvolvimento primeiro
- Use `--dry-run` para validar antes da execução real
