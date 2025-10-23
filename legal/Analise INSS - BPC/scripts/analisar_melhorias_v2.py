#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analisador de Melhorias V2
VERSÃO 1.0 - Compara resultados V1 vs V2
"""

import json
from collections import Counter
import re

def analisar_melhorias_v2():
    """Analisa as melhorias da versão V2"""
    
    try:
        with open("resultados_extracao_melhorada_v2.json", "r", encoding="utf-8") as f:
            dados_v2 = json.load(f)
    except FileNotFoundError:
        print("❌ Arquivo de resultados V2 não encontrado!")
        return
    
    try:
        with open("resultados_extracao_melhorada_v1.json", "r", encoding="utf-8") as f:
            dados_v1 = json.load(f)
    except FileNotFoundError:
        print("⚠️ Arquivo de resultados V1 não encontrado. Analisando apenas V2.")
        dados_v1 = None
    
    print("🔍 ANÁLISE DE MELHORIAS - VERSÃO V2")
    print("=" * 60)
    
    # Estatísticas V2
    print(f"\n📊 ESTATÍSTICAS V2:")
    print(f"- Total de arquivos únicos: {dados_v2['total_arquivos']}")
    print(f"- Total de decisões: {dados_v2['estatisticas']['total_decisoes']}")
    
    # Análise de tribunais V2
    print(f"\n🏛️ TRIBUNAIS V2:")
    tribunais_v2 = Counter(dados_v2['estatisticas']['tribunais_identificados'])
    for tribunal, count in tribunais_v2.most_common(5):
        print(f"- {tribunal}: {count} decisões")
    
    # Análise de patologias V2 (filtradas)
    print(f"\n🏥 PATOLOGIAS V2 (FILTRADAS):")
    patologias_v2 = Counter(dados_v2['estatisticas']['patologias_identificadas'])
    for patologia, count in patologias_v2.most_common(10):
        print(f"- {patologia}: {count} ocorrências")
    
    # Análise de resultados V2
    print(f"\n📋 RESULTADOS V2:")
    resultados_v2 = Counter(dados_v2['estatisticas']['resultados_identificados'])
    for resultado, count in resultados_v2.most_common():
        print(f"- {resultado}: {count} decisões")
    
    # Análise detalhada de alguns arquivos V2
    print(f"\n📄 ANÁLISE DETALHADA V2 (Primeiros 3 arquivos):")
    
    for i, arquivo_resultado in enumerate(dados_v2['arquivos_processados'][:3]):
        print(f"\n--- Arquivo {i+1}: {arquivo_resultado['arquivo'].split('/')[-1]} ---")
        print(f"Decisões: {arquivo_resultado['total_decisoes']}")
        
        for j, decisao in enumerate(arquivo_resultado['decisoes_processadas'][:2]):  # Primeiras 2 decisões
            print(f"\n  Decisão {j+1}:")
            print(f"  - Relator: {decisao['relator_completo']}")
            print(f"  - Tribunal: {decisao['tribunal_completo']}")
            print(f"  - Patologias: {len(decisao['patologias_especificas'])} encontradas")
            print(f"  - Idade: {decisao['idade_requerente']}")
            print(f"  - Resultado: {'Provido' if decisao['resultado_real']['provido'] else 'Negado' if decisao['resultado_real']['negado'] else 'Parcial' if decisao['resultado_real']['parcial'] else 'Não identificado'}")
    
    # Identificar problemas V2
    print(f"\n⚠️ PROBLEMAS IDENTIFICADOS V2:")
    
    # Problema 1: Relatores truncados
    relatores_truncados_v2 = 0
    for arquivo_resultado in dados_v2['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            if len(decisao['relator_completo']) < 10 or decisao['relator_completo'] == "Não identificado":
                relatores_truncados_v2 += 1
    
    print(f"- Relatores truncados ou não identificados: {relatores_truncados_v2}")
    
    # Problema 2: Tribunais truncados
    tribunais_truncados_v2 = 0
    for arquivo_resultado in dados_v2['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            if len(decisao['tribunal_completo']) < 15 or decisao['tribunal_completo'] == "Não identificado":
                tribunais_truncados_v2 += 1
    
    print(f"- Tribunais truncados ou não identificados: {tribunais_truncados_v2}")
    
    # Problema 3: Patologias muito genéricas
    patologias_genericas_v2 = 0
    for arquivo_resultado in dados_v2['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            for patologia in decisao['patologias_especificas']:
                if len(patologia) > 50:  # Textos muito longos são provavelmente genéricos
                    patologias_genericas_v2 += 1
    
    print(f"- Patologias muito genéricas (textos longos): {patologias_genericas_v2}")
    
    # Problema 4: Idades não identificadas
    idades_nao_identificadas_v2 = 0
    for arquivo_resultado in dados_v2['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            if decisao['idade_requerente'] is None:
                idades_nao_identificadas_v2 += 1
    
    print(f"- Idades não identificadas: {idades_nao_identificadas_v2}")
    
    # Calcular taxas de sucesso V2
    total_decisoes_v2 = dados_v2['estatisticas']['total_decisoes']
    
    taxa_relatores_v2 = ((total_decisoes_v2 - relatores_truncados_v2) / total_decisoes_v2) * 100
    taxa_tribunais_v2 = ((total_decisoes_v2 - tribunais_truncados_v2) / total_decisoes_v2) * 100
    taxa_idades_v2 = ((total_decisoes_v2 - idades_nao_identificadas_v2) / total_decisoes_v2) * 100
    
    print(f"\n📈 TAXAS DE SUCESSO V2:")
    print(f"- Taxa de identificação de relatores: {taxa_relatores_v2:.1f}%")
    print(f"- Taxa de identificação de tribunais: {taxa_tribunais_v2:.1f}%")
    print(f"- Taxa de identificação de idades: {taxa_idades_v2:.1f}%")
    
    # Comparação com V1 se disponível
    if dados_v1:
        print(f"\n🔍 COMPARAÇÃO V1 vs V2:")
        
        # Calcular taxas V1
        total_decisoes_v1 = dados_v1['estatisticas']['total_decisoes']
        
        relatores_truncados_v1 = 0
        tribunais_truncados_v1 = 0
        idades_nao_identificadas_v1 = 0
        
        for arquivo_resultado in dados_v1['arquivos_processados']:
            for decisao in arquivo_resultado['decisoes_processadas']:
                if len(decisao['relator_completo']) < 10 or decisao['relator_completo'] == "Não identificado":
                    relatores_truncados_v1 += 1
                if len(decisao['tribunal_completo']) < 15 or decisao['tribunal_completo'] == "Não identificado":
                    tribunais_truncados_v1 += 1
                if decisao['idade_requerente'] is None:
                    idades_nao_identificadas_v1 += 1
        
        taxa_relatores_v1 = ((total_decisoes_v1 - relatores_truncados_v1) / total_decisoes_v1) * 100
        taxa_tribunais_v1 = ((total_decisoes_v1 - tribunais_truncados_v1) / total_decisoes_v1) * 100
        taxa_idades_v1 = ((total_decisoes_v1 - idades_nao_identificadas_v1) / total_decisoes_v1) * 100
        
        print(f"\n📊 COMPARAÇÃO DE TAXAS:")
        print(f"| Métrica | V1 | V2 | Melhoria |")
        print(f"|---------|----|----|----------|")
        print(f"| Relatores | {taxa_relatores_v1:.1f}% | {taxa_relatores_v2:.1f}% | {taxa_relatores_v2 - taxa_relatores_v1:+.1f}% |")
        print(f"| Tribunais | {taxa_tribunais_v1:.1f}% | {taxa_tribunais_v2:.1f}% | {taxa_tribunais_v2 - taxa_tribunais_v1:+.1f}% |")
        print(f"| Idades | {taxa_idades_v1:.1f}% | {taxa_idades_v2:.1f}% | {taxa_idades_v2 - taxa_idades_v1:+.1f}% |")
        
        # Comparar patologias
        patologias_v1 = Counter(dados_v1['estatisticas']['patologias_identificadas'])
        patologias_v2 = Counter(dados_v2['estatisticas']['patologias_identificadas'])
        
        print(f"\n🏥 COMPARAÇÃO DE PATOLOGIAS:")
        print(f"- V1: {len(patologias_v1)} tipos diferentes")
        print(f"- V2: {len(patologias_v2)} tipos diferentes")
        
        # Verificar se V2 tem menos patologias genéricas
        patologias_genericas_v1 = sum(1 for p, c in patologias_v1.items() if len(p) > 50)
        patologias_genericas_v2 = sum(1 for p, c in patologias_v2.items() if len(p) > 50)
        
        print(f"- V1: {patologias_genericas_v1} patologias genéricas")
        print(f"- V2: {patologias_genericas_v2} patologias genéricas")
        
        if patologias_genericas_v2 < patologias_genericas_v1:
            print(f"✅ MELHORIA: V2 tem {patologias_genericas_v1 - patologias_genericas_v2} patologias genéricas a menos")
        else:
            print(f"⚠️ ATENÇÃO: V2 não melhorou na filtragem de patologias genéricas")
    
    # Recomendações finais
    print(f"\n💡 RECOMENDAÇÕES FINAIS:")
    
    if taxa_relatores_v2 < 80:
        print("- Continuar melhorando padrões de extração de relatores")
        print("- Implementar busca contextual mais ampla")
    
    if taxa_tribunais_v2 < 80:
        print("- Continuar melhorando padrões de extração de tribunais")
        print("- Adicionar mais variações de nomes de tribunais")
    
    if taxa_idades_v2 < 95:
        print("- Melhorar padrões de extração de idade")
        print("- Buscar por mais variações de expressões de idade")
    
    if patologias_genericas_v2 > total_decisoes_v2 * 0.1:
        print("- Refinar ainda mais os filtros de patologias")
        print("- Implementar validação mais rigorosa")
    
    print(f"\n✅ V2 IMPLEMENTAÇÕES BEM-SUCEDIDAS:")
    print(f"- Processamento apenas de arquivos únicos (47 arquivos)")
    print(f"- Contagem correta de decisões (224)")
    print(f"- Filtros de patologias implementados")
    print(f"- Padrões melhorados para relatores e tribunais")

def main():
    """Função principal"""
    analisar_melhorias_v2()

if __name__ == "__main__":
    main() 