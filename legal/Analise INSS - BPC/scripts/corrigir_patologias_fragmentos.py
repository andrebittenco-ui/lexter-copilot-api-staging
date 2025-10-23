#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentos:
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
            'cifose': ['cifose'],
            'osteocondrite': ['osteocondrite']
        }
        
        # Palavras que indicam citação de outras decisões
        self.palavras_citacao = [
            'acórdão', 'decisão', 'sentença', 'julgamento', 'precedente',
            'jurisprudência', 'entendimento', 'posicionamento', 'orientação',
            'súmula', 'tema', 'ementa', 'relator', 'ministro', 'desembargador',
            'processo', 'autos', 'recurso', 'apelação', 'agravo'
        ]
        
        # Palavras que indicam contexto do requerente
        self.palavras_requerente = [
            'requerente', 'autora', 'autor', 'parte autora', 'beneficiário',
            'beneficiária', 'requerimento', 'pedido', 'laudo médico',
            'perícia médica', 'diagnóstico', 'tratamento', 'medicamento',
            'acompanhamento', 'consultas', 'exames', 'sintomas'
        ]
        
        self.estatisticas = {
            'total_fragmentos': 0,
            'fragmentos_corrigidos': 0,
            'patologias_corrigidas': 0
        }
    
    def identificar_contexto_requerente(self, texto: str) -> List[Tuple[str, int, str]]:
        """
        Identifica trechos que se referem ao requerente vs citações de outras decisões
        """
        contexto_requerente = []
        
        # Dividir o texto em parágrafos
        paragrafos = texto.split('\n\n')
        
        for i, paragrafo in enumerate(paragrafos):
            paragrafo_lower = paragrafo.lower()
            
            # Verificar se é contexto do requerente
            tem_palavras_requerente = any(palavra in paragrafo_lower for palavra in self.palavras_requerente)
            tem_palavras_citacao = any(palavra in paragrafo_lower for palavra in self.palavras_citacao)
            
            if tem_palavras_requerente and not tem_palavras_citacao:
                contexto_requerente.append((paragrafo, i, 'requerente'))
            elif tem_palavras_citacao:
                contexto_requerente.append((paragrafo, i, 'citacao'))
            else:
                # Análise mais detalhada
                if self._analisar_contexto_detalhado(paragrafo):
                    contexto_requerente.append((paragrafo, i, 'requerente'))
                else:
                    contexto_requerente.append((paragrafo, i, 'citacao'))
        
        return contexto_requerente
    
    def _analisar_contexto_detalhado(self, paragrafo: str) -> bool:
        """
        Análise mais detalhada para determinar se o parágrafo se refere ao requerente
        """
        paragrafo_lower = paragrafo.lower()
        
        # Indicadores de contexto do requerente
        indicadores_requerente = [
            'laudo médico', 'perícia médica', 'diagnóstico', 'tratamento',
            'medicamento', 'acompanhamento', 'consultas', 'exames',
            'sintomas', 'queixa', 'histórico médico', 'evolução',
            'prescrição', 'receita', 'atendimento médico'
        ]
        
        # Indicadores de citação
        indicadores_citacao = [
            'acórdão', 'decisão', 'sentença', 'julgamento', 'precedente',
            'jurisprudência', 'entendimento', 'posicionamento', 'orientação',
            'súmula', 'tema', 'ementa', 'relator', 'ministro', 'desembargador',
            'processo', 'autos', 'recurso', 'apelação', 'agravo',
            'tribunal', 'turma', 'seção', 'vara'
        ]
        
        score_requerente = sum(1 for indicador in indicadores_requerente if indicador in paragrafo_lower)
        score_citacao = sum(1 for indicador in indicadores_citacao if indicador in paragrafo_lower)
        
        return score_requerente > score_citacao
    
    def extrair_patologias_requerente(self, texto: str) -> Set[str]:
        """
        Extrai apenas as patologias que se referem ao requerente
        """
        contexto_requerente = self.identificar_contexto_requerente(texto)
        patologias_requerente = set()
        
        for paragrafo, posicao, contexto in contexto_requerente:
            if contexto == 'requerente':
                paragrafo_lower = paragrafo.lower()
                
                for patologia, variantes in self.patologias_comuns.items():
                    for variante in variantes:
                        if variante in paragrafo_lower:
                            patologias_requerente.add(patologia)
                            break
        
        return patologias_requerente
    
    def corrigir_sumario_executivo(self, conteudo: str) -> str:
        """
        Corrige o sumário executivo com as patologias corretas do requerente
        """
        # Extrair patologias do requerente
        patologias_requerente = self.extrair_patologias_requerente(conteudo)
        
        # Encontrar e corrigir a linha "Patologia Identificada:"
        linhas = conteudo.split('\n')
        linhas_corrigidas = []
        
        for linha in linhas:
            if linha.strip().startswith('- **Patologia Identificada:**'):
                patologias_str = ', '.join(sorted(patologias_requerente)) if patologias_requerente else 'Nenhuma'
                linha_corrigida = f'- **Patologia Identificada:** {patologias_str}'
                linhas_corrigidas.append(linha_corrigida)
            else:
                linhas_corrigidas.append(linha)
        
        return '\n'.join(linhas_corrigidas)
    
    def corrigir_fragmento(self, arquivo: str) -> Dict:
        """
        Corrige um fragmento específico
        """
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Extrair patologias do requerente
        patologias_requerente = self.extrair_patologias_requerente(conteudo)
        
        # Contar todas as patologias (método antigo)
        patologias_todas = set()
        conteudo_lower = conteudo.lower()
        
        for patologia, variantes in self.patologias_comuns.items():
            for variante in variantes:
                if variante in conteudo_lower:
                    patologias_todas.add(patologia)
                    break
        
        # Corrigir o conteúdo
        conteudo_corrigido = self.corrigir_sumario_executivo(conteudo)
        
        # Salvar arquivo corrigido
        nome_arquivo_corrigido = arquivo.replace('.md', '_CORRIGIDO.md')
        with open(nome_arquivo_corrigido, 'w', encoding='utf-8') as f:
            f.write(conteudo_corrigido)
        
        diferenca = patologias_todas - patologias_requerente
        
        return {
            'arquivo': os.path.basename(arquivo),
            'arquivo_corrigido': os.path.basename(nome_arquivo_corrigido),
            'patologias_requerente': list(patologias_requerente),
            'patologias_todas': list(patologias_todas),
            'patologias_removidas': list(diferenca),
            'total_requerente': len(patologias_requerente),
            'total_todas': len(patologias_todas),
            'correcoes': len(diferenca)
        }
    
    def processar_todos_fragmentos(self):
        """
        Processa todos os fragmentos e corrige as patologias
        """
        arquivos_fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md'))
        resultados = []
        
        for arquivo in sorted(arquivos_fragmentos):
            resultado = self.corrigir_fragmento(arquivo)
            resultados.append(resultado)
            
            # Atualizar estatísticas
            self.estatisticas['total_fragmentos'] += 1
            self.estatisticas['patologias_corrigidas'] += resultado['correcoes']
            
            if resultado['correcoes'] > 0:
                self.estatisticas['fragmentos_corrigidos'] += 1
        
        return resultados
    
    def gerar_relatorio_correcao(self, resultados: List[Dict]) -> str:
        """
        Gera relatório detalhado da correção
        """
        relatorio = []
        relatorio.append("# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - FRAGMENTOS")
        relatorio.append("")
        relatorio.append("## 📊 RESUMO EXECUTIVO")
        relatorio.append("")
        relatorio.append(f"- **Total de fragmentos processados:** {self.estatisticas['total_fragmentos']}")
        relatorio.append(f"- **Fragmentos corrigidos:** {self.estatisticas['fragmentos_corrigidos']}")
        relatorio.append(f"- **Total de patologias corrigidas:** {self.estatisticas['patologias_corrigidas']}")
        relatorio.append("")
        relatorio.append("## 📁 ARQUIVOS CORRIGIDOS")
        relatorio.append("")
        
        # Fragmentos com correções
        fragmentos_com_correcoes = [r for r in resultados if r['correcoes'] > 0]
        
        for resultado in fragmentos_com_correcoes:
            relatorio.append(f"### {resultado['arquivo']}")
            relatorio.append(f"- **Arquivo corrigido:** {resultado['arquivo_corrigido']}")
            relatorio.append(f"- **Patologias do requerente:** {', '.join(resultado['patologias_requerente']) if resultado['patologias_requerente'] else 'Nenhuma'}")
            relatorio.append(f"- **Patologias removidas (citações):** {', '.join(resultado['patologias_removidas'])}")
            relatorio.append(f"- **Total de correções:** {resultado['correcoes']}")
            relatorio.append("")
        
        # Estatísticas gerais
        relatorio.append("## 📈 ESTATÍSTICAS DETALHADAS")
        relatorio.append("")
        
        todas_patologias = Counter()
        patologias_requerente = Counter()
        
        for resultado in resultados:
            for patologia in resultado['patologias_todas']:
                todas_patologias[patologia] += 1
            for patologia in resultado['patologias_requerente']:
                patologias_requerente[patologia] += 1
        
        relatorio.append("### Patologias mais frequentes (método antigo):")
        for patologia, count in todas_patologias.most_common(10):
            relatorio.append(f"- {patologia}: {count} ocorrências")
        
        relatorio.append("")
        relatorio.append("### Patologias mais frequentes (método corrigido):")
        for patologia, count in patologias_requerente.most_common(10):
            relatorio.append(f"- {patologia}: {count} ocorrências")
        
        return '\n'.join(relatorio)
    
    def salvar_resultados(self, resultados: List[Dict], nome_arquivo: str = None):
        """
        Salva os resultados em arquivo
        """
        if nome_arquivo is None:
            nome_arquivo = "RELATORIO_CORRECAO_PATOLOGIAS_FRAGMENTOS.md"
        
        relatorio = self.gerar_relatorio_correcao(resultados)
        
        with open(nome_arquivo, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"Relatório salvo em: {nome_arquivo}")

def main():
    """
    Função principal
    """
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    corretor = CorretorPatologiasFragmentos(diretorio_fragmentos)
    
    print("🔧 Iniciando correção de patologias...")
    resultados = corretor.processar_todos_fragmentos()
    
    print("📊 Gerando relatório...")
    corretor.salvar_resultados(resultados)
    
    print("✅ Correção concluída!")
    print(f"📈 Resumo:")
    print(f"   - Fragmentos processados: {corretor.estatisticas['total_fragmentos']}")
    print(f"   - Fragmentos corrigidos: {corretor.estatisticas['fragmentos_corrigidos']}")
    print(f"   - Patologias corrigidas: {corretor.estatisticas['patologias_corrigidas']}")
    print(f"📁 Arquivos corrigidos salvos com sufixo '_CORRIGIDO.md'")

if __name__ == "__main__":
    main() 