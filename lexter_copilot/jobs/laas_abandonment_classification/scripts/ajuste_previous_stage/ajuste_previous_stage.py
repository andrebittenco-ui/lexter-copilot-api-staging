"""
Script para atualizar o campo previous_lead_stage com base em mapeamento DE PARA.
Os dados originais (sujos) serão mapeados para os valores padronizados do ClaimStage.
"""

from typing import Optional

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.crud import (
    get_all_abandon_classifications,
    update_previous_lead_stage,
)
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage

# Mapeamento DE PARA dos valores sujos para os valores padronizados
MAPEAMENTO_PREVIOUS_STAGE = {
    # Valores em português para inglês padronizado
    "Triagem": ClaimStage.SCREENING.value,
    "1 Triagem": ClaimStage.SCREENING.value,
    "Em fechamento comercial": ClaimStage.COMMERCIAL_CLOSURE.value,
    "2 Em fechamento comercial": ClaimStage.COMMERCIAL_CLOSURE.value,
    "Em instrução do caso administrativo": ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION.value,
    "3 Em instrução do caso administrativo": ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION.value,
    "Abandonado": ClaimStage.ABANDONED.value,
    # Valores já em inglês mas que podem ter variações
    "ADMINISTRATIVE CASE INSTRUCTION": ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION.value,
    "IN COLLECTION": ClaimStage.IN_COLLECTION.value,
    "SCREENING": ClaimStage.SCREENING.value,
    "COMMERCIAL CLOSURE": ClaimStage.COMMERCIAL_CLOSURE.value,
    # Valores que já estão corretos (para evitar atualizações desnecessárias)
    ClaimStage.SCREENING.value: ClaimStage.SCREENING.value,
    ClaimStage.COMMERCIAL_CLOSURE.value: ClaimStage.COMMERCIAL_CLOSURE.value,
    ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION.value: ClaimStage.ADMINISTRATIVE_CASE_INSTRUCTION.value,
    ClaimStage.ADMINISTRATIVE_FILING.value: ClaimStage.ADMINISTRATIVE_FILING.value,
    ClaimStage.IN_ADMINISTRATIVE_PROCESS.value: ClaimStage.IN_ADMINISTRATIVE_PROCESS.value,
    ClaimStage.JUDICIAL_CASE_INSTRUCTION.value: ClaimStage.JUDICIAL_CASE_INSTRUCTION.value,
    ClaimStage.JUDICIAL_FILING.value: ClaimStage.JUDICIAL_FILING.value,
    ClaimStage.IN_JUDICIAL_PROCESS.value: ClaimStage.IN_JUDICIAL_PROCESS.value,
    ClaimStage.IN_JUDICIAL_EXECUTION.value: ClaimStage.IN_JUDICIAL_EXECUTION.value,
    ClaimStage.IN_COLLECTION.value: ClaimStage.IN_COLLECTION.value,
    ClaimStage.ABANDONED.value: ClaimStage.ABANDONED.value,
}


def ajustar_previous_stage(n: Optional[int] = None):
    """
    Atualiza os valores do campo previous_lead_stage usando o mapeamento DE PARA.
    """
    assistant_table = get_assistant_table()

    # Buscar todas as classificações de abandono
    logger.info("Buscando todas as classificações de abandono...")
    abandon_classifications = get_all_abandon_classifications(assistant_table)
    if n:
        abandon_classifications = abandon_classifications[:n]

    updated_count = 0
    not_found_count = 0
    already_correct_count = 0
    valores_nao_mapeados = set()

    # classification = abandon_classifications[0]
    # classification.previous_lead_stage

    for classification in abandon_classifications:
        previous_stage = classification.previous_lead_stage

        if not previous_stage:
            continue

        # Verificar se precisa de mapeamento
        if previous_stage in MAPEAMENTO_PREVIOUS_STAGE:
            new_value = MAPEAMENTO_PREVIOUS_STAGE[previous_stage]

            # Só atualizar se o valor realmente mudou
            if new_value != previous_stage:
                try:
                    success = update_previous_lead_stage(assistant_table, classification.partner_id, classification.claim_id, new_value)
                    if success:
                        updated_count += 1
                        logger.info(
                            f"Atualizado: {previous_stage} -> {new_value} (Partner: {classification.partner_id}, Claim: {classification.claim_id})"
                        )
                    else:
                        logger.error(f"Falha ao atualizar Partner: {classification.partner_id}, Claim: {classification.claim_id}")
                except Exception as e:
                    logger.error(f"Erro ao atualizar Partner: {classification.partner_id}, Claim: {classification.claim_id}: {e}")
            else:
                already_correct_count += 1
        else:
            valores_nao_mapeados.add(previous_stage)
            not_found_count += 1

    # Relatório final
    logger.info("Processamento concluído:")
    logger.info(f"  - Registros atualizados: {updated_count}")
    logger.info(f"  - Registros já corretos: {already_correct_count}")
    logger.info(f"  - Registros não mapeados: {not_found_count}")

    if valores_nao_mapeados:
        logger.warning("Valores não mapeados encontrados:")
        for valor in sorted(valores_nao_mapeados):
            logger.warning(f"  - '{valor}'")


if __name__ == "__main__":
    n = None
    ajustar_previous_stage(n=n)
