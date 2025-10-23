#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para fragmentar o conteúdo entre barras duplas (//) em arquivos separados.
Cada bloco de texto entre // será salvo em um arquivo individual.
"""

import os
import re
from pathlib import Path

def fragmentar_por_barras(arquivo_entrada, pasta_saida):
    """
    Fragmenta o documento separando o conteúdo entre barras duplas (//).
    
    Args:
        arquivo_entrada (str): Caminho para o arquivo de entrada
        pasta_saida (str): Caminho para a pasta onde salvar os fragmentos
    """
    
    # Criar pasta de saída se não existir
    Path(pasta_saida).mkdir(parents=True, exist_ok=True)
    
    # Ler o arquivo de entrada
    with open(arquivo_entrada, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Dividir o conteúdo por "//" (barras duplas)
    # Usar regex para capturar o conteúdo entre barras duplas
    fragmentos = re.split(r'//', conteudo)
    
    print(f"Encontrados {len(fragmentos)} fragmentos para processar.")
    
    # Processar cada fragmento
    contador = 0
    for i, fragmento in enumerate(fragmentos):
        # Pular fragmentos vazios ou muito pequenos
        if not fragmento.strip() or len(fragmento.strip()) < 10:
            continue
            
        contador += 1
        
        # Extrair informações do cabeçalho para nomear o arquivo
        linhas = fragmento.strip().split('\n')
        if linhas:
            # Pegar a primeira linha que contém informações do processo
            primeira_linha = linhas[0].strip()
            
            # Extrair número do processo se disponível
            numero_processo = None
            match = re.search(r'Nº\s*(\d+[-\d]*\.\d+\.\d+\.\d+)', primeira_linha)
            if match:
                numero_processo = match.group(1).replace('.', '_').replace('-', '_')
            
            # Criar nome do arquivo
            if numero_processo:
                nome_arquivo = f"fragmento_{numero_processo}.md"
            else:
                # Se não conseguir extrair o número, usar índice
                nome_arquivo = f"fragmento_{contador:03d}.md"
            
            # Criar caminho completo do arquivo
            caminho_arquivo = os.path.join(pasta_saida, nome_arquivo)
            
            # Salvar o fragmento em arquivo separado
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(fragmento.strip())
            
            print(f"Salvo: {nome_arquivo}")
    
    print(f"\nFragmentação concluída! {contador} fragmentos salvos em '{pasta_saida}'")

def main():
    """Função principal."""
    
    # Caminhos dos arquivos
    arquivo_entrada = "acordaos formatados parte 2.md"
    pasta_saida = "fragmentos_por_barras"
    
    # Verificar se o arquivo de entrada existe
    if not os.path.exists(arquivo_entrada):
        print(f"Erro: Arquivo '{arquivo_entrada}' não encontrado!")
        return
    
    # Executar a fragmentação
    fragmentar_por_barras(arquivo_entrada, pasta_saida)

if __name__ == "__main__":
    main() 