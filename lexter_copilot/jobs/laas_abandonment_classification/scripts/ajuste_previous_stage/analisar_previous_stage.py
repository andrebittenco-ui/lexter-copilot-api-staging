"""
Script para analisar os valores atuais do campo previous_lead_stage
antes de executar o ajuste.
"""

from collections import Counter

from lexter_copilot.agents.whatsapp_internal.laas_abandonment_classification.v1.crud import get_all_abandon_classifications
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_assistant_table


def analisar_previous_stage():
    """
    Analisa os valores únicos do campo previous_lead_stage para criar o mapeamento.
    """
    assistant_table = get_assistant_table()

    logger.info("Buscando todas as classificações de abandono...")
    abandon_classifications = get_all_abandon_classifications(assistant_table)

    # Coletar todos os valores de previous_lead_stage
    previous_stages = []
    for classification in abandon_classifications:
        if classification.previous_lead_stage:
            previous_stages.append(classification.previous_lead_stage)

    # Contar ocorrências
    stage_counts = Counter(previous_stages)

    print(f"\nTotal de registros analisados: {len(abandon_classifications)}")
    print(f"Registros com previous_lead_stage preenchido: {len(previous_stages)}")
    print(f"Valores únicos encontrados: {len(stage_counts)}")

    print("\nValores e suas ocorrências:")
    print("=" * 50)
    for stage, count in stage_counts.most_common():
        print(f"'{stage}': {count}")

    return stage_counts


if __name__ == "__main__":
    analisar_previous_stage()
