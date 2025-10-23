"""
Script de Migração das Chaves do Claim Config

Este script executa a Etapa 2 do plano de migração:
- Escaneia todos os Claim Configs existentes
- Cria novos registros com chaves baseadas apenas em claim_id
- Mantém dados originais intactos durante migração

Estrutura de Chaves:
- Atual: PK="CLAIM#{partner_id}", SK="CONFIG#{claim_id}"
- Nova: PK="CLAIM_CONFIG", SK="CONFIG#{claim_id}"

WARNING: Execute este script em ambiente de staging primeiro!
"""

import sys
from typing import Dict, List, Optional

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeDeserializer
from botocore.exceptions import ClientError

from lexter_copilot.constants import GSI1, GSI1_PK, PK, SK
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.services.claim_configs.keys import claim_config_gsi1_pk, claim_config_new_pk, claim_config_sk


def deserialize_dynamodb_item(item: Dict) -> Dict:
    """Deserializa um item do DynamoDB."""
    deserializer = TypeDeserializer()
    return {k: deserializer.deserialize(v) for k, v in item.items()}


def scan_all_claim_configs(table, test_claim_id: Optional[str] = None) -> List[Dict]:
    """Escaneia todos os Claim Configs existentes usando GSI1."""
    print("🔍 Escaneando todos os Claim Configs existentes...")

    all_items = []
    last_evaluated_key = None

    # GSI1_PK must match the attribute name in DynamoDB (case-sensitive)
    scan_params = {
        "IndexName": GSI1,
        "KeyConditionExpression": Key(GSI1_PK).eq(claim_config_gsi1_pk()),
        "Select": "ALL_ATTRIBUTES",
    }

    while True:
        # Always create a fresh dict to avoid mutating scan_params across iterations
        query_params = scan_params.copy()
        if last_evaluated_key:
            query_params["ExclusiveStartKey"] = last_evaluated_key

        try:
            response = table.query(**query_params)
            items = response.get("Items", [])

            all_items.extend(items)

            print(f"📊 Encontrados {len(all_items)} Claim Configs até agora...")

            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break

        except ClientError as e:
            print(f"❌ Erro ao escanear Claim Configs: {e}")
            break

    if test_claim_id:
        all_items = [item for item in all_items if item.get("claim_id") == test_claim_id]

    print(f"✅ Total de {len(all_items)} Claim Configs encontrados")
    return all_items


def create_new_claim_config_item(old_item: Dict) -> Optional[Dict]:
    """Cria um novo item de Claim Config com as novas chaves."""
    # Extrair claim_id do SK antigo
    old_sk = old_item.get(SK, "")
    claim_id = old_sk.replace("CONFIG#", "") if old_sk.startswith("CONFIG#") else old_item.get("claim_id")

    if not claim_id:
        print(f"⚠️  Não foi possível extrair claim_id do item: {old_item.get(PK, 'N/A')}")
        return None

    new_item = old_item.copy()

    # Atualizar chaves primárias usando constants
    new_item[PK] = claim_config_new_pk()  # "CLAIM_CONFIG"
    new_item[SK] = claim_config_sk(claim_id)  # "CONFIG#{claim_id}"

    # GSI1_PK e GSI1_SK permanecem inalterados

    return new_item


def prepare_new_items(existing_items: List[Dict]) -> tuple[List[Dict], List[str]]:
    """Prepara novos items com chaves atualizadas."""
    new_items = []
    errors = []
    duplicate_claims = {}

    print("\n🔄 Preparando novos items com chaves atualizadas...")

    for i, old_item in enumerate(existing_items):
        try:
            new_item = create_new_claim_config_item(old_item)
            if new_item:
                # Check for duplicates based on new key structure
                new_key = f"{new_item[PK]}#{new_item[SK]}"

                if new_key in duplicate_claims:
                    # Keep the most recent item (based on created_at or timestamp)
                    existing_item = duplicate_claims[new_key]
                    existing_timestamp = existing_item.get("created_at", 0)
                    new_timestamp = new_item.get("created_at", 0)

                    if new_timestamp > existing_timestamp:
                        # Replace with newer item
                        duplicate_claims[new_key] = new_item
                        print(f"  🔄 Substituindo item mais antigo para claim_id: {new_item.get('claim_id', 'N/A')}")
                    else:
                        print(f"  ⏭️  Ignorando item mais antigo para claim_id: {new_item.get('claim_id', 'N/A')}")
                else:
                    duplicate_claims[new_key] = new_item
            else:
                errors.append(f"Item {i}: Não foi possível criar novo item")
        except Exception as e:
            errors.append(f"Item {i}: {str(e)}")

    # Convert deduplicated items back to list
    new_items = list(duplicate_claims.values())

    print(f"✅ {len(new_items)} novos items preparados (após deduplicação)")
    print(f"❌ {len(errors)} erros encontrados")
    print(f"🔄 {len(existing_items) - len(new_items)} items duplicados removidos")

    return new_items, errors


def insert_new_items(table, new_items: List[Dict]) -> tuple[int, List[str]]:
    """Insere novos items na tabela."""
    print(f"\n💾 Inserindo {len(new_items)} novos items...")

    migrated_count = 0
    batch_errors = []

    # Process items in smaller batches to better handle errors
    batch_size = 25  # DynamoDB batch write limit is 25 items

    for batch_start in range(0, len(new_items), batch_size):
        batch_end = min(batch_start + batch_size, len(new_items))
        batch_items = new_items[batch_start:batch_end]

        print(f"  📦 Processando batch {batch_start//batch_size + 1}/{(len(new_items) + batch_size - 1)//batch_size} ({len(batch_items)} items)")

        with table.batch_writer() as batch:
            for i, new_item in enumerate(batch_items):
                try:
                    batch.put_item(Item=new_item)
                    migrated_count += 1
                except ClientError as e:
                    error_code = e.response["Error"]["Code"]
                    if error_code == "ValidationException" and "duplicates" in str(e).lower():
                        batch_errors.append(
                            f"Item {batch_start + i}: Duplicate key detected - PK: {new_item.get(PK, 'N/A')}, SK: {new_item.get(SK, 'N/A')}"
                        )
                    else:
                        batch_errors.append(f"Item {batch_start + i}: {str(e)}")
                except Exception as e:
                    batch_errors.append(f"Item {batch_start + i}: {str(e)}")

        if migrated_count % 100 == 0:
            print(f"  ✅ {migrated_count} items migrados até agora...")

    print(f"✅ Migração concluída: {migrated_count} items migrados")

    if batch_errors:
        print(f"❌ {len(batch_errors)} erros durante inserção:")
        for error in batch_errors[:5]:
            print(f"  - {error}")
        if len(batch_errors) > 5:
            print(f"  ... e mais {len(batch_errors) - 5} erros")

    return migrated_count, batch_errors


def print_errors(errors: List[str]) -> None:
    """Imprime erros encontrados."""
    if errors:
        print("\n📋 Erros encontrados:")
        for error in errors[:10]:
            print(f"  - {error}")
        if len(errors) > 10:
            print(f"  ... e mais {len(errors) - 10} erros")


def print_final_stats(stats: Dict) -> None:
    """Imprime estatísticas finais."""
    print("\n" + "=" * 60)
    print("📊 ESTATÍSTICAS FINAIS:")
    print(f"  Total de items existentes: {stats['total_existing']}")
    print(f"  Novos items preparados: {stats['new_items_prepared']}")
    print(f"  Items migrados: {stats['migrated']}")
    print(f"  Erros: {stats['errors']}")
    print("=" * 60)


def analyze_duplicates(existing_items: List[Dict]) -> Dict:
    """Analisa duplicatas nos items existentes baseado na nova estrutura de chaves."""
    print("\n🔍 Analisando duplicatas na nova estrutura de chaves...")

    claim_id_count = {}
    duplicate_analysis = {"total_items": len(existing_items), "unique_claim_ids": 0, "duplicate_claim_ids": 0, "duplicate_details": []}

    for item in existing_items:
        claim_id = None
        old_sk = item.get(SK, "")
        if old_sk.startswith("CONFIG#"):
            claim_id = old_sk.replace("CONFIG#", "")
        else:
            claim_id = item.get("claim_id")

        if claim_id:
            if claim_id in claim_id_count:
                claim_id_count[claim_id] += 1
            else:
                claim_id_count[claim_id] = 1

    # Analyze duplicates
    for claim_id, count in claim_id_count.items():
        if count > 1:
            duplicate_analysis["duplicate_claim_ids"] += 1
            duplicate_analysis["duplicate_details"].append({"claim_id": claim_id, "count": count})
        else:
            duplicate_analysis["unique_claim_ids"] += 1

    print(f"  Total de items: {duplicate_analysis['total_items']}")
    print(f"  Claim IDs únicos: {duplicate_analysis['unique_claim_ids']}")
    print(f"  Claim IDs com duplicatas: {duplicate_analysis['duplicate_claim_ids']}")

    if duplicate_analysis["duplicate_details"]:
        print("  📋 Detalhes das duplicatas:")
        for detail in duplicate_analysis["duplicate_details"][:10]:  # Show first 10
            print(f"    - claim_id: {detail['claim_id']} ({detail['count']} items)")
        if len(duplicate_analysis["duplicate_details"]) > 10:
            print(f"    ... e mais {len(duplicate_analysis['duplicate_details']) - 10} duplicatas")

    return duplicate_analysis


def verify_no_duplicates(new_items: List[Dict]) -> tuple[bool, List[str]]:
    """Verifica se não há duplicatas nos items preparados."""
    print("\n🔍 Verificando duplicatas nos items preparados...")

    key_count = {}
    duplicates = []

    for i, item in enumerate(new_items):
        key = f"{item.get(PK, '')}#{item.get(SK, '')}"
        if key in key_count:
            duplicates.append(f"Item {i}: Duplicate key {key}")
        else:
            key_count[key] = i

    if duplicates:
        print(f"❌ Encontradas {len(duplicates)} duplicatas:")
        for duplicate in duplicates[:5]:
            print(f"  - {duplicate}")
        if len(duplicates) > 5:
            print(f"  ... e mais {len(duplicates) - 5} duplicatas")
        return False, duplicates
    else:
        print("✅ Nenhuma duplicata encontrada nos items preparados")
        return True, []


def migrate_claim_config_keys(dry_run: bool = True, test_claim_id: Optional[str] = None) -> Dict:
    """Executa a migração das chaves do Claim Config."""
    print("🚀 Iniciando migração das chaves do Claim Config")
    print(f"🔧 Modo: {'DRY RUN' if dry_run else 'EXECUÇÃO REAL'}")
    print("=" * 60)

    try:
        table = get_assistant_table()
        print(f"📋 Usando tabela: {table.name}")
    except Exception as e:
        print(f"❌ Erro ao obter tabela: {e}")
        return {"success": False, "error": str(e)}

    existing_items = scan_all_claim_configs(table, test_claim_id)

    if not existing_items:
        print("⚠️  Nenhum Claim Config encontrado para migração")
        return {"success": True, "migrated": 0, "errors": 0}

    # Analyze duplicates before migration
    duplicate_analysis = analyze_duplicates(existing_items)

    new_items, errors = prepare_new_items(existing_items)
    print_errors(errors)

    # Verify no duplicates in prepared items
    if new_items:
        no_duplicates, duplicate_errors = verify_no_duplicates(new_items)
        if not no_duplicates:
            errors.extend(duplicate_errors)
            if not dry_run:
                print("❌ Migração abortada devido a duplicatas detectadas")
                return {"success": False, "error": "Duplicates detected in prepared items"}

    batch_errors = []
    migrated_count = 0

    if not dry_run and new_items:
        migrated_count, batch_errors = insert_new_items(table, new_items)

    stats = {
        "success": True,
        "total_existing": len(existing_items),
        "new_items_prepared": len(new_items),
        "migrated": migrated_count,
        "errors": len(errors) + len(batch_errors),
        "duplicate_analysis": duplicate_analysis,
    }

    print_final_stats(stats)
    return stats


def validate_migration(table) -> bool:
    """Valida se a migração foi bem-sucedida comparando contagens."""
    print("\n🔍 Validando migração...")

    try:
        # Contar items com chaves antigas
        old_count = 0
        last_key = None

        while True:
            scan_params = {
                "IndexName": GSI1,
                "KeyConditionExpression": Key(GSI1_PK).eq(claim_config_gsi1_pk()),
                "FilterExpression": Key(PK).begins_with("CLAIM#"),
                "Select": "COUNT",
            }

            if last_key:
                scan_params["ExclusiveStartKey"] = last_key

            response = table.query(**scan_params)
            old_count += response.get("Count", 0)

            last_key = response.get("LastEvaluatedKey")
            if not last_key:
                break

        # Contar items com chaves novas
        new_count = 0
        last_key = None

        while True:
            scan_params = {
                "IndexName": GSI1,
                "KeyConditionExpression": Key(GSI1_PK).eq(claim_config_gsi1_pk()),
                "FilterExpression": Key(PK).eq(claim_config_new_pk()),
                "Select": "COUNT",
            }

            if last_key:
                scan_params["ExclusiveStartKey"] = last_key

            response = table.query(**scan_params)
            new_count += response.get("Count", 0)

            last_key = response.get("LastEvaluatedKey")
            if not last_key:
                break

        print(f"  Items com chaves antigas: {old_count}")
        print(f"  Items com chaves novas: {new_count}")

        if new_count > 0:
            print("✅ Migração validada com sucesso!")
            return True
        else:
            print("❌ Nenhum item com chaves novas encontrado")
            return False

    except Exception as e:
        print(f"❌ Erro na validação: {e}")
        return False


def main(test_claim_id: Optional[str] = None):
    """Função principal do script."""
    print("🔧 Script de Migração das Chaves do Claim Config")
    print("=" * 60)

    if len(sys.argv) > 1 and sys.argv[1] == "--execute":
        dry_run = False
        print("⚠️  ATENÇÃO: Executando migração REAL!")
        print("⚠️  Os dados originais serão mantidos, mas novos registros serão criados.")

        confirm = input("\n🤔 Confirma a execução? (digite 'YES' para confirmar): ")
        if confirm != "YES":
            print("❌ Migração cancelada pelo usuário")
            return
    else:
        dry_run = True
        print("🔍 Modo DRY RUN - nenhuma alteração será feita")

    result = migrate_claim_config_keys(dry_run=dry_run, test_claim_id=test_claim_id)

    if result["success"] and not dry_run:
        table = get_assistant_table()
        validation_success = validate_migration(table)

        if validation_success:
            print("\n🎉 Migração concluída com sucesso!")
            print("📝 Próximos passos:")
            print("  1. Testar endpoints com as novas chaves")
            print("  2. Atualizar CRUD operations (Etapa 3)")
            print("  3. Atualizar API endpoints (Etapa 4)")
            print("  4. Remover código legado após validação completa")
        else:
            print("\n⚠️  Migração executada, mas validação falhou")
            print("🔍 Verifique manualmente os dados antes de prosseguir")
    elif not result["success"]:
        print(f"\n❌ Migração falhou: {result.get('error', 'Erro desconhecido')}")
    else:
        print("\n✅ DRY RUN concluído com sucesso")
        print("📝 Para executar a migração real, use: python migrate_claim_config_keys.py --execute")


if __name__ == "__main__":
    # test_claim_id = "6849d6bea532450c5ee7e763"
    test_claim_id = None
    main(test_claim_id)
