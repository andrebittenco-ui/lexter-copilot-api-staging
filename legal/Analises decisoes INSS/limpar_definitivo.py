#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script definitivo para limpar TODOS os sumários executivos.
Remove todos os sumários e deixa apenas o conteúdo original.
"""

import os
import re

def limpar_definitivo(caminho_arquivo):
    """Remove TODOS os sumários executivos de forma definitiva"""
    
    # Ler o arquivo
    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Contar sumários existentes
    sumarios_existentes = conteudo.count('# SUMÁRIO EXECUTIVO')
    
    # Se não há sumários, não fazer nada
    if sumarios_existentes == 0:
        return False
    
    # Dividir o conteúdo em linhas
    linhas = conteudo.split('\n')
    
    # Encontrar onde começa o conteúdo real
    inicio_conteudo = 0
    
    for i, linha in enumerate(linhas):
        # Procurar por marcadores que indicam o início do conteúdo real
        if (linha.strip().startswith('## ') and 'Poder Judiciário' in linha) or \
           (linha.strip().startswith('# ') and 'Poder Judiciário' in linha) or \
           ('JUSTIÇA FEDERAL' in linha and 'Seção Judiciária' in linha):
            inicio_conteudo = i
            break
    
    # Se não encontrou marcador, procurar por outras indicações
    if inicio_conteudo == 0:
        for i, linha in enumerate(linhas):
            if 'RECURSO CÍVEL' in linha or 'RELATORA:' in linha or 'RELATOR:' in linha:
                inicio_conteudo = i
                break
    
    # Se ainda não encontrou, usar a primeira linha que não seja sumário
    if inicio_conteudo == 0:
        for i, linha in enumerate(linhas):
            if linha.strip() and not linha.strip().startswith('# SUMÁRIO EXECUTIVO') and \
               not linha.strip().startswith('- **') and not linha.strip().startswith('---'):
                inicio_conteudo = i
                break
    
    # Pegar apenas o conteúdo real (sem sumários)
    conteudo_limpo = '\n'.join(linhas[inicio_conteudo:])
    
    # Salvar arquivo limpo
    with open(caminho_arquivo, 'w', encoding='utf-8') as f:
        f.write(conteudo_limpo)
    
    return True

def main():
    """Função principal"""
    
    pasta_fragmentos = "fragmentos_por_barras"
    
    if not os.path.exists(pasta_fragmentos):
        print(f"❌ Pasta '{pasta_fragmentos}' não encontrada!")
        return
    
    # Listar todos os arquivos .md na pasta
    arquivos = [f for f in os.listdir(pasta_fragmentos) if f.endswith('.md')]
    arquivos.sort()
    
    if not arquivos:
        print(f"❌ Nenhum arquivo .md encontrado em '{pasta_fragmentos}'!")
        return
    
    print(f"🧹 LIMPEZA DEFINITIVA - REMOVENDO TODOS OS SUMÁRIOS")
    print("=" * 60)
    print(f"📁 Pasta: {pasta_fragmentos}")
    print(f"📄 Arquivos a processar: {len(arquivos)}")
    print("-" * 60)
    
    # Contar arquivos com problemas
    arquivos_com_problemas = 0
    arquivos_limpos = 0
    
    # Processar cada arquivo
    for arquivo in arquivos:
        caminho_completo = os.path.join(pasta_fragmentos, arquivo)
        
        try:
            # Verificar quantos sumários existem
            with open(caminho_completo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
                sumarios_existentes = conteudo.count('# SUMÁRIO EXECUTIVO')
            
            if sumarios_existentes > 0:
                arquivos_com_problemas += 1
                if limpar_definitivo(caminho_completo):
                    arquivos_limpos += 1
                    print(f"✅ {arquivo} - {sumarios_existentes} sumários removidos")
                else:
                    print(f"❌ {arquivo} - Erro na limpeza")
            else:
                print(f"⏭️  {arquivo} - OK (sem sumários)")
                
        except Exception as e:
            print(f"❌ {arquivo} - Erro: {str(e)}")
    
    print(f"\n✅ Limpeza definitiva concluída!")
    print(f"📊 Total de arquivos processados: {len(arquivos)}")
    print(f"📊 Arquivos com sumários: {arquivos_com_problemas}")
    print(f"📊 Arquivos limpos: {arquivos_limpos}")

if __name__ == "__main__":
    main() 