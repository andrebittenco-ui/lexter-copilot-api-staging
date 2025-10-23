#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Contador de Decisões Únicas
VERSÃO 1.0 - Conta apenas decisões de arquivos únicos
"""

import os
import re
import glob
from collections import Counter

def contar_decisoes_unicas():
    """Conta decisões apenas de arquivos únicos"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    arquivos = glob.glob(os.path.join(diretorio_fragmentos, "*.md"))
    
    print("🔍 CONTAGEM DE DECISÕES ÚNICAS")
    print("=" * 50)
    
    # Agrupar arquivos por base (sem versões)
    arquivos_por_base = {}
    for arquivo in arquivos:
        nome_base = arquivo.split('_CORRIGIDO_')[0] if '_CORRIGIDO_' in arquivo else arquivo
        if nome_base not in arquivos_por_base:
            arquivos_por_base[nome_base] = []
        arquivos_por_base[nome_base].append(arquivo)
    
    # Selecionar apenas um arquivo por base (preferir V7)
    arquivos_unicos = []
    for nome_base, versoes in arquivos_por_base.items():
        # Preferir versão V7 se disponível
        versao_v7 = None
        versao_outra = None
        
        for versao in versoes:
            if '_CORRIGIDO_V7' in versao and '_CORRIGIDO_V8' not in versao:
                versao_v7 = versao
            else:
                versao_outra = versao
        
        # Usar V7 se disponível, senão usar a primeira disponível
        arquivo_selecionado = versao_v7 if versao_v7 else versao_outra
        arquivos_unicos.append(arquivo_selecionado)
    
    print(f"📊 ANÁLISE DE ARQUIVOS:")
    print(f"- Total de arquivos encontrados: {len(arquivos)}")
    print(f"- Arquivos únicos (sem duplicatas): {len(arquivos_unicos)}")
    print(f"- Arquivos duplicados removidos: {len(arquivos) - len(arquivos_unicos)}")
    
    # Contar decisões nos arquivos únicos
    total_decisoes = 0
    detalhes_por_arquivo = {}
    
    for arquivo in arquivos_unicos:
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        nome_arquivo = os.path.basename(arquivo)
        
        # Contar decisões por padrão específico
        decisoes_encontradas = re.findall(r'## DECISÃO \d+', conteudo)
        num_decisoes = len(decisoes_encontradas)
        
        total_decisoes += num_decisoes
        detalhes_por_arquivo[nome_arquivo] = {
            'decisoes': num_decisoes,
            'tamanho': len(conteudo),
            'arquivo': arquivo
        }
    
    print(f"\n📋 RESULTADO FINAL:")
    print(f"- Total de decisões únicas: {total_decisoes}")
    
    # Verificar se bate com sua contagem anterior
    print(f"\n🔍 COMPARAÇÃO:")
    print(f"- Sua contagem anterior: 224 decisões")
    print(f"- Contagem atual (únicas): {total_decisoes}")
    
    if total_decisoes == 224:
        print("✅ CONTAGEM CORRETA! As 224 decisões foram identificadas.")
    elif total_decisoes > 224:
        print(f"⚠️ CONTAGEM MAIOR: {total_decisoes} decisões encontradas")
        print("Possíveis causas:")
        print("- Alguns arquivos podem ter mais decisões do que esperado")
        print("- Pode haver seções marcadas como 'DECISÃO' que não são decisões reais")
    else:
        print(f"⚠️ CONTAGEM MENOR: {total_decisoes} decisões encontradas")
        print("Possíveis causas:")
        print("- Alguns arquivos podem não estar sendo processados")
        print("- Pode haver decisões sem o padrão '## DECISÃO'")
    
    # Mostrar detalhes dos primeiros 10 arquivos
    print(f"\n📄 DETALHES DOS PRIMEIROS 10 ARQUIVOS:")
    
    for i, (nome_arquivo, detalhes) in enumerate(list(detalhes_por_arquivo.items())[:10]):
        print(f"{i+1:2d}. {nome_arquivo}: {detalhes['decisoes']} decisões")
    
    # Verificar se há arquivos com número inesperado de decisões
    print(f"\n⚠️ ARQUIVOS COM MAIS DE 5 DECISÕES:")
    
    arquivos_muitas_decisoes = []
    for nome_arquivo, detalhes in detalhes_por_arquivo.items():
        if detalhes['decisoes'] > 5:
            arquivos_muitas_decisoes.append((nome_arquivo, detalhes['decisoes']))
    
    for nome_arquivo, num_decisoes in sorted(arquivos_muitas_decisoes, key=lambda x: x[1], reverse=True):
        print(f"- {nome_arquivo}: {num_decisoes} decisões")
    
    return total_decisoes, detalhes_por_arquivo

def main():
    """Função principal"""
    contar_decisoes_unicas()

if __name__ == "__main__":
    main() 