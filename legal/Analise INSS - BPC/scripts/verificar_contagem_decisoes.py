#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificador de Contagem de Decisões
VERSÃO 1.0 - Análise da discrepância na contagem
"""

import os
import re
import glob
from collections import Counter

def verificar_contagem_decisoes():
    """Verifica como as decisões estão sendo contadas"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    arquivos = glob.glob(os.path.join(diretorio_fragmentos, "*.md"))
    
    print("🔍 VERIFICAÇÃO DE CONTAGEM DE DECISÕES")
    print("=" * 50)
    
    total_decisoes_por_arquivo = {}
    total_decisoes_por_padrao = {}
    
    for arquivo in arquivos:
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        nome_arquivo = os.path.basename(arquivo)
        
        # Contar por diferentes padrões
        padroes_decisao = [
            (r'## DECISÃO \d+', '## DECISÃO'),
            (r'### 📋 SUMÁRIO EXECUTIVO - DECISÃO \d+', 'SUMÁRIO EXECUTIVO'),
            (r'---\s*\n\s*## DECISÃO \d+', '--- DECISÃO'),
            (r'DECISÃO \d+', 'DECISÃO simples')
        ]
        
        contagens = {}
        for padrao, nome in padroes_decisao:
            matches = re.findall(padrao, conteudo)
            contagens[nome] = len(matches)
        
        # Contar por divisão de texto
        partes_por_decisao = re.split(r'## DECISÃO \d+', conteudo)
        partes_por_separador = re.split(r'---\s*\n', conteudo)
        
        total_decisoes_por_arquivo[nome_arquivo] = {
            'contagens_padrao': contagens,
            'partes_por_decisao': len([p for p in partes_por_decisao if p.strip()]),
            'partes_por_separador': len([p for p in partes_por_separador if p.strip()]),
            'tamanho_arquivo': len(conteudo)
        }
    
    # Análise geral
    print(f"\n📊 ANÁLISE GERAL:")
    print(f"- Total de arquivos: {len(arquivos)}")
    
    total_decisoes_padrao = Counter()
    total_partes_decisao = 0
    total_partes_separador = 0
    
    for arquivo, dados in total_decisoes_por_arquivo.items():
        for padrao, count in dados['contagens_padrao'].items():
            total_decisoes_padrao[padrao] += count
        total_partes_decisao += dados['partes_por_decisao']
        total_partes_separador += dados['partes_por_separador']
    
    print(f"\n📋 CONTAGEM POR PADRÃO:")
    for padrao, count in total_decisoes_padrao.most_common():
        print(f"- {padrao}: {count}")
    
    print(f"\n📄 CONTAGEM POR DIVISÃO:")
    print(f"- Partes por '## DECISÃO': {total_partes_decisao}")
    print(f"- Partes por separador '---': {total_partes_separador}")
    
    # Análise detalhada dos primeiros 5 arquivos
    print(f"\n📄 ANÁLISE DETALHADA (Primeiros 5 arquivos):")
    
    for i, (arquivo, dados) in enumerate(list(total_decisoes_por_arquivo.items())[:5]):
        print(f"\n--- Arquivo {i+1}: {arquivo} ---")
        print(f"Tamanho: {dados['tamanho_arquivo']} caracteres")
        print(f"Contagens por padrão:")
        for padrao, count in dados['contagens_padrao'].items():
            print(f"  - {padrao}: {count}")
        print(f"Partes por '## DECISÃO': {dados['partes_por_decisao']}")
        print(f"Partes por separador: {dados['partes_por_separador']}")
    
    # Verificar se há arquivos com muitas decisões
    print(f"\n⚠️ ARQUIVOS COM MAIS DECISÕES:")
    
    arquivos_muitas_decisoes = []
    for arquivo, dados in total_decisoes_por_arquivo.items():
        total_padrao = sum(dados['contagens_padrao'].values())
        if total_padrao > 10:  # Mais de 10 decisões
            arquivos_muitas_decisoes.append((arquivo, total_padrao))
    
    for arquivo, count in sorted(arquivos_muitas_decisoes, key=lambda x: x[1], reverse=True)[:10]:
        print(f"- {arquivo}: {count} decisões")
    
    # Comparar com contagem anterior
    print(f"\n🔍 COMPARAÇÃO COM CONTAGEM ANTERIOR:")
    print(f"- Sua contagem anterior: 224 decisões")
    print(f"- Contagem atual (padrão): {sum(total_decisoes_padrao.values())}")
    print(f"- Contagem atual (divisão): {total_partes_decisao}")
    
    # Identificar possíveis causas da discrepância
    print(f"\n💡 POSSÍVEIS CAUSAS DA DISCREPÂNCIA:")
    
    if sum(total_decisoes_padrao.values()) > 224:
        print("- O script pode estar contando decisões duplicadas")
        print("- Pode estar contando seções que não são decisões")
        print("- Pode estar contando sumários executivos como decisões separadas")
    
    if total_partes_decisao > 224:
        print("- A divisão por '## DECISÃO' pode estar criando partes extras")
        print("- Pode estar contando cabeçalhos ou seções introdutórias")
    
    # Verificar se há arquivos com versões múltiplas
    print(f"\n📁 VERIFICAÇÃO DE ARQUIVOS MÚLTIPLOS:")
    
    arquivos_base = {}
    for arquivo in arquivos:
        nome_base = arquivo.split('_CORRIGIDO_')[0] if '_CORRIGIDO_' in arquivo else arquivo
        if nome_base not in arquivos_base:
            arquivos_base[nome_base] = []
        arquivos_base[nome_base].append(arquivo)
    
    arquivos_duplicados = {k: v for k, v in arquivos_base.items() if len(v) > 1}
    
    if arquivos_duplicados:
        print("Arquivos com múltiplas versões encontrados:")
        for nome_base, versoes in arquivos_duplicados.items():
            print(f"- {nome_base}: {len(versoes)} versões")
            for versao in versoes:
                print(f"  - {os.path.basename(versao)}")
    else:
        print("Nenhum arquivo duplicado encontrado")

def main():
    """Função principal"""
    verificar_contagem_decisoes()

if __name__ == "__main__":
    main() 