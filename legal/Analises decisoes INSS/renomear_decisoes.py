#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para renomear arquivos de decisões para estrutura sequencial.
Renomeia de 'decisao_XXX_tipo.md' para 'decisao_Numero.md'
"""

import os
import re
from pathlib import Path

def renomear_decisoes_sequencial(diretorio):
    """
    Renomeia arquivos de decisões para estrutura sequencial.
    
    Args:
        diretorio (str): Diretório contendo os arquivos de decisões
    """
    
    # Obter lista de arquivos
    arquivos = []
    for arquivo in os.listdir(diretorio):
        if arquivo.endswith('.md') and arquivo.startswith('decisao_'):
            arquivos.append(arquivo)
    
    # Ordenar arquivos
    arquivos.sort()
    
    print(f"Encontrados {len(arquivos)} arquivos para renomear")
    
    # Renomear arquivos
    for i, arquivo in enumerate(arquivos, 1):
        novo_nome = f"decisao_{i:03d}.md"
        caminho_antigo = os.path.join(diretorio, arquivo)
        caminho_novo = os.path.join(diretorio, novo_nome)
        
        # Verificar se o novo nome já existe
        if os.path.exists(caminho_novo):
            print(f"⚠️  Arquivo {novo_nome} já existe, pulando {arquivo}")
            continue
        
        # Renomear arquivo
        os.rename(caminho_antigo, caminho_novo)
        print(f"Renomeado: {arquivo} → {novo_nome}")
    
    print(f"\n✅ Renomeação concluída!")
    print(f"Total de arquivos renomeados: {len(arquivos)}")

if __name__ == "__main__":
    diretorio = "legal/Analises decisoes INSS/decisoes_consolidadas"
    
    if not os.path.exists(diretorio):
        print(f"❌ Diretório não encontrado: {diretorio}")
        exit(1)
    
    print(f"Renomeando arquivos em: {diretorio}")
    renomear_decisoes_sequencial(diretorio) 