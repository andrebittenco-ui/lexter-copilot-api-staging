#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para validar decisões consolidadas e analisar números de processo.
"""

import os
import re
from collections import defaultdict, Counter

def extrair_numero_processo(texto):
    """
    Extrai o número de processo do texto.
    
    Args:
        texto (str): Texto da decisão
    
    Returns:
        str: Número de processo ou None se não encontrado
    """
    # Padrões para números de processo
    padroes = [
        r'RECURSO CÍVEL Nº (\d+[-\d\.]+/\w+)',
        r'PROCESSO Nº (\d+[-\d\.]+/\w+)',
        r'APELAÇÃO CÍVEL Nº (\d+[-\d\.]+/\w+)',
        r'(\d{7,}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}/\w+)'
    ]
    
    for padrao in padroes:
        match = re.search(padrao, texto)
        if match:
            return match.group(1)
    
    return None

def validar_decisoes(diretorio):
    """
    Valida todas as decisões consolidadas.
    
    Args:
        diretorio (str): Diretório com as decisões
    """
    
    print("🔍 VALIDANDO DECISÕES CONSOLIDADAS")
    print("=" * 60)
    
    # Coletar dados
    decisoes = []
    numeros_processo = []
    duplicatas = []
    sem_numero = []
    
    # Processar cada arquivo
    for arquivo in sorted(os.listdir(diretorio)):
        if not arquivo.endswith('.md') or not arquivo.startswith('decisao_'):
            continue
        
        caminho = os.path.join(diretorio, arquivo)
        
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Extrair número de processo
            numero_processo = extrair_numero_processo(conteudo)
            
            # Verificar se é um documento completo
            tem_voto = 'VOTO' in conteudo
            tem_acordao = 'ACÓRDÃO' in conteudo
            tem_relator = 'RELATOR' in conteudo
            tem_fim = 'Identificações de pessoas físicas foram ocultadas' in conteudo
            
            decisao_info = {
                'arquivo': arquivo,
                'numero_processo': numero_processo,
                'tem_voto': tem_voto,
                'tem_acordao': tem_acordao,
                'tem_relator': tem_relator,
                'tem_fim': tem_fim,
                'tamanho': len(conteudo),
                'conteudo': conteudo[:200] + '...' if len(conteudo) > 200 else conteudo
            }
            
            decisoes.append(decisao_info)
            
            if numero_processo:
                numeros_processo.append(numero_processo)
            else:
                sem_numero.append(arquivo)
                
        except Exception as e:
            print(f"❌ Erro ao processar {arquivo}: {e}")
    
    # Verificar duplicatas
    contador_processos = Counter(numeros_processo)
    for processo, count in contador_processos.items():
        if count > 1:
            duplicatas.append(processo)
    
    # Análise de estrutura
    estrutura_completa = 0
    estrutura_incompleta = 0
    
    for decisao in decisoes:
        if (decisao['tem_voto'] and decisao['tem_acordao'] and 
            decisao['tem_relator'] and decisao['tem_fim']):
            estrutura_completa += 1
        else:
            estrutura_incompleta += 1
    
    # Relatório
    print(f"📊 ESTATÍSTICAS GERAIS")
    print(f"   - Total de decisões: {len(decisoes)}")
    print(f"   - Com número de processo: {len(numeros_processo)}")
    print(f"   - Sem número de processo: {len(sem_numero)}")
    print(f"   - Estrutura completa: {estrutura_completa}")
    print(f"   - Estrutura incompleta: {estrutura_incompleta}")
    
    print(f"\n🔍 ANÁLISE DE NÚMEROS DE PROCESSO")
    print(f"   - Processos únicos: {len(set(numeros_processo))}")
    print(f"   - Processos duplicados: {len(duplicatas)}")
    
    if duplicatas:
        print(f"\n⚠️  PROCESSOS DUPLICADOS:")
        for processo in duplicatas:
            print(f"   - {processo} ({contador_processos[processo]} vezes)")
    
    if sem_numero:
        print(f"\n⚠️  DECISÕES SEM NÚMERO DE PROCESSO:")
        for arquivo in sem_numero:
            print(f"   - {arquivo}")
    
    # Verificar estrutura das decisões
    print(f"\n📋 ANÁLISE DE ESTRUTURA")
    for decisao in decisoes:
        if not (decisao['tem_voto'] and decisao['tem_acordao'] and 
                decisao['tem_relator'] and decisao['tem_fim']):
            print(f"⚠️  {decisao['arquivo']}:")
            print(f"    - VOTO: {'✅' if decisao['tem_voto'] else '❌'}")
            print(f"    - ACÓRDÃO: {'✅' if decisao['tem_acordao'] else '❌'}")
            print(f"    - RELATOR: {'✅' if decisao['tem_relator'] else '❌'}")
            print(f"    - FIM: {'✅' if decisao['tem_fim'] else '❌'}")
    
    # Resumo final
    print(f"\n🎯 RESUMO FINAL")
    print(f"   - Documentos únicos: {len(set(numeros_processo))}")
    print(f"   - Fragmentos duplicados: {len(numeros_processo) - len(set(numeros_processo))}")
    print(f"   - Fragmentos sem processo: {len(sem_numero)}")
    
    if len(set(numeros_processo)) == len(decisoes) and len(sem_numero) == 0:
        print("✅ VALIDAÇÃO: Cada decisão representa um documento único!")
    else:
        print("⚠️  VALIDAÇÃO: Há problemas de fragmentação!")
    
    return {
        'total_decisoes': len(decisoes),
        'processos_unicos': len(set(numeros_processo)),
        'duplicatas': duplicatas,
        'sem_numero': sem_numero,
        'estrutura_completa': estrutura_completa,
        'estrutura_incompleta': estrutura_incompleta
    }

def listar_processos_unicos(diretorio):
    """
    Lista todos os números de processo únicos.
    
    Args:
        diretorio (str): Diretório com as decisões
    """
    
    print("📋 LISTA DE PROCESSOS ÚNICOS")
    print("=" * 60)
    
    processos = set()
    
    for arquivo in sorted(os.listdir(diretorio)):
        if not arquivo.endswith('.md') or not arquivo.startswith('decisao_'):
            continue
        
        caminho = os.path.join(diretorio, arquivo)
        
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            numero_processo = extrair_numero_processo(conteudo)
            if numero_processo:
                processos.add(numero_processo)
                
        except Exception as e:
            print(f"❌ Erro ao processar {arquivo}: {e}")
    
    for i, processo in enumerate(sorted(processos), 1):
        print(f"{i:3d}. {processo}")
    
    print(f"\n📊 Total de processos únicos: {len(processos)}")

if __name__ == "__main__":
    import sys
    
    diretorio = "decisoes_consolidadas"
    
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        listar_processos_unicos(diretorio)
    else:
        validar_decisoes(diretorio) 