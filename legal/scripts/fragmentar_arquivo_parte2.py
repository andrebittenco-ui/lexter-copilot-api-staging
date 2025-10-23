#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para fragmentar arquivo parte 2 de decisões judiciais
Integra com os fragmentos existentes da parte 1
"""
import re
import os
from pathlib import Path
from typing import List, Dict

class FragmentadorDecisoesParte2:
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
            r'Poder Judiciário.*?ACÓRDÃO',
            r'RECURSO CÍVEL.*?ACÓRDÃO',
            r'REMESSA NECESSÁRIA.*?ACÓRDÃO',
            r'APELAÇÃO CÍVEL.*?ACÓRDÃO',
            r'EMBARGOS DE DECLARAÇÃO.*?ACÓRDÃO'
        ]
        
        decisoes = []
        linhas = conteudo.split('\n')
        decisao_atual = ""
        numero_decisao = 0
        
        for i, linha in enumerate(linhas):
            # Verifica se é início de nova decisão
            eh_inicio_decisao = any(re.search(padrao, linha, re.IGNORECASE) for padrao in padroes_decisao)
            
            if eh_inicio_decisao and decisao_atual:
                # Salva decisão anterior
                if decisao_atual.strip():
                    numero_decisao += 1
                    decisoes.append({
                        'numero': numero_decisao,
                        'conteudo': decisao_atual.strip(),
                        'linha_inicio': i - len(decisao_atual.split('\n'))
                    })
                decisao_atual = linha
            else:
                decisao_atual += '\n' + linha
        
        # Adiciona última decisão
        if decisao_atual.strip():
            numero_decisao += 1
            decisoes.append({
                'numero': numero_decisao,
                'conteudo': decisao_atual.strip(),
                'linha_inicio': len(linhas) - len(decisao_atual.split('\n'))
            })
        
        return decisoes
    
    def fragmentar_arquivo(self, max_decisoes_por_fragmento: int = 5):
        """Fragmenta o arquivo em partes menores"""
        print(f"📖 Lendo arquivo: {self.arquivo_entrada}")
        
        with open(self.arquivo_entrada, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica decisões
        decisoes = self.identificar_decisoes(conteudo)
        print(f"🔍 Identificadas {len(decisoes)} decisões")
        
        # Verifica fragmentos existentes para continuar numeração
        fragmentos_existentes = list(self.pasta_saida.glob("fragmento_*_decisoes.md"))
        if fragmentos_existentes:
            ultimo_numero = max([int(f.stem.split('_')[1]) for f in fragmentos_existentes])
            numero_inicial = ultimo_numero + 1
        else:
            numero_inicial = 1
        
        # Cria fragmentos
        fragmentos_criados = []
        for i in range(0, len(decisoes), max_decisoes_por_fragmento):
            fragmento_numero = numero_inicial + (i // max_decisoes_por_fragmento)
            fragmento_decisoes = decisoes[i:i + max_decisoes_por_fragmento]
            
            # Nome do arquivo
            nome_arquivo = f"fragmento_{fragmento_numero:03d}_decisoes.md"
            caminho_arquivo = self.pasta_saida / nome_arquivo
            
            # Conteúdo do fragmento
            conteudo_fragmento = f"# Fragmento {fragmento_numero:03d} - Decisões BPC/LOAS\n\n"
            conteudo_fragmento += f"**Arquivo original:** {self.arquivo_entrada.name}\n"
            conteudo_fragmento += f"**Decisões:** {fragmento_decisoes[0]['numero']} a {fragmento_decisoes[-1]['numero']}\n"
            conteudo_fragmento += f"**Total de decisões neste fragmento:** {len(fragmento_decisoes)}\n\n"
            conteudo_fragmento += "---\n\n"
            
            for decisao in fragmento_decisoes:
                conteudo_fragmento += f"## Decisão {decisao['numero']}\n\n"
                conteudo_fragmento += decisao['conteudo'] + "\n\n"
                conteudo_fragmento += "---\n\n"
            
            # Salva fragmento
            with open(caminho_arquivo, 'w', encoding='utf-8') as f:
                f.write(conteudo_fragmento)
            
            fragmentos_criados.append({
                'arquivo': nome_arquivo,
                'decisoes': len(fragmento_decisoes),
                'tamanho': len(conteudo_fragmento)
            })
            
            print(f"✅ Criado: {nome_arquivo} ({len(fragmento_decisoes)} decisões)")
        
        # Cria índice atualizado
        self.criar_indice_atualizado(fragmentos_criados, len(decisoes))
        
        return fragmentos_criados
    
    def criar_indice_atualizado(self, fragmentos_criados: List[Dict], total_decisoes: int):
        """Cria índice atualizado incluindo novos fragmentos"""
        # Lê índice existente se houver
        indice_existente = self.pasta_saida / "INDICE_FRAGMENTOS.md"
        conteudo_existente = ""
        
        if indice_existente.exists():
            with open(indice_existente, 'r', encoding='utf-8') as f:
                conteudo_existente = f.read()
        
        # Adiciona informações dos novos fragmentos
        novo_conteudo = f"\n## 📄 FRAGMENTOS ADICIONADOS (PARTE 2)\n\n"
        novo_conteudo += f"**Arquivo fonte:** {self.arquivo_entrada.name}\n"
        novo_conteudo += f"**Total de decisões adicionadas:** {total_decisoes}\n"
        novo_conteudo += f"**Fragmentos criados:** {len(fragmentos_criados)}\n\n"
        
        novo_conteudo += "| Fragmento | Arquivo | Decisões | Tamanho |\n"
        novo_conteudo += "|-----------|---------|----------|---------|\n"
        
        for fragmento in fragmentos_criados:
            tamanho_kb = fragmento['tamanho'] / 1024
            novo_conteudo += f"| {fragmento['arquivo'].split('_')[1]} | {fragmento['arquivo']} | {fragmento['decisoes']} | {tamanho_kb:.0f}KB |\n"
        
        # Salva índice atualizado
        with open(indice_existente, 'a', encoding='utf-8') as f:
            f.write(novo_conteudo)
        
        print(f"📋 Índice atualizado: {indice_existente}")

def main():
    # Configuração
    arquivo_entrada = "legal/Analise INSS - BPC/acordaos formatados parte 2.md"
    pasta_saida = "legal/Analise INSS - BPC/fragmentos"
    
    # Cria fragmentador
    fragmentador = FragmentadorDecisoesParte2(arquivo_entrada, pasta_saida)
    
    # Fragmenta arquivo
    print("🔧 Iniciando fragmentação da parte 2...")
    fragmentos = fragmentador.fragmentar_arquivo(max_decisoes_por_fragmento=5)
    
    print(f"\n✅ Fragmentação concluída!")
    print(f"📁 Fragmentos criados: {len(fragmentos)}")
    print(f"📂 Pasta de saída: {pasta_saida}")

if __name__ == "__main__":
    main() 