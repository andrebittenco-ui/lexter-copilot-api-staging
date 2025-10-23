#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para fragmentar arquivo grande de decisões judiciais
Divide o arquivo em partes menores baseadas em cada decisão individual
"""
import re
import os
from pathlib import Path
from typing import List, Dict

class FragmentadorDecisoes:
    def __init__(self, arquivo_entrada: str, pasta_saida: str = None):
        self.arquivo_entrada = Path(arquivo_entrada)
        if pasta_saida:
            self.pasta_saida = Path(pasta_saida)
        else:
            self.pasta_saida = self.arquivo_entrada.parent / "fragmentos"
        
        self.pasta_saida.mkdir(exist_ok=True)
        
    def identificar_decisoes(self, conteudo: str) -> List[Dict]:
        """Identifica as decisões individuais no arquivo"""
        # Padrões para identificar início de decisões
        padroes_decisao = [
            r'## Poder Judiciário.*?RECURSO CÍVEL Nº (\d+-\d+\.\d+\.\d+\.\d+\.\d+)',
            r'## Poder Judiciário.*?REMESSA NECESSÁRIA CÍVEL.*?Nº (\d+-\d+\.\d+\.\d+\.\d+)',
            r'## Poder Judiciário.*?APELAÇÃO CÍVEL.*?Nº (\d+-\d+\.\d+\.\d+\.\d+)',
            r'### Acórdão.*?REMESSA NECESSÁRIA CÍVEL.*?Nº (\d+-\d+\.\d+\.\d+\.\d+)',
            r'### Acórdão.*?APELAÇÃO CÍVEL.*?Nº (\d+-\d+\.\d+\.\d+\.\d+)'
        ]
        
        decisoes = []
        linhas = conteudo.split('\n')
        
        inicio_decisao = 0
        numero_processo = "desconhecido"
        
        for i, linha in enumerate(linhas):
            # Verifica se é início de nova decisão
            for padrao in padroes_decisao:
                match = re.search(padrao, linha)
                if match:
                    # Se já temos uma decisão em andamento, salva ela
                    if inicio_decisao > 0:
                        fim_decisao = i
                        decisao_texto = '\n'.join(linhas[inicio_decisao:fim_decisao])
                        decisoes.append({
                            'numero': numero_processo,
                            'inicio': inicio_decisao,
                            'fim': fim_decisao,
                            'texto': decisao_texto
                        })
                    
                    # Inicia nova decisão
                    inicio_decisao = i
                    numero_processo = match.group(1) if match.group(1) else f"decisao_{len(decisoes)+1}"
                    break
        
        # Adiciona a última decisão
        if inicio_decisao > 0:
            decisao_texto = '\n'.join(linhas[inicio_decisao:])
            decisoes.append({
                'numero': numero_processo,
                'inicio': inicio_decisao,
                'fim': len(linhas),
                'texto': decisao_texto
            })
        
        return decisoes
    
    def fragmentar_arquivo(self, max_decisoes_por_arquivo: int = 5):
        """Fragmenta o arquivo em partes menores"""
        print(f"📖 Lendo arquivo: {self.arquivo_entrada}")
        
        with open(self.arquivo_entrada, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        print("🔍 Identificando decisões...")
        decisoes = self.identificar_decisoes(conteudo)
        
        print(f"📊 Encontradas {len(decisoes)} decisões")
        
        # Divide as decisões em grupos
        grupos = []
        for i in range(0, len(decisoes), max_decisoes_por_arquivo):
            grupo = decisoes[i:i + max_decisoes_por_arquivo]
            grupos.append(grupo)
        
        print(f"📁 Criando {len(grupos)} fragmentos...")
        
        # Cria os arquivos fragmentados
        arquivos_criados = []
        for i, grupo in enumerate(grupos):
            nome_arquivo = f"fragmento_{i+1:03d}_decisoes.md"
            caminho_arquivo = self.pasta_saida / nome_arquivo
            
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(f"# FRAGMENTO {i+1} - DECISÕES JUDICIAIS BPC/LOAS\n\n")
                f.write(f"Este fragmento contém {len(grupo)} decisões.\n\n")
                f.write("---\n\n")
                
                for j, decisao in enumerate(grupo):
                    f.write(f"## DECISÃO {j+1} - Processo: {decisao['numero']}\n\n")
                    f.write(decisao['texto'])
                    f.write("\n\n---\n\n")
            
            arquivos_criados.append(caminho_arquivo)
            print(f"✅ Criado: {nome_arquivo} ({len(grupo)} decisões)")
        
        # Cria arquivo de índice
        self.criar_indice(arquivos_criados, decisoes)
        
        print(f"\n🎉 Fragmentação concluída!")
        print(f"📂 Pasta de saída: {self.pasta_saida}")
        print(f"📄 Total de fragmentos: {len(arquivos_criados)}")
        
        return arquivos_criados
    
    def criar_indice(self, arquivos: List[Path], decisoes: List[Dict]):
        """Cria um arquivo de índice com informações sobre todos os fragmentos"""
        caminho_indice = self.pasta_saida / "INDICE_FRAGMENTOS.md"
        
        with open(caminho_indice, 'w', encoding='utf-8') as f:
            f.write("# ÍNDICE DOS FRAGMENTOS\n\n")
            f.write(f"Arquivo original: `{self.arquivo_entrada.name}`\n")
            f.write(f"Total de decisões: {len(decisoes)}\n")
            f.write(f"Total de fragmentos: {len(arquivos)}\n\n")
            
            f.write("## Lista de Fragmentos\n\n")
            for i, arquivo in enumerate(arquivos):
                f.write(f"### Fragmento {i+1}\n")
                f.write(f"- **Arquivo:** `{arquivo.name}`\n")
                f.write(f"- **Decisões:** {i*5+1} a {min((i+1)*5, len(decisoes))}\n")
                f.write(f"- **Processos:** ")
                
                inicio = i * 5
                fim = min((i+1) * 5, len(decisoes))
                processos = [decisoes[j]['numero'] for j in range(inicio, fim)]
                f.write(", ".join(processos))
                f.write("\n\n")
            
            f.write("## Decisões por Fragmento\n\n")
            for i, arquivo in enumerate(arquivos):
                f.write(f"### Fragmento {i+1} - {arquivo.name}\n\n")
                
                inicio = i * 5
                fim = min((i+1) * 5, len(decisoes))
                
                for j in range(inicio, fim):
                    decisao = decisoes[j]
                    f.write(f"{j+1}. **Processo:** {decisao['numero']}\n")
                    f.write(f"   - Linhas: {decisao['inicio']+1} a {decisao['fim']}\n")
                    f.write(f"   - Tamanho: {len(decisao['texto'])} caracteres\n\n")
        
        print(f"📋 Índice criado: {caminho_indice}")

def main():
    """Função principal"""
    arquivo_entrada = "legal/Analise INSS - BPC/acordaos formatados.md"
    
    if not os.path.exists(arquivo_entrada):
        print(f"❌ Arquivo não encontrado: {arquivo_entrada}")
        return
    
    fragmentador = FragmentadorDecisoes(arquivo_entrada)
    
    # Fragmenta o arquivo (5 decisões por arquivo)
    arquivos_criados = fragmentador.fragmentar_arquivo(max_decisoes_por_arquivo=5)
    
    print(f"\n📝 Resumo:")
    print(f"- Arquivo original: {arquivo_entrada}")
    print(f"- Fragmentos criados: {len(arquivos_criados)}")
    print(f"- Pasta de saída: {fragmentador.pasta_saida}")

if __name__ == "__main__":
    main() 