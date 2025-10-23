#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verificador de Decisões Duplas
Script para identificar arquivos que contêm múltiplas decisões concatenadas
"""

import re
from pathlib import Path

class VerificadorDecisoesDuplas:
    def __init__(self, diretorio_decisoes):
        self.diretorio_decisoes = Path(diretorio_decisoes)
        self.decisoes_duplas = []
        
    def verificar_decisao_dupla(self, arquivo):
        """Verifica se um arquivo contém múltiplas decisões"""
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                texto = f.read()
            
            # Padrões para identificar múltiplas decisões
            padroes_decisao = [
                r'RECURSO CÍVEL Nº [\d\.\-]+',
                r'APELAÇÃO CÍVEL Nº [\d\.\-]+',
                r'REMESSA NECESSÁRIA CÍVEL Nº [\d\.\-]+',
                r'ACÓRDÃO',
                r'VOTO',
                r'RELATÓRIO'
            ]
            
            # Contar ocorrências de cada padrão
            ocorrencias = {}
            for padrao in padroes_decisao:
                matches = re.findall(padrao, texto, re.IGNORECASE)
                if matches:
                    ocorrencias[padrao] = len(matches)
            
            # Verificar se há múltiplas decisões
            total_ocorrencias = sum(ocorrencias.values())
            
            # Se há mais de uma ocorrência de padrões de decisão, pode ser dupla
            if total_ocorrencias > 1:
                return {
                    'arquivo': arquivo.name,
                    'ocorrencias': ocorrencias,
                    'total': total_ocorrencias,
                    'texto_preview': texto[:500] + "..." if len(texto) > 500 else texto
                }
            
            return None
            
        except Exception as e:
            print(f"Erro ao verificar {arquivo}: {e}")
            return None
    
    def verificar_todas_decisoes(self):
        """Verifica todas as decisões no diretório"""
        arquivos_decisoes = list(self.diretorio_decisoes.glob("decisao_*.md"))
        
        print(f"Verificando {len(arquivos_decisoes)} arquivos de decisões...")
        
        for arquivo in arquivos_decisoes:
            resultado = self.verificar_decisao_dupla(arquivo)
            if resultado:
                self.decisoes_duplas.append(resultado)
                print(f"⚠️  Possível decisão dupla encontrada: {arquivo.name}")
        
        return self.decisoes_duplas
    
    def gerar_relatorio(self, arquivo_saida):
        """Gera relatório das decisões duplas encontradas"""
        with open(arquivo_saida, 'w', encoding='utf-8') as f:
            f.write("# Relatório de Decisões Duplas\n\n")
            f.write(f"Total de decisões duplas encontradas: {len(self.decisoes_duplas)}\n\n")
            
            for decisao in self.decisoes_duplas:
                f.write(f"## {decisao['arquivo']}\n")
                f.write(f"**Total de ocorrências:** {decisao['total']}\n")
                f.write(f"**Padrões encontrados:**\n")
                for padrao, count in decisao['ocorrencias'].items():
                    f.write(f"- {padrao}: {count} ocorrências\n")
                f.write(f"\n**Preview do texto:**\n")
                f.write(f"```\n{decisao['texto_preview']}\n```\n\n")
                f.write("---\n\n")
    
    def analisar_decisao_146(self):
        """Análise específica da decisão_146.md"""
        arquivo = self.diretorio_decisoes / "decisao_146.md"
        
        if arquivo.exists():
            with open(arquivo, 'r', encoding='utf-8') as f:
                texto = f.read()
            
            # Dividir o texto em partes baseado em padrões de decisão
            partes = re.split(r'(?=RECURSO CÍVEL Nº|APELAÇÃO CÍVEL Nº|REMESSA NECESSÁRIA CÍVEL Nº)', texto)
            
            print(f"Análise da decisão_146.md:")
            print(f"Total de partes encontradas: {len(partes)}")
            
            for i, parte in enumerate(partes):
                if parte.strip():
                    print(f"\n--- PARTE {i+1} ---")
                    print(f"Tamanho: {len(parte)} caracteres")
                    print(f"Primeiras 200 caracteres: {parte[:200]}...")
                    
                    # Extrair número do processo se existir
                    match = re.search(r'(?:RECURSO CÍVEL|APELAÇÃO CÍVEL|REMESSA NECESSÁRIA CÍVEL) Nº ([\d\.\-]+)', parte)
                    if match:
                        print(f"Número do processo: {match.group(1)}")
                    
                    # Verificar resultado
                    if 'negar provimento' in parte.lower():
                        print("Resultado: NEGADO")
                    elif 'dar provimento' in parte.lower() or 'procedente' in parte.lower():
                        print("Resultado: CONCEDIDO")
                    else:
                        print("Resultado: Não identificado")

def main():
    # Configurar caminhos
    diretorio_decisoes = "legal/Analises decisoes INSS/decisoes_consolidadas"
    
    # Criar verificador
    verificador = VerificadorDecisoesDuplas(diretorio_decisoes)
    
    # Verificar todas as decisões
    print("Iniciando verificação de decisões duplas...")
    decisoes_duplas = verificador.verificar_todas_decisoes()
    
    # Gerar relatório
    verificador.gerar_relatorio("legal/Analises decisoes INSS/relatorio_decisoes_duplas.md")
    
    # Análise específica da decisão_146
    verificador.analisar_decisao_146()
    
    print(f"\nVerificação concluída!")
    print(f"Decisões duplas encontradas: {len(decisoes_duplas)}")
    print("Relatório salvo em: relatorio_decisoes_duplas.md")

if __name__ == "__main__":
    main() 