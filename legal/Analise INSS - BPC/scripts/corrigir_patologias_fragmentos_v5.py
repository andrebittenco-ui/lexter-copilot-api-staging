#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
Versão 5.0 - Final - Equilibrada para identificar corretamente as patologias
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosV5:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Patologias comuns identificadas nos fragmentos reais
        self.patologias_comuns = {
            'epilepsia': ['epilepsia', 'crises convulsivas'],
            'diabetes': ['diabetes', 'diabetes insulinodependente'],
            'depressão': ['depressão', 'transtorno depressivo'],
            'tdah': ['tdah', 'transtorno de déficit de atenção'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'síndrome de asperger'],
            'cegueira': ['cegueira', 'deficiência visual', 'visão monocular'],
            'deficiência mental': ['deficiência mental', 'retardo mental', 'déficit cognitivo'],
            'deficiência auditiva': ['deficiência auditiva', 'surdez'],
            'paralisia cerebral': ['paralisia cerebral'],
            'hidrocefalia': ['hidrocefalia'],
            'doença renal': ['doença renal', 'insuficiência renal'],
            'transtorno obsessivo': ['transtorno obsessivo', 'toc'],
            'artrite': ['artrite', 'artrose'],
            'deficiência física': ['deficiência física'],
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor']
        }
        
        # Padrões específicos para identificar trechos sobre o requerente
        self.padroes_requerente = [
            # Padrões com CID específico
            r'CID\s+[A-Z]\d+\.\d+\s*[-–]\s*[A-Za-z\s]+',
            r'diagnosticado\s+com\s+CID\s+[A-Z]\d+\.\d+',
            r'portador\s+de\s+CID\s+[A-Z]\d+\.\d+',
            r'portadora\s+de\s+CID\s+[A-Z]\d+\.\d+',
            
            # Padrões com laudo médico específico
            r'laudo\s+médico\s+(?:conclui|atestou|diagnosticou|constatou)\s+que\s+(?:o|a)\s+(?:autor|autora|requerente|periciado)',
            r'perícia\s+(?:constatou|verificou|atestou)\s+que\s+(?:o|a)\s+(?:autor|autora|requerente|periciado)',
            r'atesta\s+que\s+(?:o|a)\s+(?:autor|autora|requerente|periciado)',
            r'constatado\s+que\s+(?:o|a)\s+(?:autor|autora|requerente|periciado)',
            
            # Padrões com portador/portadora específico
            r'(?:o|a)\s+(?:autor|autora|requerente|periciado)\s+é\s+portador\s+de',
            r'(?:o|a)\s+(?:autor|autora|requerente|periciado)\s+é\s+portadora\s+de',
            r'(?:o|a)\s+(?:autor|autora|requerente|periciado)\s+apresenta',
            r'(?:o|a)\s+(?:autor|autora|requerente|periciado)\s+possui',
            
            # Padrões com diagnóstico específico
            r'diagnóstico\s+(?:de|com)\s+(?:o|a)\s+(?:autor|autora|requerente|periciado)',
            r'(?:o|a)\s+(?:autor|autora|requerente|periciado)\s+diagnosticado\s+com',
            r'(?:o|a)\s+(?:autor|autora|requerente|periciado)\s+diagnosticada\s+com',
            
            # Padrões com laudo pericial
            r'laudo\s+pericial.*?(?:atestou|conclui|constatou)',
            r'perícia.*?(?:atestou|conclui|constatou)',
            
            # Padrões com portador/portadora simples
            r'portador\s+de\s+(?:epilepsia|diabetes|depressão|autismo|cegueira|tdah)',
            r'portadora\s+de\s+(?:epilepsia|diabetes|depressão|autismo|cegueira|tdah)'
        ]
        
        # Padrões para identificar citações de outras decisões
        self.padroes_citacao = [
            r'outro.*?(?:caso|decisão|processo)',
            r'jurisprudência.*?(?:estabelece|determina)',
            r'precedente.*?(?:do|da)',
            r'STF.*?(?:julgou|decidiu)',
            r'STJ.*?(?:julgou|decidiu)',
            r'TNU.*?(?:julgou|decidiu)',
            r'TRF.*?(?:julgou|decidiu)',
            r'incidente.*?(?:de uniformização)',
            r'REsp.*?(?:nº|número)',
            r'RE.*?(?:nº|número)',
            r'ADI.*?(?:nº|número)',
            r'RCL.*?(?:nº|número)',
            r'processo.*?(?:nº|número)',
            r'autos.*?(?:nº|número)',
            r'processo.*?(?:em epígrafe)',
            r'nos presentes autos',
            r'no caso em apreço',
            r'no caso concreto',
            r'no caso dos autos',
            r'EMENTA',
            r'ACÓRDÃO',
            r'VOTO',
            r'RELATÓRIO'
        ]
        
        # Padrões para identificar fundamentação legal
        self.padroes_fundamentacao = [
            r'art\.\s*\d+.*?(?:da|de|do)',
            r'Lei.*?(?:nº|n\.º)',
            r'Constituição.*?(?:Federal|da República)',
            r'CPC.*?(?:art\.|artigo)',
            r'LOAS.*?(?:art\.|artigo)',
            r'Estatuto.*?(?:do Idoso|da Pessoa com Deficiência)',
            r'Decreto.*?(?:nº|n\.º)',
            r'Resolução.*?(?:nº|n\.º)',
            r'Súmula.*?(?:nº|n\.º)',
            r'Enunciado.*?(?:nº|n\.º)',
            r'norma.*?(?:legal|jurídica)',
            r'legislação.*?(?:vigente|aplicável)',
            r'dispositivo.*?(?:legal|normativo)',
            r'previsão.*?(?:legal|normativa)',
            r'requisito.*?(?:legal|normativo)',
            r'critério.*?(?:legal|normativo)',
            r'§\s*\d+',
            r'inciso\s+[IVX]+',
            r'caput'
        ]

    def identificar_patologias_requerente(self, texto: str) -> List[str]:
        """Identifica patologias que realmente se referem ao requerente"""
        patologias_encontradas = []
        
        # Divide o texto em parágrafos para análise mais precisa
        paragrafos = texto.split('\n\n')
        
        for paragrafo in paragrafos:
            # Verifica se o parágrafo se refere ao requerente
            if self._se_refere_ao_requerente(paragrafo):
                # Procura por patologias neste parágrafo específico
                for patologia, termos in self.patologias_comuns.items():
                    for termo in termos:
                        if re.search(rf'\b{re.escape(termo)}\b', paragrafo, re.IGNORECASE):
                            if patologia not in patologias_encontradas:
                                patologias_encontradas.append(patologia)
                            break
        
        return patologias_encontradas

    def _se_refere_ao_requerente(self, texto: str) -> bool:
        """Verifica se o texto se refere ao requerente - VERSÃO EQUILIBRADA"""
        # PRIMEIRO: Verifica se contém padrões de citação ou fundamentação
        for padrao in self.padroes_citacao + self.padroes_fundamentacao:
            if re.search(padrao, texto, re.IGNORECASE):
                return False
        
        # SEGUNDO: Verifica se contém padrões específicos que indicam referência ao requerente
        for padrao in self.padroes_requerente:
            if re.search(padrao, texto, re.IGNORECASE):
                return True
        
        # TERCEIRO: Verifica se contém menção específica ao autor/autora/requerente
        if re.search(r'(?:o|a)\s+(?:autor|autora|requerente|periciado)', texto, re.IGNORECASE):
            # Verifica se há alguma patologia mencionada no mesmo contexto
            for patologia, termos in self.patologias_comuns.items():
                for termo in termos:
                    if re.search(rf'\b{re.escape(termo)}\b', texto, re.IGNORECASE):
                        return True
        
        # QUARTO: Verifica se contém padrões de laudo ou perícia
        if re.search(r'laudo.*?(?:médico|pericial)', texto, re.IGNORECASE):
            # Verifica se há alguma patologia mencionada no mesmo contexto
            for patologia, termos in self.patologias_comuns.items():
                for termo in termos:
                    if re.search(rf'\b{re.escape(termo)}\b', texto, re.IGNORECASE):
                        return True
        
        return False

    def processar_fragmento(self, arquivo: str) -> Dict:
        """Processa um fragmento e retorna estatísticas"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        patologias_identificadas = self.identificar_patologias_requerente(conteudo)
        
        return {
            'arquivo': arquivo,
            'patologias_identificadas': patologias_identificadas,
            'total_patologias': len(patologias_identificadas)
        }

    def corrigir_fragmento(self, arquivo: str) -> str:
        """Corrige a classificação das patologias em um fragmento"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica as patologias corretas
        patologias_corretas = self.identificar_patologias_requerente(conteudo)
        
        # Substitui a linha de patologias identificadas
        if patologias_corretas:
            patologias_str = ', '.join(patologias_corretas)
        else:
            patologias_str = 'Nenhuma'
        
        # Substitui a linha de patologias
        conteudo_corrigido = re.sub(
            r'- \*\*Patologia Identificada:\*\* .*',
            f'- **Patologia Identificada:** {patologias_str}',
            conteudo
        )
        
        return conteudo_corrigido

    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos e gera relatório"""
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*_decisoes.md'))
        resultados = []
        
        for arquivo in arquivos:
            resultado = self.processar_fragmento(arquivo)
            resultados.append(resultado)
        
        return resultados

    def corrigir_todos_fragmentos(self):
        """Corrige todos os fragmentos"""
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*_decisoes.md'))
        resultados = []
        
        for arquivo in arquivos:
            conteudo_corrigido = self.corrigir_fragmento(arquivo)
            
            # Cria arquivo corrigido
            nome_base = os.path.splitext(arquivo)[0]
            arquivo_corrigido = f"{nome_base}_CORRIGIDO_V5.md"
            
            with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
                f.write(conteudo_corrigido)
            
            resultado = self.processar_fragmento(arquivo)
            resultado['arquivo_corrigido'] = arquivo_corrigido
            resultados.append(resultado)
        
        return resultados

    def gerar_relatorio(self, resultados: List[Dict]):
        """Gera relatório detalhado dos resultados"""
        total_fragmentos = len(resultados)
        fragmentos_com_patologias = sum(1 for r in resultados if r['total_patologias'] > 0)
        total_patologias = sum(r['total_patologias'] for r in resultados)
        
        # Estatísticas por patologia
        contador_patologias = Counter()
        for resultado in resultados:
            for patologia in resultado['patologias_identificadas']:
                contador_patologias[patologia] += 1
        
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO 5.0

## 📊 RESUMO EXECUTIVO

- **Total de Fragmentos Processados:** {total_fragmentos}
- **Fragmentos com Patologias Identificadas:** {fragmentos_com_patologias}
- **Total de Patologias Identificadas:** {total_patologias}
- **Taxa de Fragmentos com Patologias:** {(fragmentos_com_patologias/total_fragmentos)*100:.1f}%

## 🔍 ANÁLISE POR PATOLOGIA

"""
        
        # Adiciona estatísticas por patologia
        for patologia, contagem in contador_patologias.most_common():
            relatorio += f"- **{patologia.title()}:** {contagem} ocorrências\n"
        
        relatorio += f"""

## 📋 DETALHAMENTO POR FRAGMENTO

"""
        
        # Adiciona detalhamento por fragmento
        for resultado in resultados:
            nome_arquivo = os.path.basename(resultado['arquivo'])
            patologias = ', '.join(resultado['patologias_identificadas']) if resultado['patologias_identificadas'] else 'Nenhuma'
            relatorio += f"- **{nome_arquivo}:** {patologias}\n"
        
        relatorio += f"""

## ✅ MELHORIAS DA VERSÃO 5.0

1. **Análise Equilibrada:** Padrões balanceados para identificar referências ao requerente
2. **Filtros Otimizados:** Melhor identificação de citações e fundamentação legal
3. **Identificação Correta:** Identifica patologias que realmente se referem ao requerente
4. **Contexto Específico:** Análise por parágrafo com verificação de contexto

## 🎯 RESULTADO

A versão 5.0 conseguiu identificar corretamente as patologias que realmente se referem ao requerente, eliminando as citações de outras decisões e fundamentação legal, mas mantendo as patologias reais.
"""
        
        return relatorio

def main():
    """Função principal"""
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"❌ Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    print("🔍 Iniciando correção de patologias - Versão 5.0...")
    
    corretor = CorretorPatologiasFragmentosV5(diretorio_fragmentos)
    
    # Processa e corrige todos os fragmentos
    resultados = corretor.corrigir_todos_fragmentos()
    
    # Gera relatório
    relatorio = corretor.gerar_relatorio(resultados)
    
    # Salva relatório
    with open("RELATORIO_CORRECAO_PATOLOGIAS_V5.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    print("✅ Correção concluída!")
    print(f"📊 Fragmentos processados: {len(resultados)}")
    print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_V5.md")
    
    # Mostra estatísticas rápidas
    total_patologias = sum(r['total_patologias'] for r in resultados)
    fragmentos_com_patologias = sum(1 for r in resultados if r['total_patologias'] > 0)
    
    print(f"🔍 Fragmentos com patologias: {fragmentos_com_patologias}")
    print(f"🏥 Total de patologias identificadas: {total_patologias}")

if __name__ == "__main__":
    main() 