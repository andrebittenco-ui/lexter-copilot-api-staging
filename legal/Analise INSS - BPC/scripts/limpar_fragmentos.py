#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para limpar a pasta de fragmentos
Remove versões desnecessárias e mantém apenas os arquivos originais e a versão mais recente
"""

import os
import glob
import shutil
from pathlib import Path

def limpar_fragmentos():
    """Limpa a pasta de fragmentos removendo versões desnecessárias"""
    
    # Diretório dos fragmentos
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    print("🧹 INICIANDO LIMPEZA DA PASTA DE FRAGMENTOS")
    print("=" * 60)
    
    # Contadores
    arquivos_removidos = 0
    arquivos_mantidos = 0
    
    # Lista todos os arquivos na pasta
    todos_arquivos = glob.glob(os.path.join(diretorio_fragmentos, "*.md"))
    
    # Agrupa arquivos por nome base (sem sufixo de versão)
    arquivos_por_base = {}
    
    for arquivo in todos_arquivos:
        nome_arquivo = os.path.basename(arquivo)
        
        # Identifica o nome base (sem sufixo de versão)
        if "_CORRIGIDO_" in nome_arquivo:
            # Remove o sufixo de versão
            nome_base = nome_arquivo.split("_CORRIGIDO_")[0] + ".md"
        else:
            nome_base = nome_arquivo
        
        if nome_base not in arquivos_por_base:
            arquivos_por_base[nome_base] = []
        
        arquivos_por_base[nome_base].append(arquivo)
    
    # Processa cada grupo de arquivos
    for nome_base, arquivos in arquivos_por_base.items():
        print(f"\n📁 Processando: {nome_base}")
        
        # Separa arquivos originais e corrigidos
        arquivos_originais = [f for f in arquivos if "_CORRIGIDO_" not in f]
        arquivos_corrigidos = [f for f in arquivos if "_CORRIGIDO_" in f]
        
        # Mantém arquivos originais
        for arquivo in arquivos_originais:
            print(f"  ✅ Mantendo original: {os.path.basename(arquivo)}")
            arquivos_mantidos += 1
        
        # Para arquivos corrigidos, mantém apenas a versão mais recente (V5)
        if arquivos_corrigidos:
            # Ordena por versão (V5 é a mais recente)
            arquivos_corrigidos.sort(reverse=True)
            
            # Mantém apenas V5, remove as outras versões
            for arquivo in arquivos_corrigidos:
                nome_arquivo = os.path.basename(arquivo)
                
                if "_CORRIGIDO_V5.md" in nome_arquivo:
                    print(f"  ✅ Mantendo versão mais recente: {nome_arquivo}")
                    arquivos_mantidos += 1
                else:
                    print(f"  🗑️  Removendo versão antiga: {nome_arquivo}")
                    try:
                        os.remove(arquivo)
                        arquivos_removidos += 1
                    except Exception as e:
                        print(f"    ❌ Erro ao remover {nome_arquivo}: {e}")
    
    # Remove arquivos de relatório desnecessários
    relatorios_para_remover = [
        "RELATORIO_VALIDACAO_PATOLOGIAS_REQUERENTE.md",
        "RELATORIO_CORRECAO_PATOLOGIAS_V2.md",
        "RELATORIO_CORRECAO_PATOLOGIAS_V3.md",
        "RELATORIO_CORRECAO_PATOLOGIAS_V4.md"
    ]
    
    print(f"\n📊 REMOVENDO RELATÓRIOS DESNECESSÁRIOS")
    for relatorio in relatorios_para_remover:
        caminho_relatorio = os.path.join(diretorio_fragmentos, relatorio)
        if os.path.exists(caminho_relatorio):
            try:
                os.remove(caminho_relatorio)
                print(f"  🗑️  Removido: {relatorio}")
                arquivos_removidos += 1
            except Exception as e:
                print(f"  ❌ Erro ao remover {relatorio}: {e}")
    
    # Resumo final
    print("\n" + "=" * 60)
    print("📊 RESUMO DA LIMPEZA")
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
    
    print("\n🎉 LIMPEZA CONCLUÍDA COM SUCESSO!")

if __name__ == "__main__":
    limpar_fragmentos() 