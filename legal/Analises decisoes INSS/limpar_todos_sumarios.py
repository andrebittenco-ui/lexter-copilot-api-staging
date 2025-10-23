#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para limpar TODOS os sumários executivos duplicados.
Remove todos os sumários existentes e adiciona apenas um novo.
"""

import os
import re

def limpar_todos_sumarios(caminho_arquivo):
    """Remove TODOS os sumários executivos existentes e adiciona apenas um novo"""
    
    # Ler o arquivo
    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Contar quantos sumários existem
    sumarios_existentes = conteudo.count('# SUMÁRIO EXECUTIVO')
    
    # Se não há sumários, não fazer nada
    if sumarios_existentes == 0:
        return False
    
    # Se há apenas 1 sumário, não fazer nada
    if sumarios_existentes == 1:
        return False
    
    # Remover TODOS os sumários executivos existentes
    # Padrão mais abrangente para capturar sumários
    padrao_sumario = r'# SUMÁRIO EXECUTIVO\s*\n\s*\n(?:- \*\*[^*]+\*\*: [^\n]*\n)*\s*\n---\s*\n\s*'
    
    # Remover todos os sumários encontrados
    conteudo_limpo = re.sub(padrao_sumario, '', conteudo, flags=re.MULTILINE)
    
    # Se ainda houver sumários, usar método mais agressivo
    while '# SUMÁRIO EXECUTIVO' in conteudo_limpo:
        # Encontrar onde começa o conteúdo real (após todos os sumários)
        linhas = conteudo_limpo.split('\n')
        inicio_conteudo = 0
        
        for i, linha in enumerate(linhas):
            if linha.strip().startswith('## ') and 'Poder Judiciário' in linha:
                inicio_conteudo = i
                break
        
        # Pegar apenas o conteúdo real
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
    
    print(f"🧹 LIMPANDO TODOS OS SUMÁRIOS DUPLICADOS")
    print("=" * 60)
    print(f"📁 Pasta: {pasta_fragmentos}")
    print(f"📄 Arquivos a processar: {len(arquivos)}")
    print("-" * 60)
    
    # Contar arquivos com problemas
    arquivos_com_problemas = 0
    arquivos_limpos = 0
    
    # Processar cada arquivo
    for i, arquivo in enumerate(arquivos, 1):
        caminho_completo = os.path.join(pasta_fragmentos, arquivo)
        
        try:
            # Verificar quantos sumários existem
            with open(caminho_completo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
                sumarios_existentes = conteudo.count('# SUMÁRIO EXECUTIVO')
            
            if sumarios_existentes > 1:
                arquivos_com_problemas += 1
                if limpar_todos_sumarios(caminho_completo):
                    arquivos_limpos += 1
                    print(f"✅ {arquivo} - {sumarios_existentes} sumários removidos")
                else:
                    print(f"❌ {arquivo} - Erro na limpeza")
            else:
                print(f"⏭️  {arquivo} - OK ({sumarios_existentes} sumário)")
                
        except Exception as e:
            print(f"❌ {arquivo} - Erro: {str(e)}")
    
    print(f"\n✅ Limpeza concluída!")
    print(f"📊 Total de arquivos processados: {len(arquivos)}")
    print(f"📊 Arquivos com problemas: {arquivos_com_problemas}")
    print(f"📊 Arquivos limpos: {arquivos_limpos}")

if __name__ == "__main__":
    main() 