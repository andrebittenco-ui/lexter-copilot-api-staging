#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para fragmentar novo arquivo e adicionar à pasta consolidada com numeração sequencial.
"""

import os
import re
import shutil
from pathlib import Path
from fragmentar_decisoes_consolidado import fragmentar_com_verificacao

def obter_proximo_numero(diretorio_consolidado):
    """
    Obtém o próximo número sequencial disponível.
    
    Args:
        diretorio_consolidado (str): Diretório com as decisões consolidadas
    
    Returns:
        int: Próximo número disponível
    """
    arquivos = []
    for arquivo in os.listdir(diretorio_consolidado):
        if arquivo.startswith('decisao_') and arquivo.endswith('.md'):
            # Extrair número do arquivo
            match = re.search(r'decisao_(\d+)\.md', arquivo)
            if match:
                arquivos.append(int(match.group(1)))
    
    if not arquivos:
        return 1
    
    return max(arquivos) + 1

def fragmentar_e_adicionar(arquivo_entrada, diretorio_consolidado):
    """
    Fragmenta um novo arquivo e adiciona à pasta consolidada com numeração sequencial.
    
    Args:
        arquivo_entrada (str): Caminho do arquivo de entrada
        diretorio_consolidado (str): Diretório consolidado
    """
    
    print(f"🔍 Analisando arquivo: {arquivo_entrada}")
    
    # Verificar se arquivo existe
    if not os.path.exists(arquivo_entrada):
        print(f"❌ Arquivo não encontrado: {arquivo_entrada}")
        return
    
    # Obter próximo número sequencial
    proximo_numero = obter_proximo_numero(diretorio_consolidado)
    print(f"📊 Próximo número disponível: {proximo_numero}")
    
    # Criar diretório temporário
    diretorio_temp = f"{diretorio_consolidado}_temp"
    Path(diretorio_temp).mkdir(parents=True, exist_ok=True)
    
    try:
        # Fragmentar arquivo
        print(f"⚙️  Fragmentando arquivo...")
        fragmentar_com_verificacao(arquivo_entrada, diretorio_temp)
        
        # Obter arquivos fragmentados
        arquivos_fragmentados = []
        for arquivo in os.listdir(diretorio_temp):
            if arquivo.endswith('.md'):
                arquivos_fragmentados.append(arquivo)
        
        arquivos_fragmentados.sort()
        
        print(f"📁 Encontrados {len(arquivos_fragmentados)} arquivos fragmentados")
        
        # Renomear e mover para pasta consolidada
        for i, arquivo in enumerate(arquivos_fragmentados):
            novo_numero = proximo_numero + i
            novo_nome = f"decisao_{novo_numero:03d}.md"
            
            caminho_origem = os.path.join(diretorio_temp, arquivo)
            caminho_destino = os.path.join(diretorio_consolidado, novo_nome)
            
            # Mover arquivo
            shutil.move(caminho_origem, caminho_destino)
            print(f"✅ Adicionado: {novo_nome}")
        
        print(f"\n🎉 Concluído!")
        print(f"📊 Arquivos adicionados: {len(arquivos_fragmentados)}")
        print(f"📁 Total na pasta consolidada: {len(os.listdir(diretorio_consolidado))}")
        
    finally:
        # Limpar diretório temporário
        if os.path.exists(diretorio_temp):
            shutil.rmtree(diretorio_temp)

def listar_decisoes_consolidadas(diretorio_consolidado):
    """
    Lista as decisões consolidadas.
    
    Args:
        diretorio_consolidado (str): Diretório consolidado
    """
    arquivos = []
    for arquivo in os.listdir(diretorio_consolidado):
        if arquivo.startswith('decisao_') and arquivo.endswith('.md'):
            arquivos.append(arquivo)
    
    arquivos.sort()
    
    print(f"📋 Decisões consolidadas ({len(arquivos)} arquivos):")
    for arquivo in arquivos:
        print(f"  - {arquivo}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Uso: python fragmentar_e_adicionar.py <arquivo_entrada>")
        print("Exemplo: python fragmentar_e_adicionar.py 'novo_acordaos.md'")
        print("\nOpções:")
        print("  --list: Listar decisões consolidadas")
        sys.exit(1)
    
    diretorio_consolidado = "decisoes_consolidadas"
    
    if sys.argv[1] == "--list":
        listar_decisoes_consolidadas(diretorio_consolidado)
    else:
        arquivo_entrada = sys.argv[1]
        fragmentar_e_adicionar(arquivo_entrada, diretorio_consolidado) 