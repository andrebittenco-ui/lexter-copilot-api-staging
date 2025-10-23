#!/usr/bin/env python3
"""
Exemplo simples de uso do módulo claim_data_utils.

Este script demonstra como usar as funções utilitárias para extrair
dados de claims de forma mais direta e programática.
"""

import json
import sys
from pathlib import Path

# Importar o módulo utilitário
from .claim_data_utils import ClaimDataExtractor, analyze_conversation_behavior, get_claims_batch_summary, quick_extract_claim_summary


def exemplo_extração_simples(claim_id: str):
    """Exemplo de extração simples usando as funções utilitárias."""
    print(f"🔍 Analisando claim: {claim_id}")
    print("=" * 50)

    try:
        # 1. Resumo rápido
        print("📊 Resumo Rápido:")
        summary = quick_extract_claim_summary(claim_id)
        for key, value in summary.items():
            print(f"  • {key}: {value}")

        print("\n" + "-" * 30)

        # 2. Análise de comportamento
        print("🎯 Análise de Comportamento:")
        behavior = analyze_conversation_behavior(claim_id)

        analysis = behavior["behavior_analysis"]
        print(f"  • Severidade: {analysis['severity_indicator']} {analysis['severity_level']} ({analysis['severity_score']})")
        print(f"  • Mensagens consecutivas: {analysis['consecutive_messages']} ({analysis['message_side']})")
        print(f"  • Alta frequência: {'Sim' if analysis['is_high_frequency'] else 'Não'}")
        print(f"  • Problemático: {'Sim' if analysis['is_problematic'] else 'Não'}")

        print("\n📋 Recomendações:")
        for rec in behavior["recommendations"]:
            print(f"  {rec}")

        print("\n" + "-" * 30)

        # 3. Dados detalhados usando a classe
        print("🔧 Extração Detalhada:")
        extractor = ClaimDataExtractor(claim_id)

        basic_info = extractor.get_basic_info()
        print(f"  • Tipo: {basic_info['type']}")
        print(f"  • Estágio: {basic_info['stage']}")
        print(f"  • Status: {basic_info['status']}")
        print(f"  • Requerente: {basic_info['requester_name']}")

        message_analysis = extractor.get_message_analysis()
        print(f"  • Total de mensagens: {message_analysis['total_messages']}")

        return True

    except Exception as e:
        print(f"❌ Erro: {e}")
        return False


def exemplo_lote_claims(claim_ids: list):
    """Exemplo de processamento em lote de múltiplas claims."""
    print(f"🔄 Processando {len(claim_ids)} claims em lote...")
    print("=" * 50)

    try:
        summaries = get_claims_batch_summary(claim_ids)

        for i, summary in enumerate(summaries, 1):
            print(f"#{i} - Claim: {summary.get('claim_id', 'N/A')}")

            if "error" in summary:
                print(f"  ❌ Erro: {summary['error']}")
            else:
                print(f"  📋 Tipo: {summary.get('type', 'N/A')}")
                print(f"  📍 Estágio: {summary.get('stage', 'N/A')}")
                print(f"  💬 Mensagens: {summary.get('total_messages', 0)}")
                print(f"  👤 Último: {summary.get('last_message_role', 'N/A')}")

                if summary.get("is_reinforcement"):
                    print("  ⚠️ Mensagem de reforço")

                if summary.get("consecutive_count", 0) > 1:
                    side = summary.get("consecutive_side", "N/A")
                    count = summary.get("consecutive_count", 0)
                    print(f"  🔄 {count} mensagens consecutivas ({side})")

            print()

        return summaries

    except Exception as e:
        print(f"❌ Erro no processamento em lote: {e}")
        return []


def exemplo_salvar_json(claim_id: str, output_file: str):
    """Exemplo de como salvar dados extraídos em JSON."""
    print(f"💾 Salvando dados da claim {claim_id} em JSON...")

    try:
        extractor = ClaimDataExtractor(claim_id)
        complete_data = extractor.get_complete_extraction()

        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(complete_data, f, indent=2, ensure_ascii=False, default=str)

        print(f"✅ Dados salvos em: {output_path}")
        print(f"📊 Tamanho: {output_path.stat().st_size / 1024:.2f} KB")

        return output_path

    except Exception as e:
        print(f"❌ Erro ao salvar: {e}")
        return None


def main():
    """Função principal com exemplos de uso."""
    print("🚀 Exemplos de Uso do claim_data_utils")
    print("=" * 60)

    if len(sys.argv) > 1:
        # Usar claim_id fornecido como argumento
        claim_id = sys.argv[1]

        print(f"📝 Executando exemplo com claim: {claim_id}")
        print()

        # Exemplo 1: Extração simples
        success = exemplo_extração_simples(claim_id)

        if success:
            print("\n" + "=" * 60)

            # Exemplo 2: Salvar em JSON
            json_file = f"./exports/claim_{claim_id}_data.json"
            exemplo_salvar_json(claim_id, json_file)
    else:
        print("💡 Exemplos disponíveis:")
        print("1. Extração simples de uma claim")
        print("2. Processamento em lote")
        print("3. Salvar dados em JSON")
        print()

        # Exemplo de lote (com IDs fictícios - não irá funcionar sem IDs reais)
        print("🔄 Exemplo de processamento em lote (com IDs fictícios):")
        print("Para testar com IDs reais, execute:")
        print(f"  python {sys.argv[0]} <claim_id>")

        # Mostrar estrutura esperada sem executar
        print("\n📋 Estrutura de dados extraídos:")
        exemplo_estrutura = {
            "basic_info": {"claim_id": "exemplo", "type": "Aposentadoria", "stage": "Análise", "status": "Em andamento"},
            "conversation_stats": {"total_messages": 10, "last_message_role": "user"},
            "message_analysis": {"consecutive_analysis": {"severity_score": 15.0, "side": "office", "is_high_frequency": False}},
        }

        print(json.dumps(exemplo_estrutura, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
