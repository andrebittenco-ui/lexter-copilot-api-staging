#!/usr/bin/env python3
"""
Script simples para converter DOCX para Markdown
Uso: python convert_docx.py arquivo.docx
"""

import sys
import docx
import re
from pathlib import Path

def convert_docx_to_md(docx_path):
    """Converte DOCX para Markdown"""
    
    # Carrega o documento
    doc = docx.Document(docx_path)
    
    # Inicializa o conteúdo
    md_content = []
    md_content.append("# DECISÕES JUDICIAIS BPC/LOAS\n\n")
    
    # Processa cada parágrafo
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            # Detecta cabeçalhos
            if re.match(r'^PODER JUDICIÁRIO', text, re.IGNORECASE):
                md_content.append(f"## {text}\n\n")
            elif re.match(r'^RECURSO|^APELAÇÃO|^REMESSA|^ACÓRDÃO', text, re.IGNORECASE):
                md_content.append(f"### {text}\n\n")
            elif re.match(r'^RELATOR|^VOTO|^RELATÓRIO', text, re.IGNORECASE):
                md_content.append(f"#### {text}\n\n")
            elif len(text) < 100 and text.isupper():
                md_content.append(f"### {text}\n\n")
            else:
                md_content.append(f"{text}\n\n")
    
    # Salva o arquivo
    output_path = docx_path.replace('.docx', '.md')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(''.join(md_content))
    
    print(f"✅ Convertido: {output_path}")
    return output_path

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python convert_docx.py arquivo.docx")
        sys.exit(1)
    
    docx_file = sys.argv[1]
    convert_docx_to_md(docx_file) 