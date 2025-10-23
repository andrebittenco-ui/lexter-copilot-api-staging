"""
Script principal para executar análise e ajuste do campo previous_lead_stage.
"""

import argparse

from lexter_copilot.jobs.laas_abandonment_classification.scripts.ajuste_previous_stage.ajuste_previous_stage import ajustar_previous_stage
from lexter_copilot.jobs.laas_abandonment_classification.scripts.ajuste_previous_stage.analisar_previous_stage import analisar_previous_stage


def main():
    parser = argparse.ArgumentParser(description="Análise e ajuste do campo previous_lead_stage")
    parser.add_argument(
        "action",
        choices=["analisar", "ajustar", "ambos"],
        help="Ação a ser executada",
    )
    parser.add_argument(
        "--confirmar",
        action="store_true",
        help="Confirma a execução do ajuste sem perguntar",
    )

    args = parser.parse_args()

    if args.action in ["analisar", "ambos"]:
        print("🔍 Executando análise dos dados...")
        print("=" * 60)
        analisar_previous_stage()
        print("=" * 60)
        print("✅ Análise concluída!")

    if args.action in ["ajustar", "ambos"]:
        if args.action == "ambos":
            print("\n" + "=" * 60)

        if not args.confirmar and args.action != "ambos":
            confirm = input("\n⚠️  Deseja executar o ajuste dos dados? (s/N): ")
            if confirm.lower() not in ["s", "sim", "y", "yes"]:
                print("❌ Ajuste cancelado pelo usuário.")
                return

        print("🔧 Executando ajuste dos dados...")
        print("=" * 60)
        ajustar_previous_stage()
        print("=" * 60)
        print("✅ Ajuste concluído!")


if __name__ == "__main__":
    main()
