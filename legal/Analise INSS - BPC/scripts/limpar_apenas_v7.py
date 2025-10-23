#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para manter apenas a versão V7 dos fragmentos
Remove versões intermediárias e originais, mantendo apenas a versão mais recente
"""

import os
import glob
import shutil
from pathlib import Path

def limpar_apenas_v7():
    """Mantém apenas a versão V7 dos fragmentos"""
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    print("🧹 INICIANDO LIMPEZA - MANTENDO APENAS VERSÃO V7")
    print("=" * 60)
    
    arquivos_removidos = 0
    arquivos_mantidos = 0
    
    # Lista todos os arquivos .md na pasta
    todos_arquivos = glob.glob(os.path.join(diretorio_fragmentos, "*.md"))
    
    # Arquivos especiais que devem ser mantidos (não são fragmentos)
    arquivos_especiais = [
        "RELATORIO_VALIDACAO_PATOLOGIAS_REQUERENTE.md",
        "RESUMO_VALIDACAO_PATOLOGIAS.md"
    ]
    
    for arquivo in todos_arquivos:
        nome_arquivo = os.path.basename(arquivo)
        
        # Verifica se é um arquivo especial que deve ser mantido
        if nome_arquivo in arquivos_especiais:
            print(f"📄 MANTENDO: {nome_arquivo} (arquivo especial)")
            arquivos_mantidos += 1
            continue
        
        # Verifica se é um fragmento V7
        if "_CORRIGIDO_V7.md" in nome_arquivo:
            print(f"✅ MANTENDO: {nome_arquivo} (versão V7)")
            arquivos_mantidos += 1
        else:
            # Remove o arquivo
            try:
                os.remove(arquivo)
                print(f"🗑️  REMOVIDO: {nome_arquivo}")
                arquivos_removidos += 1
            except Exception as e:
                print(f"❌ ERRO ao remover {nome_arquivo}: {e}")
    
    print("\n" + "=" * 60)
    print("📊 RESUMO DA LIMPEZA:")
    print(f"🗑️  Arquivos removidos: {arquivos_removidos}")
    print(f"✅ Arquivos mantidos: {arquivos_mantidos}")
    print(f"📁 Total de arquivos na pasta: {arquivos_mantidos}")
    print()
    print("🎯 LIMPEZA FINALIZADA COM SUCESSO!")
    print("💡 Agora a pasta contém apenas os fragmentos V7 (versão mais precisa)")

if __name__ == "__main__":
    limpar_apenas_v7() 