#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para contar precisamente o número de decisões nos fragmentos
"""

import os
import re
import glob

def contar_decisoes_fragmento(arquivo):
    """Conta o número real de decisões em um fragmento"""
    with open(arquivo, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Contar decisões baseado nos marcadores reais
    marcadores_decisao = [
        '## DECISÃO',
        '### 📋 SUMÁRIO EXECUTIVO - DECISÃO',
        'Acórdão',
        'PODER JUDICIÁRIO',
        'V O T O',
        'DECISÃO'
    ]
    
    # Contar ocorrências de cada marcador
    contadores = {}
    for marcador in marcadores_decisao:
        contadores[marcador] = conteudo.count(marcador)
    
    # Contar processos únicos (números de processo)
    processos = re.findall(r'\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}', conteudo)
    processos_unicos = set(processos)
    
    # Contar relatores únicos
    relatores = re.findall(r'RELATOR[:\s]+([^,\n]+)', conteudo, re.IGNORECASE)
    relatores_unicos = set([r.strip() for r in relatores if r.strip()])
    
    return {
        'arquivo': os.path.basename(arquivo),
        'marcadores': contadores,
        'processos_unicos': len(processos_unicos),
        'relatores_unicos': len(relatores_unicos),
        'processos': list(processos_unicos)
    }

def analisar_todos_fragmentos():
    """Analisa todos os fragmentos e conta as decisões"""
    diretorio_fragmentos = os.path.join(os.path.dirname(__file__), '..', 'fragmentos')
    fragmentos = glob.glob(os.path.join(diretorio_fragmentos, 'fragmento_*.md'))
    
    total_decisoes = 0
    total_processos = 0
    todos_processos = set()
    
    print("=== ANÁLISE PRECISA DOS FRAGMENTOS ===\n")
    
    for fragmento in sorted(fragmentos):
        resultado = contar_decisoes_fragmento(fragmento)
        
        # Estimar número de decisões baseado no número de processos únicos
        decisoes_estimadas = resultado['processos_unicos']
        total_decisoes += decisoes_estimadas
        total_processos += len(resultado['processos'])
        todos_processos.update(resultado['processos'])
        
        print(f"📄 {resultado['arquivo']}:")
        print(f"   - Processos únicos: {resultado['processos_unicos']}")
        print(f"   - Relatores únicos: {resultado['relatores_unicos']}")
        print(f"   - Marcadores encontrados:")
        for marcador, count in resultado['marcadores'].items():
            if count > 0:
                print(f"     * {marcador}: {count}")
        print()
    
    print("=== RESUMO FINAL ===")
    print(f"📊 Total de fragmentos analisados: {len(fragmentos)}")
    print(f"📋 Total de decisões estimadas: {total_decisoes}")
    print(f"📄 Total de processos únicos: {len(todos_processos)}")
    print(f"👨‍⚖️ Total de relatores únicos: {total_decisoes}")
    
    return total_decisoes, len(todos_processos)

if __name__ == "__main__":
    decisoes, processos = analisar_todos_fragmentos() 