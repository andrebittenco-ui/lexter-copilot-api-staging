#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para converter arquivos DOCX para Markdown
Facilita a análise de documentos jurídicos
"""

import docx
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class DocxToMarkdownConverter:
    def __init__(self):
        self.heading_patterns = {
            'heading_1': r'^[A-Z\s]+$',  # Títulos em maiúsculas
            'heading_2': r'^[A-Z][a-z\s]+$',  # Títulos com primeira maiúscula
            'processo': r'RECURSO|APELAÇÃO|REMESSA|ACÓRDÃO|VOTO|RELATÓRIO',
            'numero_processo': r'\d{4,}-\d{2}\.\d{4}\.\d{2}\.\d{2}\.\d{2}',
        }
    
    def detect_heading_level(self, text: str) -> int:
        """Detecta o nível do cabeçalho baseado no texto"""
        text_clean = text.strip()
        
        # Padrões específicos para decisões judiciais
        if re.search(r'^PODER JUDICIÁRIO', text_clean, re.IGNORECASE):
            return 1
        elif re.search(r'^RECURSO|^APELAÇÃO|^REMESSA|^ACÓRDÃO', text_clean, re.IGNORECASE):
            return 2
        elif re.search(r'^RELATOR|^VOTO|^RELATÓRIO', text_clean, re.IGNORECASE):
            return 3
        elif re.search(r'^EMENDA|^EMENTA', text_clean, re.IGNORECASE):
            return 4
        elif len(text_clean) < 100 and text_clean.isupper():
            return 2
        elif len(text_clean) < 80 and text_clean[0].isupper():
            return 3
        
        return 0
    
    def format_text(self, text: str) -> str:
        """Formata o texto para Markdown"""
        if not text.strip():
            return ""
        
        # Remove espaços extras
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Detecta se é um cabeçalho
        heading_level = self.detect_heading_level(text)
        
        if heading_level > 0:
            return f"{'#' * heading_level} {text}\n"
        
        # Formata listas
        if re.match(r'^\d+\.', text):
            return f"1. {text[text.find('.')+1:].strip()}\n"
        elif re.match(r'^[•\-*]', text):
            return f"- {text[1:].strip()}\n"
        
        # Formata citações
        if text.startswith('"') and text.endswith('"'):
            return f"> {text}\n"
        
        # Formata negrito (texto entre asteriscos)
        text = re.sub(r'\*\*(.*?)\*\*', r'**\1**', text)
        
        # Formata itálico (texto entre underscores)
        text = re.sub(r'_(.*?)_', r'*\1*', text)
        
        return f"{text}\n\n"
    
    def extract_tables(self, doc) -> List[str]:
        """Extrai tabelas do documento"""
        tables_md = []
        
        for table in doc.tables:
            table_md = []
            for i, row in enumerate(table.rows):
                row_data = []
                for cell in row.cells:
                    row_data.append(cell.text.strip())
                
                if i == 0:  # Cabeçalho
                    table_md.append(f"| {' | '.join(row_data)} |")
                    table_md.append(f"| {' | '.join(['---'] * len(row_data))} |")
                else:
                    table_md.append(f"| {' | '.join(row_data)} |")
            
            tables_md.append('\n'.join(table_md))
        
        return tables_md
    
    def convert_docx_to_markdown(self, docx_path: str, output_path: str = None) -> str:
        """Converte arquivo DOCX para Markdown"""
        
        if not os.path.exists(docx_path):
            raise FileNotFoundError(f"Arquivo não encontrado: {docx_path}")
        
        # Carrega o documento
        doc = docx.Document(docx_path)
        
        # Inicializa o conteúdo Markdown
        markdown_content = []
        
        # Adiciona cabeçalho do documento
        markdown_content.append("# ANÁLISE INSS - BPC - DECISÕES JUDICIAIS\n")
        markdown_content.append(f"**Arquivo original**: {os.path.basename(docx_path)}\n")
        markdown_content.append(f"**Data de conversão**: {docx_path}\n\n")
        
        # Processa parágrafos
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                formatted_text = self.format_text(text)
                markdown_content.append(formatted_text)
        
        # Processa tabelas
        tables = self.extract_tables(doc)
        for table in tables:
            markdown_content.append(table)
            markdown_content.append("\n")
        
        # Junta todo o conteúdo
        final_content = ''.join(markdown_content)
        
        # Define caminho de saída
        if output_path is None:
            output_path = docx_path.replace('.docx', '.md')
        
        # Salva o arquivo
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_content)
        
        print(f"✓ Arquivo convertido: {output_path}")
        return output_path
    
    def analyze_decisions(self, markdown_content: str) -> Dict[str, Any]:
        """Analisa o conteúdo para identificar decisões"""
        decisions = []
        
        # Padrões para identificar decisões
        patterns = [
            r'RECURSO CÍVEL.*?Nº\s*([^\s]+)',
            r'APELAÇÃO CÍVEL.*?Nº\s*([^\s]+)',
            r'REMESSA NECESSÁRIA.*?Nº\s*([^\s]+)',
            r'ACÓRDÃO.*?Nº\s*([^\s]+)',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, markdown_content, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                decisions.append({
                    'numero': match.group(1),
                    'tipo': pattern.split()[0],
                    'posicao': match.start()
                })
        
        return {
            'total_decisoes': len(decisions),
            'decisoes': decisions
        }

def main():
    """Função principal"""
    print("🔧 CONVERSOR DOCX PARA MARKDOWN")
    print("=" * 40)
    
    converter = DocxToMarkdownConverter()
    
    # Exemplo de uso
    docx_file = input("Digite o caminho do arquivo DOCX: ").strip()
    
    if not docx_file:
        print("❌ Caminho do arquivo não fornecido")
        return
    
    try:
        # Converte o arquivo
        output_file = converter.convert_docx_to_markdown(docx_file)
        
        # Lê o conteúdo convertido
        with open(output_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Analisa as decisões
        analysis = converter.analyze_decisions(content)
        
        print(f"\n📊 ANÁLISE:")
        print(f"Total de decisões encontradas: {analysis['total_decisoes']}")
        
        if analysis['decisoes']:
            print("\n📋 DECISÕES IDENTIFICADAS:")
            for i, decision in enumerate(analysis['decisoes'], 1):
                print(f"{i}. {decision['tipo']} - {decision['numero']}")
        
        print(f"\n✅ Conversão concluída!")
        print(f"Arquivo salvo em: {output_file}")
        
    except Exception as e:
        print(f"❌ Erro na conversão: {e}")

if __name__ == "__main__":
    main() 