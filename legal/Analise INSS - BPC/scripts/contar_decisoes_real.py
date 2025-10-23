#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para contar as decisões baseado no índice real dos fragmentos
"""

import os
import re
import glob

def contar_decisoes_real():
    """Conta as decisões baseado no índice real"""
    
    # Baseado no índice dos fragmentos
    total_esperado = 225  # 58 + 121 + 46
    
    # Contar decisões reais nos fragmentos
    arquivos_fragmentos = glob.glob('../fragmentos/fragmento_*.md')
    
    total_encontrado = 0
    decisoes_por_fragmento = {}
    
    for arquivo in sorted(arquivos_fragmentos):
        nome_arquivo = os.path.basename(arquivo)
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Contar decisões baseado nos marcadores reais
        marcadores = [
            '## DECISÃO',
            '### 📋 SUMÁRIO EXECUTIVO - DECISÃO',
            'Acórdão',
            'PODER JUDICIÁRIO',
            'V O T O',
            'DECISÃO'
        ]
        
        # Contar ocorrências de cada marcador
        contadores = {}
        for marcador in marcadores:
            contadores[marcador] = conteudo.count(marcador)
        
        # Contar processos únicos
        processos = re.findall(r'\d{7}-\d{2}\.\d{4}\.\d{1}\.\d{2}\.\d{4}', conteudo)
        processos_unicos = len(set(processos))
        
        # Contar sumários executivos
        sumarios = conteudo.count('### 📋 SUMÁRIO EXECUTIVO')
        
        # Usar o maior número entre os contadores
        max_contador = max(contadores.values())
        
        decisoes_por_fragmento[nome_arquivo] = {
            'marcadores': contadores,
            'processos_unicos': processos_unicos,
            'sumarios': sumarios,
            'max_contador': max_contador
        }
        
        # Usar o número de sumários executivos como referência principal
        total_encontrado += sumarios
    
    print("=== CONTAGEM REAL DE DECISÕES ===")
    print(f"Total esperado (índice): {total_esperado}")
    print(f"Total encontrado (sumários): {total_encontrado}")
    print()
    
    print("=== DECISÕES POR FRAGMENTO ===")
    for arquivo, dados in decisoes_por_fragmento.items():
        print(f"{arquivo}: {dados['sumarios']} decisões")
    
    print()
    print("=== RESUMO ===")
    print(f"Fragmentos processados: {len(arquivos_fragmentos)}")
    print(f"Total de decisões encontradas: {total_encontrado}")
    print(f"Diferença do esperado: {total_encontrado - total_esperado}")
    
    return total_encontrado

if __name__ == "__main__":
    contar_decisoes_real() 