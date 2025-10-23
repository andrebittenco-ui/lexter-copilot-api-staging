#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para investigar a discrepância entre os relatórios
Analisa por que há diferença tão grande nos números entre parte 1 e parte 2
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class InvestigadorDiscrepancia:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def investigar_fragmentos(self):
        """Investiga os fragmentos para entender a discrepância"""
        print("🔍 Investigando discrepância entre fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        estatisticas_por_parte = {
            'parte_1': {'total': 0, 'procedentes': 0, 'improcedentes': 0, 'deficiencia': 0, 'idoso': 0},
            'parte_2': {'total': 0, 'procedentes': 0, 'improcedentes': 0, 'deficiencia': 0, 'idoso': 0}
        }
        
        for fragmento in fragmentos:
            numero_fragmento = int(fragmento.name.split('_')[1])
            
            # Determina se é parte 1 ou parte 2
            if numero_fragmento <= 12:
                parte = 'parte_1'
            else:
                parte = 'parte_2'
            
            print(f"📄 Analisando {fragmento.name} ({parte})")
            
            with open(fragmento, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Conta decisões
            decisoes = len(re.findall(r'## DECISÃO \d+', conteudo))
            estatisticas_por_parte[parte]['total'] += decisoes
            
            # Analisa cada decisão
            partes_decisao = re.split(r'## DECISÃO \d+', conteudo)
            
            for parte_decisao in partes_decisao[1:]:  # Pula primeira parte (cabeçalho)
                # Verifica resultado
                if re.search(r'PROVIDO|PROCEDENTE|FAVORÁVEL|CONCEDIDO|DEFERIDO', parte_decisao, re.IGNORECASE):
                    estatisticas_por_parte[parte]['procedentes'] += 1
                else:
                    estatisticas_por_parte[parte]['improcedentes'] += 1
                
                # Verifica tipo (deficiência ou idoso)
                if re.search(r'65 anos|idoso|idade avançada|pessoa idosa', parte_decisao, re.IGNORECASE):
                    estatisticas_por_parte[parte]['idoso'] += 1
                else:
                    estatisticas_por_parte[parte]['deficiencia'] += 1
        
        # Exibe resultados
        print("\n" + "="*80)
        print("📊 ANÁLISE DETALHADA POR PARTE")
        print("="*80)
        
        for parte, stats in estatisticas_por_parte.items():
            print(f"\n🔍 {parte.upper()}:")
            print(f"   Total de decisões: {stats['total']}")
            print(f"   Procedentes: {stats['procedentes']} ({stats['procedentes']/stats['total']*100:.1f}%)")
            print(f"   Improcedentes: {stats['improcedentes']} ({stats['improcedentes']/stats['total']*100:.1f}%)")
            print(f"   Casos de deficiência: {stats['deficiencia']}")
            print(f"   Casos de idoso: {stats['idoso']}")
        
        # Comparação com relatórios anteriores
        print("\n" + "="*80)
        print("📋 COMPARAÇÃO COM RELATÓRIOS ANTERIORES")
        print("="*80)
        
        print(f"\n📊 RELATÓRIO_FINAL_BPC.md (58 decisões):")
        print(f"   - Procedentes: 8 (13.8%)")
        print(f"   - Improcedentes: 50 (86.2%)")
        print(f"   - BPC Deficiência: 8 casos")
        print(f"   - BPC Idoso: 0 casos")
        
        print(f"\n📊 RELATÓRIO_FINAL_MODELO.md (179 decisões):")
        print(f"   - Procedentes: 176 (98.3%)")
        print(f"   - Improcedentes: 3 (1.7%)")
        print(f"   - BPC Deficiência: 2 casos")
        print(f"   - BPC Idoso: 174 casos")
        
        # Análise da discrepância
        print("\n" + "="*80)
        print("🔍 ANÁLISE DA DISCREPÂNCIA")
        print("="*80)
        
        print(f"\n❓ POSSÍVEIS CAUSAS:")
        print(f"1. **Diferentes fontes de dados**: Parte 1 e Parte 2 podem vir de diferentes")
        print(f"   tribunais, períodos ou tipos de processos")
        print(f"2. **Critérios de seleção diferentes**: Os documentos podem ter sido")
        print(f"   selecionados com critérios distintos")
        print(f"3. **Períodos temporais diferentes**: Parte 1 pode ser de um período")
        print(f"   com critérios mais rigorosos, Parte 2 de período mais flexível")
        print(f"4. **Diferentes instâncias judiciais**: Parte 1 pode ser de primeira")
        print(f"   instância, Parte 2 de segunda instância")
        print(f"5. **Diferentes regiões**: Os processos podem vir de diferentes")
        print(f"   seções judiciárias com jurisprudência distinta")
        
        return estatisticas_por_parte
    
    def analisar_amostras(self):
        """Analisa amostras de fragmentos para entender melhor"""
        print("\n" + "="*80)
        print("🔍 ANÁLISE DE AMOSTRAS")
        print("="*80)
        
        # Analisa fragmento da parte 1
        fragmento_001 = self.pasta_fragmentos / "fragmento_001_decisoes.md"
        if fragmento_001.exists():
            print(f"\n📄 AMOSTRA - Fragmento 001 (Parte 1):")
            with open(fragmento_001, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Busca por palavras-chave
            palavras_chave = ['idoso', '65 anos', 'idade avançada', 'deficiência', 'deficiente', 'incapacidade']
            for palavra in palavras_chave:
                ocorrencias = len(re.findall(palavra, conteudo, re.IGNORECASE))
                if ocorrencias > 0:
                    print(f"   '{palavra}': {ocorrencias} ocorrências")
        
        # Analisa fragmento da parte 2
        fragmento_013 = self.pasta_fragmentos / "fragmento_013_decisoes.md"
        if fragmento_013.exists():
            print(f"\n📄 AMOSTRA - Fragmento 013 (Parte 2):")
            with open(fragmento_013, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Busca por palavras-chave
            palavras_chave = ['idoso', '65 anos', 'idade avançada', 'deficiência', 'deficiente', 'incapacidade']
            for palavra in palavras_chave:
                ocorrencias = len(re.findall(palavra, conteudo, re.IGNORECASE))
                if ocorrencias > 0:
                    print(f"   '{palavra}': {ocorrencias} ocorrências")

def main():
    investigador = InvestigadorDiscrepancia()
    
    # Investiga fragmentos
    estatisticas = investigador.investigar_fragmentos()
    
    # Analisa amostras
    investigador.analisar_amostras()
    
    print("\n" + "="*80)
    print("✅ INVESTIGAÇÃO CONCLUÍDA")
    print("="*80)

if __name__ == "__main__":
    main() 