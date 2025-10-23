#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar uma lista simples apenas com os números de processo únicos
"""
import re
import os
from pathlib import Path
from typing import List, Set

class GeradorListaProcessos:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        self.processos_unicos = set()
        
    def extrair_processo_de_texto(self, texto: str) -> str:
        """Extrai número de processo do texto usando regex"""
        # Padrão para números de processo: XXXX-XX.XXXX.X.XX.XXXX
        padrao_processo = r'[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]{1}\.[0-9]{2}\.[0-9]{4}'
        match = re.search(padrao_processo, texto)
        return match.group() if match else None
    
    def processar_fragmento(self, caminho_fragmento: Path):
        """Processa um fragmento e extrai números de processo únicos"""
        print(f"📄 Processando: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide por decisões
        partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes_decisao) <= 1:
            print(f"⚠️  Nenhuma decisão encontrada em {caminho_fragmento.name}")
            return
        
        # Processa cada decisão
        for i in range(1, len(partes_decisao), 2):
            if i + 1 < len(partes_decisao):
                conteudo_decisao = partes_decisao[i + 1]  # Conteúdo da decisão
                
                # Extrai número do processo
                processo = self.extrair_processo_de_texto(conteudo_decisao)
                if processo:
                    self.processos_unicos.add(processo)
    
    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos"""
        print("🔍 Iniciando extração de processos únicos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            self.processar_fragmento(fragmento)
        
        print(f"✅ Extração concluída! {len(self.processos_unicos)} processos únicos encontrados")
    
    def gerar_lista_simples(self, nome_arquivo: str = "lista_processos.txt"):
        """Gera uma lista simples com os números de processo"""
        print(f"📝 Gerando lista simples: {nome_arquivo}")
        
        caminho_lista = self.pasta_fragmentos / nome_arquivo
        
        # Ordena os processos
        processos_ordenados = sorted(list(self.processos_unicos))
        
        with open(caminho_lista, 'w', encoding='utf-8') as f:
            f.write(f"# 📋 LISTA DE PROCESSOS ÚNICOS - BPC/LOAS\n\n")
            f.write(f"**Data da extração:** {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
            f.write(f"**Total de processos únicos:** {len(processos_ordenados)}\n\n")
            f.write("---\n\n")
            
            for i, processo in enumerate(processos_ordenados, 1):
                f.write(f"{i:3d}. {processo}\n")
        
        print(f"✅ Lista salva em: {caminho_lista}")
    
    def gerar_csv_simples(self, nome_arquivo: str = "processos_unicos.csv"):
        """Gera um CSV simples apenas com os números de processo únicos"""
        print(f"📊 Gerando CSV simples: {nome_arquivo}")
        
        caminho_csv = self.pasta_fragmentos / nome_arquivo
        
        # Ordena os processos
        processos_ordenados = sorted(list(self.processos_unicos))
        
        with open(caminho_csv, 'w', newline='', encoding='utf-8') as csvfile:
            # Escreve o cabeçalho
            csvfile.write("numero_processo\n")
            
            # Escreve os dados
            for processo in processos_ordenados:
                csvfile.write(f"{processo}\n")
        
        print(f"✅ CSV simples salvo em: {caminho_csv}")
        
        # Mostra resumo
        print(f"\n📊 RESUMO:")
        print(f"   • Processos únicos: {len(processos_ordenados)}")
        print(f"   • Lista simples: lista_processos.txt")
        print(f"   • CSV simples: {nome_arquivo}")

def main():
    gerador = GeradorListaProcessos()
    gerador.processar_todos_fragmentos()
    gerador.gerar_lista_simples()
    gerador.gerar_csv_simples()
    print("\n🎉 Geração de listas finalizada!")

if __name__ == "__main__":
    main() 