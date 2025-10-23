#!/usr/bin/env python3
"""
Script para migrar GSI1_PK inconsistentes em claim executions.

Este script identifica e corrige registros onde o GSI1_PK não reflete
o status atual do registro.

Usage:
    python lexter_copilot/scripts/migrate_claim_execution_gsi1_pk.py --dry-run
    python lexter_copilot/scripts/migrate_claim_execution_gsi1_pk.py --execute
"""

import time
from typing import Dict, List

from botocore.exceptions import ClientError

from lexter_copilot.constants import PK, SK
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.services.claim_execution import keys
from lexter_copilot.services.claim_execution.enums import ClaimExecutionStatus


def find_inconsistent_records(table) -> List[Dict]:
    """
    Identifica registros com GSI1_PK inconsistente.

    Returns:
        Lista de registros que precisam correção
    """
    inconsistent_records = []
    total_scanned = 0

    logger.info("Iniciando busca por registros inconsistentes...")

    # Scan da tabela para encontrar todas as claim executions
    paginator = table.meta.client.get_paginator("scan")

    for page in paginator.paginate(
        TableName=table.name, FilterExpression="begins_with(sk, :sk_prefix)", ExpressionAttributeValues={":sk_prefix": "EXECUTION#"}
    ):
        items = page.get("Items", [])

        # item = items[0]
        for item in items:
            total_scanned += 1

            status_value = item.get("status")
            current_gsi1_pk = item.get("gsi1_pk")

            if not status_value:
                logger.warning(f"Registro sem status: {item.get('pk', 'N/A')}")
                continue

            # Verificar se o status é válido
            try:
                status = ClaimExecutionStatus(status_value)
            except ValueError:
                logger.warning(f"Status inválido: {status_value}")
                continue

            # Calcular GSI1_PK esperado
            expected_gsi1_pk = keys.claim_execution_gsi1_pk(status)

            # Verificar se está inconsistente
            if current_gsi1_pk != expected_gsi1_pk:
                logger.info(f"Inconsistência encontrada: {item.get('pk')}")
                logger.info(f"  Status: {status_value}")
                logger.info(f"  GSI1_PK atual: {current_gsi1_pk}")
                logger.info(f"  GSI1_PK esperado: {expected_gsi1_pk}")

                inconsistent_records.append(
                    {
                        "pk": item.get("pk"),
                        "sk": item.get("sk"),
                        "status": status_value,
                        "current_gsi1_pk": current_gsi1_pk,
                        "expected_gsi1_pk": expected_gsi1_pk,
                    }
                )

    logger.info(f"Busca concluída: {total_scanned} registros escaneados")
    logger.info(f"Encontrados {len(inconsistent_records)} registros inconsistentes")

    return inconsistent_records


def fix_single_record(table, record: Dict) -> bool:
    """
    Corrige um único registro inconsistente.

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        key = {"pk": record["pk"], "sk": record["sk"]}

        table.update_item(
            Key=key,
            UpdateExpression="SET #gsi1_pk = :gsi1_pk",
            ExpressionAttributeNames={"#gsi1_pk": "gsi1_pk"},
            ExpressionAttributeValues={":gsi1_pk": record["expected_gsi1_pk"]},
            ConditionExpression=f"attribute_exists({PK}) AND attribute_exists({SK})",
        )

        logger.info(f"Registro corrigido: {record['pk']} -> {record['expected_gsi1_pk']}")
        return True

    except ClientError as e:
        logger.error(f"Erro ao corrigir registro {record['pk']}: {e}")
        return False


def migrate_claim_execution_gsi1_pk(dry_run: bool = True) -> None:
    """
    Executa a migração dos registros inconsistentes.

    Args:
        dry_run: Se True, apenas identifica sem alterar
    """
    logger.info("=" * 50)
    logger.info("MIGRAÇÃO GSI1_PK - CLAIM EXECUTIONS")
    logger.info(f"Modo: {'DRY RUN' if dry_run else 'EXECUÇÃO'}")
    logger.info("=" * 50)

    # Obter tabela DynamoDB
    table = get_assistant_table()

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

    successful_updates = 0
    failed_updates = 0

    # record = inconsistent_records[0]
    for i, record in enumerate(inconsistent_records, 1):
        logger.info(f"Processando registro {i}/{len(inconsistent_records)}")

        if fix_single_record(table, record):
            successful_updates += 1
        else:
            failed_updates += 1

        # Rate limiting para evitar throttling
        time.sleep(0.1)

    logger.info("Migração concluída!")
    logger.info(f"Registros atualizados com sucesso: {successful_updates}")
    logger.info(f"Registros com falha: {failed_updates}")


if __name__ == "__main__":
    dry_run = True
    migrate_claim_execution_gsi1_pk(dry_run=dry_run)
