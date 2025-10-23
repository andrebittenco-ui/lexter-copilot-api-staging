#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analisador de Resultados da Extração Melhorada
VERSÃO 1.0 - Análise dos resultados da extração
"""

import json
from collections import Counter
import re

def analisar_resultados():
    """Analisa os resultados da extração melhorada"""
    
    try:
        with open("resultados_extracao_melhorada_v1.json", "r", encoding="utf-8") as f:
            dados = json.load(f)
    except FileNotFoundError:
        print("❌ Arquivo de resultados não encontrado!")
        return
    
    print("🔍 ANÁLISE DOS RESULTADOS DA EXTRAÇÃO MELHORADA")
    print("=" * 60)
    
    # Estatísticas gerais
    print(f"\n📊 ESTATÍSTICAS GERAIS:")
    print(f"- Total de arquivos: {dados['total_arquivos']}")
    print(f"- Total de decisões: {dados['estatisticas']['total_decisoes']}")
    
    # Análise de tribunais
    print(f"\n🏛️ ANÁLISE DE TRIBUNAIS:")
    tribunais = Counter(dados['estatisticas']['tribunais_identificados'])
    for tribunal, count in tribunais.most_common(5):
        print(f"- {tribunal}: {count} decisões")
    
    # Análise de patologias
    print(f"\n🏥 ANÁLISE DE PATOLOGIAS:")
    patologias = Counter(dados['estatisticas']['patologias_identificadas'])
    
    # Filtrar patologias relevantes
    patologias_relevantes = {}
    for patologia, count in patologias.items():
        if len(patologia) > 10 and count > 5:  # Filtrar textos longos e frequentes
            continue
        if any(termo in patologia.lower() for termo in ['deficiência', 'transtorno', 'depressão', 'autismo', 'diabetes', 'epilepsia']):
            patologias_relevantes[patologia] = count
    
    for patologia, count in sorted(patologias_relevantes.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"- {patologia}: {count} ocorrências")
    
    # Análise de resultados
    print(f"\n📋 ANÁLISE DE RESULTADOS:")
    resultados = Counter(dados['estatisticas']['resultados_identificados'])
    for resultado, count in resultados.most_common():
        print(f"- {resultado}: {count} decisões")
    
    # Análise detalhada de alguns arquivos
    print(f"\n📄 ANÁLISE DETALHADA (Primeiros 3 arquivos):")
    
    for i, arquivo_resultado in enumerate(dados['arquivos_processados'][:3]):
        print(f"\n--- Arquivo {i+1}: {arquivo_resultado['arquivo'].split('/')[-1]} ---")
        print(f"Decisões: {arquivo_resultado['total_decisoes']}")
        
        for j, decisao in enumerate(arquivo_resultado['decisoes_processadas'][:2]):  # Primeiras 2 decisões
            print(f"\n  Decisão {j+1}:")
            print(f"  - Relator: {decisao['relator_completo']}")
            print(f"  - Tribunal: {decisao['tribunal_completo']}")
            print(f"  - Patologias: {len(decisao['patologias_especificas'])} encontradas")
            print(f"  - Idade: {decisao['idade_requerente']}")
            print(f"  - Resultado: {'Provido' if decisao['resultado_real']['provido'] else 'Negado' if decisao['resultado_real']['negado'] else 'Parcial' if decisao['resultado_real']['parcial'] else 'Não identificado'}")
    
    # Identificar problemas
    print(f"\n⚠️ PROBLEMAS IDENTIFICADOS:")
    
    # Problema 1: Relatores truncados
    relatores_truncados = 0
    for arquivo_resultado in dados['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            if len(decisao['relator_completo']) < 10 or decisao['relator_completo'] == "Não identificado":
                relatores_truncados += 1
    
    print(f"- Relatores truncados ou não identificados: {relatores_truncados}")
    
    # Problema 2: Tribunais truncados
    tribunais_truncados = 0
    for arquivo_resultado in dados['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            if len(decisao['tribunal_completo']) < 15 or decisao['tribunal_completo'] == "Não identificado":
                tribunais_truncados += 1
    
    print(f"- Tribunais truncados ou não identificados: {tribunais_truncados}")
    
    # Problema 3: Patologias muito genéricas
    patologias_genericas = 0
    for arquivo_resultado in dados['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            for patologia in decisao['patologias_especificas']:
                if len(patologia) > 50:  # Textos muito longos são provavelmente genéricos
                    patologias_genericas += 1
    
    print(f"- Patologias muito genéricas (textos longos): {patologias_genericas}")
    
    # Problema 4: Idades não identificadas
    idades_nao_identificadas = 0
    for arquivo_resultado in dados['arquivos_processados']:
        for decisao in arquivo_resultado['decisoes_processadas']:
            if decisao['idade_requerente'] is None:
                idades_nao_identificadas += 1
    
    print(f"- Idades não identificadas: {idades_nao_identificadas}")
    
    # Calcular taxas de sucesso
    total_decisoes = dados['estatisticas']['total_decisoes']
    
    taxa_relatores = ((total_decisoes - relatores_truncados) / total_decisoes) * 100
    taxa_tribunais = ((total_decisoes - tribunais_truncados) / total_decisoes) * 100
    taxa_idades = ((total_decisoes - idades_nao_identificadas) / total_decisoes) * 100
    
    print(f"\n📈 TAXAS DE SUCESSO:")
    print(f"- Taxa de identificação de relatores: {taxa_relatores:.1f}%")
    print(f"- Taxa de identificação de tribunais: {taxa_tribunais:.1f}%")
    print(f"- Taxa de identificação de idades: {taxa_idades:.1f}%")
    
    # Recomendações
    print(f"\n💡 RECOMENDAÇÕES PARA MELHORIA:")
    
    if taxa_relatores < 80:
        print("- Melhorar padrões de extração de relatores")
        print("- Implementar busca contextual mais ampla")
    
    if taxa_tribunais < 80:
        print("- Melhorar padrões de extração de tribunais")
        print("- Adicionar mais variações de nomes de tribunais")
    
    if taxa_idades < 50:
        print("- Melhorar padrões de extração de idade")
        print("- Buscar por mais variações de expressões de idade")
    
    if patologias_genericas > total_decisoes * 0.3:
        print("- Refinar padrões de extração de patologias")
        print("- Implementar filtros para textos muito longos")
        print("- Focar em patologias específicas mencionadas")

def main():
    """Função principal"""
    analisar_resultados()

if __name__ == "__main__":
    main() 