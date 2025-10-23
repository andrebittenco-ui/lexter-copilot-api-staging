#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para adicionar o item "Patologia Identificada" nos sumários executivos dos fragmentos
"""

import os
import re
import glob
from collections import Counter

class AdicionadorPatologiaSumarios:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Parâmetros de classificação de patologias
        self.patologias_comuns = {
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista'],
            'cegueira': ['cegueira', 'deficiência visual'],
            'depressão': ['depressão', 'transtorno depressivo'],
            'epilepsia': ['epilepsia', 'convulsão'],
            'diabetes': ['diabetes', 'diabético'],
            'paralisia': ['paralisia', 'paralisado'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'hiv': ['hiv', 'aids', 'síndrome da imunodeficiência'],
            'amputação': ['amputação', 'amputado'],
            'deficiência física': ['deficiência física', 'deficiência motora'],
            'deficiência mental': ['deficiência mental', 'retardo mental', 'deficiência intelectual'],
            'deficiência auditiva': ['deficiência auditiva', 'surdez', 'surdo'],
            'esclerose múltipla': ['esclerose múltipla'],
            'parkinson': ['parkinson', 'doença de parkinson'],
            'alzheimer': ['alzheimer', 'doença de alzheimer'],
            'esquizofrenia': ['esquizofrenia', 'esquizofrênico'],
            'bipolar': ['bipolar', 'transtorno bipolar'],
            'ansiedade': ['ansiedade', 'transtorno de ansiedade'],
            'transtorno obsessivo': ['transtorno obsessivo', 'toc'],
            'síndrome de down': ['síndrome de down', 'down'],
            'paralisia cerebral': ['paralisia cerebral', 'pc'],
            'espondilite': ['espondilite', 'espondilose'],
            'artrite': ['artrite', 'artrose'],
            'lúpus': ['lúpus', 'lupus'],
            'fibromialgia': ['fibromialgia'],
            'osteoporose': ['osteoporose'],
            'osteomielite': ['osteomielite'],
            'hérnia': ['hérnia'],
            'escoliose': ['escoliose'],
            'lordose': ['lordose'],
            'cifose': ['cifose']
        }
    
    def extrair_patologias(self, conteudo):
        """Extrai patologias do texto"""
        patologias_encontradas = []
        conteudo_lower = conteudo.lower()
        
        for patologia, variantes in self.patologias_comuns.items():
            for variante in variantes:
                if variante.lower() in conteudo_lower:
                    patologias_encontradas.append(patologia)
                    break
        
        return patologias_encontradas
    
    def extrair_tipo_beneficio(self, conteudo):
        """Extrai tipo de benefício do texto"""
        conteudo_lower = conteudo.lower()
        
        if 'idoso' in conteudo_lower or '65 anos' in conteudo_lower:
            return 'BPC por Idoso'
        elif 'deficiência' in conteudo_lower or 'deficiente' in conteudo_lower:
            return 'BPC por Deficiência'
        else:
            return 'Não identificado'
    
    def adicionar_patologia_sumario(self, conteudo):
        """Adiciona o item de patologia identificada nos sumários executivos"""
        # Dividir o conteúdo em decisões baseado nos sumários executivos
        partes = re.split(r'(### 📋 SUMÁRIO EXECUTIVO)', conteudo)
        
        novo_conteudo = ""
        
        for i, parte in enumerate(partes):
            if parte.strip() == "### 📋 SUMÁRIO EXECUTIVO":
                novo_conteudo += parte
                continue
            
            if i > 0 and partes[i-1].strip() == "### 📋 SUMÁRIO EXECUTIVO":
                # Esta é a parte do sumário executivo
                # Verificar se já tem o item de patologia
                if "- **Patologia Identificada:**" not in parte:
                    # Extrair patologias do texto completo da decisão
                    # Pegar o texto da decisão completa (antes e depois do sumário)
                    texto_decisao = ""
                    if i < len(partes) - 1:
                        texto_decisao = partes[i+1] if i+1 < len(partes) else ""
                    
                    patologias = self.extrair_patologias(parte + texto_decisao)
                    tipo_beneficio = self.extrair_tipo_beneficio(parte + texto_decisao)
                    
                    # Adicionar o item de patologia antes do último item do sumário
                    linhas = parte.split('\n')
                    novo_sumario = []
                    
                    for linha in linhas:
                        novo_sumario.append(linha)
                        # Adicionar após o item "Tipo de Benefício" se existir
                        if "- **Tipo de Benefício:**" in linha:
                            if patologias:
                                patologias_texto = ", ".join(patologias)
                                novo_sumario.append(f"- **Patologia Identificada:** {patologias_texto}")
                            else:
                                novo_sumario.append("- **Patologia Identificada:** Não identificada")
                    
                    novo_conteudo += '\n'.join(novo_sumario)
                else:
                    novo_conteudo += parte
            else:
                novo_conteudo += parte
        
        return novo_conteudo
    
    def processar_fragmentos(self):
        """Processa todos os fragmentos adicionando o item de patologia"""
        arquivos_fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md'))
        
        for arquivo in sorted(arquivos_fragmentos):
            print(f"Processando: {os.path.basename(arquivo)}")
            
            with open(arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Adicionar patologia nos sumários
            novo_conteudo = self.adicionar_patologia_sumario(conteudo)
            
            # Salvar arquivo atualizado
            with open(arquivo, 'w', encoding='utf-8') as f:
                f.write(novo_conteudo)
            
            print(f"  - Item de patologia adicionado em {os.path.basename(arquivo)}")
    
    def gerar_relatorio_atualizacao(self):
        """Gera relatório da atualização"""
        relatorio = """# RELATÓRIO DE ATUALIZAÇÃO - ADIÇÃO DE PATOLOGIA NOS SUMÁRIOS

**Data:** 07/08/2025
**Objetivo:** Adicionar item "Patologia Identificada" nos sumários executivos

## 📋 ATUALIZAÇÕES REALIZADAS

### **Novo Item Adicionado:**
- **Patologia Identificada:** Identifica as patologias encontradas na decisão

### **Localização:**
- Adicionado após o item "Tipo de Benefício" nos sumários executivos
- Formato: "- **Patologia Identificada:** [lista de patologias]"

### **Patologias Identificadas:**
"""
        
        for patologia, variantes in self.patologias_comuns.items():
            relatorio += f"- **{patologia.title()}:** {', '.join(variantes)}\n"
        
        relatorio += """
## 🔧 METODOLOGIA

### **Processo de Identificação:**
1. Análise do texto completo da decisão
2. Busca por palavras-chave médicas
3. Classificação baseada em vocabulário específico
4. Adição automática nos sumários executivos

### **Patologias Cobertas:**
- Deficiências físicas, mentais e sensoriais
- Doenças neurológicas e psiquiátricas
- Condições ortopédicas e reumatológicas
- Síndromes genéticas e congênitas

---
**Atualização concluída com sucesso.**
"""
        
        return relatorio

def main():
    diretorio_fragmentos = '../fragmentos'
    adicionador = AdicionadorPatologiaSumarios(diretorio_fragmentos)
    
    print("Iniciando adição de patologia nos sumários executivos...")
    adicionador.processar_fragmentos()
    
    # Gerar relatório
    relatorio = adicionador.gerar_relatorio_atualizacao()
    
    with open('../RELATORIO_ATUALIZACAO_PATOLOGIA.md', 'w', encoding='utf-8') as f:
        f.write(relatorio)
    
    print("Atualização concluída!")
    print("Relatório gerado: RELATORIO_ATUALIZACAO_PATOLOGIA.md")

if __name__ == "__main__":
    main() 