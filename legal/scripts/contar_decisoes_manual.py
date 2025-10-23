#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para contar manualmente todas as decisões em todos os fragmentos
"""
import re
import os
from pathlib import Path

def contar_decisoes_manual():
    """Conta manualmente todas as decisões"""
    pasta_fragmentos = Path("legal/Analise INSS - BPC/fragmentos")
    
    total_decisoes = 0
    fragmentos_processados = 0
    
    # Lista todos os fragmentos ordenados
    fragmentos = sorted(pasta_fragmentos.glob("fragmento_*_decisoes.md"))
    
    print(f"📁 Encontrados {len(fragmentos)} fragmentos")
    
    for fragmento in fragmentos:
        with open(fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Conta decisões usando regex
        decisoes_encontradas = len(re.findall(r'## Decisão \d+', conteudo))
        
        print(f"📄 {fragmento.name}: {decisoes_encontradas} decisões")
        
        total_decisoes += decisoes_encontradas
        fragmentos_processados += 1
    
    print(f"\n📊 RESUMO:")
    print(f"Fragmentos processados: {fragmentos_processados}")
    print(f"Total de decisões encontradas: {total_decisoes}")
    
    return total_decisoes

if __name__ == "__main__":
    contar_decisoes_manual() 