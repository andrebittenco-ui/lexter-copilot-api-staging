#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para processar o arquivo DOCX da parte 3
Converte para Markdown e cria fragmentos seguindo a estrutura existente
"""
import re
import os
import docx
from datetime import datetime
from pathlib import Path
from typing import List, Dict

class ProcessadorParte3:
    def __init__(self, arquivo_docx: str, pasta_saida: str = "legal/Analise INSS - BPC/fragmentos"):
        self.arquivo_docx = Path(arquivo_docx)
        self.pasta_saida = Path(pasta_saida)
        self.pasta_saida.mkdir(exist_ok=True)
        
    def converter_docx_para_markdown(self) -> str:
        """Converte arquivo DOCX para Markdown"""
        print(f"📖 Convertendo DOCX para Markdown: {self.arquivo_docx}")
        
        if not self.arquivo_docx.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {self.arquivo_docx}")
        
        # Lê o documento DOCX
        doc = docx.Document(self.arquivo_docx)
        
        # Converte para Markdown
        markdown_content = []
        markdown_content.append(f"# ACÓRDÃOS FORMATADOS - PARTE 3\n\n")
        markdown_content.append(f"**Arquivo original**: {self.arquivo_docx.name}\n")
        markdown_content.append(f"**Data de conversão**: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
        markdown_content.append("---\n\n")
        
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
                
            # Identifica títulos e formatação
            if paragraph.style.name.startswith('Heading'):
                level = int(paragraph.style.name[-1])
                markdown_content.append(f"{'#' * level} {text}\n\n")
            else:
                # Verifica se é negrito ou itálico
                formatted_text = text
                for run in paragraph.runs:
                    if run.bold:
                        formatted_text = f"**{formatted_text}**"
                    if run.italic:
                        formatted_text = f"*{formatted_text}*"
                
                markdown_content.append(f"{formatted_text}\n\n")
        
        return '\n'.join(markdown_content)
    
    def identificar_decisoes(self, conteudo: str) -> List[Dict]:
        """Identifica as decisões individuais no arquivo"""
        # Padrões para identificar início de decisões
        padroes_decisao = [
            r'Poder Judiciário.*?ACÓRDÃO',
            r'RECURSO CÍVEL.*?ACÓRDÃO',
            r'REMESSA NECESSÁRIA.*?ACÓRDÃO',
            r'APELAÇÃO CÍVEL.*?ACÓRDÃO',
            r'EMBARGOS DE DECLARAÇÃO.*?ACÓRDÃO',
            r'Poder Judiciário.*?VOTO',
            r'RECURSO CÍVEL.*?VOTO'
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
    
    def criar_fragmentos(self, decisoes: List[Dict], max_decisoes_por_fragmento: int = 5) -> List[Dict]:
        """Cria fragmentos seguindo a estrutura existente"""
        print(f"🔍 Identificadas {len(decisoes)} decisões")
        
        # Verifica fragmentos existentes para continuar numeração
        fragmentos_existentes = list(self.pasta_saida.glob("fragmento_*_decisoes.md"))
        if fragmentos_existentes:
            ultimo_numero = max([int(f.stem.split('_')[1]) for f in fragmentos_existentes])
            numero_inicial = ultimo_numero + 1
        else:
            numero_inicial = 1
        
        print(f"📁 Continuando numeração a partir do fragmento {numero_inicial}")
        
        # Cria fragmentos
        fragmentos_criados = []
        for i in range(0, len(decisoes), max_decisoes_por_fragmento):
            fragmento_numero = numero_inicial + (i // max_decisoes_por_fragmento)
            fragmento_decisoes = decisoes[i:i + max_decisoes_por_fragmento]
            
            # Nome do arquivo
            nome_arquivo = f"fragmento_{fragmento_numero:03d}_decisoes.md"
            caminho_arquivo = self.pasta_saida / nome_arquivo
            
            # Conteúdo do fragmento seguindo a estrutura existente
            conteudo_fragmento = f"# FRAGMENTO {fragmento_numero:03d} - DECISÕES JUDICIAIS BPC/LOAS\n\n"
            conteudo_fragmento += f"Este fragmento contém {len(fragmento_decisoes)} decisões.\n\n"
            conteudo_fragmento += "---\n\n"
            
            for decisao in fragmento_decisoes:
                conteudo_fragmento += f"## DECISÃO {decisao['numero']}\n\n"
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
        
        return fragmentos_criados
    
    def atualizar_indice(self, fragmentos_criados: List[Dict], total_decisoes: int):
        """Atualiza o índice de fragmentos"""
        indice_existente = self.pasta_saida / "INDICE_FRAGMENTOS.md"
        conteudo_existente = ""
        
        if indice_existente.exists():
            with open(indice_existente, 'r', encoding='utf-8') as f:
                conteudo_existente = f.read()
        
        # Adiciona informações dos novos fragmentos
        novo_conteudo = f"\n## 📄 FRAGMENTOS ADICIONADOS (PARTE 3)\n\n"
        novo_conteudo += f"**Arquivo fonte:** {self.arquivo_docx.name}\n"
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
    
    def processar_completo(self, max_decisoes_por_fragmento: int = 5):
        """Processa o arquivo completo: DOCX -> Markdown -> Fragmentos"""
        print("🚀 Iniciando processamento completo da parte 3...")
        
        # 1. Converte DOCX para Markdown
        markdown_content = self.converter_docx_para_markdown()
        
        # Salva arquivo Markdown intermediário
        arquivo_markdown = self.arquivo_docx.parent / f"{self.arquivo_docx.stem}.md"
        with open(arquivo_markdown, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        print(f"📄 Arquivo Markdown salvo: {arquivo_markdown}")
        
        # 2. Identifica decisões
        decisoes = self.identificar_decisoes(markdown_content)
        
        # 3. Cria fragmentos
        fragmentos = self.criar_fragmentos(decisoes, max_decisoes_por_fragmento)
        
        # 4. Atualiza índice
        self.atualizar_indice(fragmentos, len(decisoes))
        
        print(f"\n✅ Processamento concluído!")
        print(f"📁 Fragmentos criados: {len(fragmentos)}")
        print(f"📊 Total de decisões: {len(decisoes)}")
        print(f"📂 Pasta de saída: {self.pasta_saida}")
        
        return {
            'fragmentos': fragmentos,
            'decisoes': decisoes,
            'arquivo_markdown': arquivo_markdown
        }

def main():
    # Configuração
    arquivo_docx = "legal/Analise INSS - BPC/acordaos formatados parte 3.docx"
    pasta_saida = "legal/Analise INSS - BPC/fragmentos"
    
    # Cria processador
    processador = ProcessadorParte3(arquivo_docx, pasta_saida)
    
    # Processa arquivo completo
    resultado = processador.processar_completo(max_decisoes_por_fragmento=5)
    
    print(f"\n🎉 Processamento da parte 3 finalizado com sucesso!")

if __name__ == "__main__":
    main() 