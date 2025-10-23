#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para fragmentar acórdãos formatados em arquivos separados.
Cada bloco entre |||| será salvo em um arquivo individual.
Processa múltiplos arquivos com numeração crescente.
"""

import os
import re
from pathlib import Path

def fragmentar_acordaos(arquivos_entrada, pasta_saida):
    """
    Fragmenta múltiplos arquivos de acórdãos em arquivos separados.
    
    Args:
        arquivos_entrada (list): Lista de caminhos para os arquivos de entrada
        pasta_saida (str): Caminho para a pasta onde salvar os fragmentos
    """
    
    # Criar pasta de saída se não existir
    Path(pasta_saida).mkdir(parents=True, exist_ok=True)
    
    # Contador global para numeração crescente
    contador_global = 1
    total_fragmentos = 0
    
    # Processar cada arquivo de entrada
    for arquivo_entrada in arquivos_entrada:
        if not os.path.exists(arquivo_entrada):
            print(f"⚠️  Arquivo não encontrado: {arquivo_entrada}")
            continue
            
        print(f"\n📄 Processando: {arquivo_entrada}")
        
        # Ler o arquivo de entrada
        with open(arquivo_entrada, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Dividir o conteúdo pelos separadores ||||
        fragmentos = re.split(r'\|\|\|\|', conteudo)
        
        # Filtrar fragmentos vazios e processar
        fragmentos_validos = []
        for fragmento in fragmentos:
            fragmento = fragmento.strip()
            if fragmento:  # Ignorar fragmentos vazios
                fragmentos_validos.append(fragmento)
        
        print(f"   Encontrados {len(fragmentos_validos)} fragmentos válidos")
        
        # Salvar cada fragmento em um arquivo separado
        for fragmento in fragmentos_validos:
            # Criar nome do arquivo com numeração crescente
            nome_arquivo = f"acordao_{contador_global:04d}.md"
            caminho_arquivo = os.path.join(pasta_saida, nome_arquivo)
            
            # Salvar fragmento
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(fragmento)
            
            print(f"   Salvo: {nome_arquivo}")
            contador_global += 1
            total_fragmentos += 1
    
    print(f"\n✅ Fragmentação concluída!")
    print(f"📊 Total de arquivos processados: {len(arquivos_entrada)}")
    print(f"📄 Total de fragmentos criados: {total_fragmentos}")
    print(f"📁 Pasta de saída: {pasta_saida}")

def main():
    """Função principal"""
    
    # Configurar caminhos dos arquivos de entrada
    arquivos_entrada = [
        "acordaos formatados.md",
        "acordaos formatados parte 2.md", 
        "acordaos formatados parte 3.md"
    ]
    
    pasta_saida = "fragmentos_por_barras"
    
    print("🔧 Fragmentador de Acórdãos")
    print("=" * 50)
    print(f"📁 Pasta de saída: {pasta_saida}")
    print(f"📄 Arquivos a processar: {len(arquivos_entrada)}")
    
    # Verificar se os arquivos existem
    arquivos_existentes = []
    for arquivo in arquivos_entrada:
        if os.path.exists(arquivo):
            arquivos_existentes.append(arquivo)
            print(f"✅ {arquivo}")
        else:
            print(f"❌ {arquivo} (não encontrado)")
    
    if not arquivos_existentes:
        print("\n❌ Nenhum arquivo encontrado para processar!")
        return
    
    print(f"\n🚀 Iniciando fragmentação de {len(arquivos_existentes)} arquivos...")
    print("-" * 50)
    
    # Executar fragmentação
    fragmentar_acordaos(arquivos_existentes, pasta_saida)

if __name__ == "__main__":
    main() 