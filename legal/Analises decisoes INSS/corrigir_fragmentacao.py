#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir problemas de fragmentação identificados.
"""

import os
import re
import shutil
from collections import defaultdict
from validar_decisoes import extrair_numero_processo

def identificar_problemas(diretorio):
    """
    Identifica problemas específicos de fragmentação.
    
    Args:
        diretorio (str): Diretório com as decisões
    """
    
    print("🔍 IDENTIFICANDO PROBLEMAS DE FRAGMENTAÇÃO")
    print("=" * 60)
    
    # Mapear processos para arquivos
    processo_para_arquivos = defaultdict(list)
    arquivos_sem_processo = []
    
    for arquivo in sorted(os.listdir(diretorio)):
        if not arquivo.endswith('.md') or not arquivo.startswith('decisao_'):
            continue
        
        caminho = os.path.join(diretorio, arquivo)
        
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            numero_processo = extrair_numero_processo(conteudo)
            
            if numero_processo:
                processo_para_arquivos[numero_processo].append({
                    'arquivo': arquivo,
                    'conteudo': conteudo,
                    'tamanho': len(conteudo)
                })
            else:
                arquivos_sem_processo.append({
                    'arquivo': arquivo,
                    'conteudo': conteudo,
                    'tamanho': len(conteudo)
                })
                
        except Exception as e:
            print(f"❌ Erro ao processar {arquivo}: {e}")
    
    # Identificar processos com múltiplos arquivos
    processos_problematicos = {}
    for processo, arquivos in processo_para_arquivos.items():
        if len(arquivos) > 1:
            processos_problematicos[processo] = arquivos
    
    print(f"📊 ANÁLISE:")
    print(f"   - Processos únicos: {len(processo_para_arquivos)}")
    print(f"   - Processos com múltiplos arquivos: {len(processos_problematicos)}")
    print(f"   - Arquivos sem processo: {len(arquivos_sem_processo)}")
    
    return processos_problematicos, arquivos_sem_processo

def corrigir_fragmentacao(diretorio):
    """
    Corrige problemas de fragmentação.
    
    Args:
        diretorio (str): Diretório com as decisões
    """
    
    print("🔧 CORRIGINDO FRAGMENTAÇÃO")
    print("=" * 60)
    
    # Criar backup
    backup_dir = f"{diretorio}_backup"
    if not os.path.exists(backup_dir):
        shutil.copytree(diretorio, backup_dir)
        print(f"✅ Backup criado: {backup_dir}")
    
    # Identificar problemas
    processos_problematicos, arquivos_sem_processo = identificar_problemas(diretorio)
    
    # Corrigir processos duplicados
    arquivos_removidos = []
    for processo, arquivos in processos_problematicos.items():
        print(f"\n🔍 Processo: {processo}")
        print(f"   Arquivos: {[a['arquivo'] for a in arquivos]}")
        
        # Encontrar o arquivo mais completo
        arquivo_mais_completo = max(arquivos, key=lambda x: x['tamanho'])
        arquivos_para_remover = [a for a in arquivos if a['arquivo'] != arquivo_mais_completo['arquivo']]
        
        print(f"   Manter: {arquivo_mais_completo['arquivo']} ({arquivo_mais_completo['tamanho']} chars)")
        print(f"   Remover: {[a['arquivo'] for a in arquivos_para_remover]}")
        
        # Remover arquivos duplicados
        for arquivo_info in arquivos_para_remover:
            caminho_arquivo = os.path.join(diretorio, arquivo_info['arquivo'])
            os.remove(caminho_arquivo)
            arquivos_removidos.append(arquivo_info['arquivo'])
            print(f"   ✅ Removido: {arquivo_info['arquivo']}")
    
    # Renumerar arquivos restantes
    print(f"\n🔄 RENUMERANDO ARQUIVOS")
    
    arquivos_restantes = []
    for arquivo in sorted(os.listdir(diretorio)):
        if arquivo.endswith('.md') and arquivo.startswith('decisao_'):
            arquivos_restantes.append(arquivo)
    
    # Renumerar sequencialmente
    for i, arquivo_antigo in enumerate(arquivos_restantes, 1):
        arquivo_novo = f"decisao_{i:03d}.md"
        
        if arquivo_antigo != arquivo_novo:
            caminho_antigo = os.path.join(diretorio, arquivo_antigo)
            caminho_novo = os.path.join(diretorio, arquivo_novo)
            os.rename(caminho_antigo, caminho_novo)
            print(f"   {arquivo_antigo} → {arquivo_novo}")
    
    print(f"\n✅ CORREÇÃO CONCLUÍDA")
    print(f"   - Arquivos removidos: {len(arquivos_removidos)}")
    print(f"   - Arquivos restantes: {len(arquivos_restantes)}")
    
    return arquivos_removidos, len(arquivos_restantes)

def verificar_correcao(diretorio):
    """
    Verifica se a correção foi bem-sucedida.
    
    Args:
        diretorio (str): Diretório com as decisões
    """
    
    print("🔍 VERIFICANDO CORREÇÃO")
    print("=" * 60)
    
    # Importar função de validação
    from validar_decisoes import validar_decisoes
    
    # Executar validação
    resultado = validar_decisoes(diretorio)
    
    if resultado['processos_unicos'] == resultado['total_decisoes']:
        print("✅ CORREÇÃO BEM-SUCEDIDA!")
        print("   - Cada arquivo representa um documento único")
        print("   - Não há duplicatas")
    else:
        print("⚠️  AINDA HÁ PROBLEMAS:")
        print(f"   - Processos únicos: {resultado['processos_unicos']}")
        print(f"   - Total de arquivos: {resultado['total_decisoes']}")
        print(f"   - Diferença: {resultado['total_decisoes'] - resultado['processos_unicos']}")

if __name__ == "__main__":
    import sys
    
    diretorio = "decisoes_consolidadas"
    
    if len(sys.argv) > 1 and sys.argv[1] == "--identificar":
        identificar_problemas(diretorio)
    elif len(sys.argv) > 1 and sys.argv[1] == "--corrigir":
        corrigir_fragmentacao(diretorio)
        verificar_correcao(diretorio)
    else:
        print("Uso:")
        print("  python3 corrigir_fragmentacao.py --identificar")
        print("  python3 corrigir_fragmentacao.py --corrigir") 