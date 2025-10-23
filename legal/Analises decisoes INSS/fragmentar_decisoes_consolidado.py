#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script consolidado para fragmentar arquivos de decisões judiciais em arquivos separados.
Funciona para diferentes formatos de arquivos de decisões.

Identifica dois tipos de formato:
1. Primeira instância: Poder Judiciário JUSTIÇA FEDERAL...
2. Segunda instância: Acórdão PODER JUDICIÁRIO...

PADRÕES IDENTIFICADOS:
- Início primeira instância: Poder Judiciário JUSTIÇA FEDERAL + ... + VOTO
- Início segunda instância: Acórdão PODER JUDICIÁRIO + ... + RELATOR:
- Fim: Identificações de pessoas físicas foram ocultadas + Nome do magistrado
"""

import re
import os
from pathlib import Path

def fragmentar_decisoes_consolidado(arquivo_entrada, diretorio_saida):
    """
    Fragmenta um arquivo contendo múltiplas decisões em arquivos separados.
    
    Args:
        arquivo_entrada (str): Caminho do arquivo de entrada
        diretorio_saida (str): Diretório onde serão salvos os arquivos fragmentados
    """
    
    # Criar diretório de saída se não existir
    Path(diretorio_saida).mkdir(parents=True, exist_ok=True)
    
    # Ler o arquivo de entrada
    with open(arquivo_entrada, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Encontrar todas as posições de início de decisões
    posicoes_inicio = []
    
    # Padrão para primeira instância - mais específico
    matches_primeira = re.finditer(r'Poder Judiciário JUSTIÇA FEDERAL.*?VOTO', conteudo, re.DOTALL)
    for match in matches_primeira:
        posicoes_inicio.append(match.start())
    
    # Padrão para segunda instância - mais específico
    matches_segunda = re.finditer(r'Acórdão PODER JUDICIÁRIO.*?RELATOR:', conteudo, re.DOTALL)
    for match in matches_segunda:
        posicoes_inicio.append(match.start())
    
    # Ordenar as posições
    posicoes_inicio.sort()
    
    print(f"Encontradas {len(posicoes_inicio)} posições de início de decisões")
    
    # Contadores
    primeira_instancia = 0
    segunda_instancia = 0
    
    # Fragmentar cada decisão
    for i, pos_inicio in enumerate(posicoes_inicio):
        # Determinar o fim da decisão
        pos_fim = len(conteudo)
        
        # Procurar o próximo início de decisão
        if i + 1 < len(posicoes_inicio):
            pos_fim = posicoes_inicio[i + 1]
        
        # Extrair a decisão
        decisao = conteudo[pos_inicio:pos_fim].strip()
        
        # Determinar o tipo de instância
        if decisao.startswith('Poder Judiciário'):
            tipo = "primeira_instancia"
            primeira_instancia += 1
            numero = primeira_instancia
        else:
            tipo = "segunda_instancia"
            segunda_instancia += 1
            numero = segunda_instancia
        
        # Nome do arquivo
        nome_arquivo = f"decisao_{numero:03d}_{tipo}.md"
        caminho_arquivo = os.path.join(diretorio_saida, nome_arquivo)
        
        # Salvar a decisão
        with open(caminho_arquivo, 'w', encoding='utf-8') as f:
            f.write(decisao)
        
        print(f"Salvo: {nome_arquivo}")
    
    print(f"\nResumo:")
    print(f"- Total de decisões: {len(posicoes_inicio)}")
    print(f"- Primeira instância: {primeira_instancia}")
    print(f"- Segunda instância: {segunda_instancia}")
    print(f"- Arquivos salvos em: {diretorio_saida}")

def verificar_fragmentacao(arquivo_entrada):
    """
    Verifica se um arquivo precisa de fragmentação especial.
    
    Args:
        arquivo_entrada (str): Caminho do arquivo de entrada
    
    Returns:
        bool: True se precisa de fragmentação especial
    """
    with open(arquivo_entrada, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Verificar se o arquivo tem estrutura mais complexa (como parte 1)
    if conteudo.count('Poder Judiciário JUSTIÇA FEDERAL') > conteudo.count('VOTO'):
        return True
    return False

def fragmentar_com_verificacao(arquivo_entrada, diretorio_saida):
    """
    Fragmenta um arquivo com verificação automática do tipo de estrutura.
    
    Args:
        arquivo_entrada (str): Caminho do arquivo de entrada
        diretorio_saida (str): Diretório onde serão salvos os arquivos fragmentados
    """
    
    print(f"Analisando arquivo: {arquivo_entrada}")
    
    if verificar_fragmentacao(arquivo_entrada):
        print("⚠️  Arquivo com estrutura complexa detectado. Usando fragmentação especial...")
        # Para arquivos complexos, usar padrões mais específicos
        fragmentar_decisoes_especial(arquivo_entrada, diretorio_saida)
    else:
        print("✅ Arquivo com estrutura padrão. Usando fragmentação normal...")
        fragmentar_decisoes_consolidado(arquivo_entrada, diretorio_saida)

def fragmentar_decisoes_especial(arquivo_entrada, diretorio_saida):
    """
    Fragmentação especial para arquivos com estrutura mais complexa.
    
    Args:
        arquivo_entrada (str): Caminho do arquivo de entrada
        diretorio_saida (str): Diretório onde serão salvos os arquivos fragmentados
    """
    
    # Criar diretório de saída se não existir
    Path(diretorio_saida).mkdir(parents=True, exist_ok=True)
    
    # Ler o arquivo de entrada
    with open(arquivo_entrada, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Encontrar todas as posições de início de decisões
    posicoes_inicio = []
    
    # Padrão para primeira instância - mais abrangente
    matches_primeira = re.finditer(r'Poder Judiciário JUSTIÇA FEDERAL', conteudo)
    for match in matches_primeira:
        posicoes_inicio.append(match.start())
    
    # Padrão para segunda instância - mais abrangente
    matches_segunda = re.finditer(r'Acórdão PODER JUDICIÁRIO', conteudo)
    for match in matches_segunda:
        posicoes_inicio.append(match.start())
    
    # Ordenar as posições
    posicoes_inicio.sort()
    
    print(f"Encontradas {len(posicoes_inicio)} posições de início de decisões")
    
    # Contadores
    primeira_instancia = 0
    segunda_instancia = 0
    
    # Fragmentar cada decisão
    for i, pos_inicio in enumerate(posicoes_inicio):
        # Determinar o fim da decisão
        pos_fim = len(conteudo)
        
        # Procurar o próximo início de decisão
        if i + 1 < len(posicoes_inicio):
            pos_fim = posicoes_inicio[i + 1]
        
        # Extrair a decisão
        decisao = conteudo[pos_inicio:pos_fim].strip()
        
        # Determinar o tipo de instância
        if decisao.startswith('Poder Judiciário'):
            tipo = "primeira_instancia"
            primeira_instancia += 1
            numero = primeira_instancia
        else:
            tipo = "segunda_instancia"
            segunda_instancia += 1
            numero = segunda_instancia
        
        # Nome do arquivo
        nome_arquivo = f"decisao_{numero:03d}_{tipo}.md"
        caminho_arquivo = os.path.join(diretorio_saida, nome_arquivo)
        
        # Salvar a decisão
        with open(caminho_arquivo, 'w', encoding='utf-8') as f:
            f.write(decisao)
        
        print(f"Salvo: {nome_arquivo}")
    
    print(f"\nResumo:")
    print(f"- Total de decisões: {len(posicoes_inicio)}")
    print(f"- Primeira instância: {primeira_instancia}")
    print(f"- Segunda instância: {segunda_instancia}")
    print(f"- Arquivos salvos em: {diretorio_saida}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) != 3:
        print("Uso: python fragmentar_decisoes_consolidado.py <arquivo_entrada> <diretorio_saida>")
        print("Exemplo: python fragmentar_decisoes_consolidado.py 'acordaos.md' 'decisoes_fragmentadas'")
        sys.exit(1)
    
    arquivo_entrada = sys.argv[1]
    diretorio_saida = sys.argv[2]
    
    if not os.path.exists(arquivo_entrada):
        print(f"❌ Arquivo não encontrado: {arquivo_entrada}")
        sys.exit(1)
    
    fragmentar_com_verificacao(arquivo_entrada, diretorio_saida) 