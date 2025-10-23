#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para manter apenas a versão V5 dos fragmentos
Remove versões intermediárias e originais, mantendo apenas a versão mais recente
"""

import os
import glob
import shutil
from pathlib import Path

def limpar_apenas_v5():
    """Mantém apenas a versão V5 dos fragmentos"""
    
    # Diretório dos fragmentos
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    print("🧹 INICIANDO LIMPEZA - MANTENDO APENAS VERSÃO V5")
    print("=" * 60)
    
    # Contadores
    arquivos_removidos = 0
    arquivos_mantidos = 0
    
    # Lista todos os arquivos na pasta
    todos_arquivos = glob.glob(os.path.join(diretorio_fragmentos, "*.md"))
    
    # Arquivos especiais que devem ser mantidos
    arquivos_especiais = [
        "ESTATISTICAS_PROCESSOS.md",
        "INDICE_FRAGMENTOS.md", 
        "RELATORIO_CORRECAO_CLASSIFICACAO.md",
        "RELATORIO_CORRECAO_FINAL.md",
        "RELATORIO_CORRECAO_PATOLOGIAS_V5.md"
    ]
    
    # Processa cada arquivo
    for arquivo in todos_arquivos:
        nome_arquivo = os.path.basename(arquivo)
        
        # Mantém arquivos especiais
        if nome_arquivo in arquivos_especiais:
            print(f"  ✅ Mantendo arquivo especial: {nome_arquivo}")
            arquivos_mantidos += 1
            continue
        
        # Para fragmentos, mantém apenas V5
        if "fragmento_" in nome_arquivo and nome_arquivo.endswith(".md"):
            if "_CORRIGIDO_V5.md" in nome_arquivo:
                print(f"  ✅ Mantendo versão V5: {nome_arquivo}")
                arquivos_mantidos += 1
            else:
                print(f"  🗑️  Removendo versão não-V5: {nome_arquivo}")
                try:
                    os.remove(arquivo)
                    arquivos_removidos += 1
                except Exception as e:
                    print(f"    ❌ Erro ao remover {nome_arquivo}: {e}")
    
    # Resumo final
    print("\n" + "=" * 60)
    print("📊 RESUMO DA LIMPEZA - APENAS V5")
    print("=" * 60)
    print(f"✅ Arquivos mantidos: {arquivos_mantidos}")
    print(f"🗑️  Arquivos removidos: {arquivos_removidos}")
    print(f"📁 Total de arquivos na pasta: {len(glob.glob(os.path.join(diretorio_fragmentos, '*.md')))}")
    
    # Lista arquivos finais
    print(f"\n📋 ARQUIVOS FINAIS NA PASTA:")
    arquivos_finais = glob.glob(os.path.join(diretorio_fragmentos, "*.md"))
    arquivos_finais.sort()
    
    for arquivo in arquivos_finais:
        nome_arquivo = os.path.basename(arquivo)
        tamanho = os.path.getsize(arquivo) / 1024  # KB
        print(f"  📄 {nome_arquivo} ({tamanho:.1f} KB)")
    
    print("\n🎉 LIMPEZA CONCLUÍDA - APENAS VERSÃO V5 MANTIDA!")

if __name__ == "__main__":
    limpar_apenas_v5() 