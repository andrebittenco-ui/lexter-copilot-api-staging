#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para validar e corrigir a classificação das patologias
Garantindo que apenas as patologias do requerente sejam consideradas
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class ValidadorPatologiasRequerente:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Parâmetros de classificação de patologias (apenas as principais)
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
            'total_decisoes': 0,
            'patologias_corrigidas': 0,
            'citacoes_removidas': 0,
            'patologias_por_fragmento': defaultdict(Counter)
        }
    
    def identificar_contexto_requerente(self, texto: str) -> List[Tuple[str, int, str]]:
        """
        Identifica trechos que se referem ao requerente vs citações de outras decisões
        Retorna lista de tuplas (texto, posição, contexto)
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
    
    def validar_fragmento(self, arquivo: str) -> Dict:
        """
        Valida um fragmento específico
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
        
        # Comparar resultados
        diferenca = patologias_todas - patologias_requerente
        
        return {
            'arquivo': os.path.basename(arquivo),
            'patologias_requerente': list(patologias_requerente),
            'patologias_todas': list(patologias_todas),
            'patologias_removidas': list(diferenca),
            'total_requerente': len(patologias_requerente),
            'total_todas': len(patologias_todas),
            'correcoes': len(diferenca)
        }
    
    def processar_todos_fragmentos(self):
        """
        Processa todos os fragmentos e gera relatório
        """
        arquivos_fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md'))
        resultados = []
        
        for arquivo in sorted(arquivos_fragmentos):
            resultado = self.validar_fragmento(arquivo)
            resultados.append(resultado)
            
            # Atualizar estatísticas
            self.estatisticas['total_fragmentos'] += 1
            self.estatisticas['patologias_corrigidas'] += resultado['correcoes']
            
            if resultado['correcoes'] > 0:
                self.estatisticas['citacoes_removidas'] += 1
        
        return resultados
    
    def gerar_relatorio(self, resultados: List[Dict]) -> str:
        """
        Gera relatório detalhado da validação
        """
        relatorio = []
        relatorio.append("# RELATÓRIO DE VALIDAÇÃO DE PATOLOGIAS - REQUERENTE")
        relatorio.append("")
        relatorio.append("## 📊 RESUMO EXECUTIVO")
        relatorio.append("")
        relatorio.append(f"- **Total de fragmentos analisados:** {self.estatisticas['total_fragmentos']}")
        relatorio.append(f"- **Fragmentos com correções:** {self.estatisticas['citacoes_removidas']}")
        relatorio.append(f"- **Total de patologias corrigidas:** {self.estatisticas['patologias_corrigidas']}")
        relatorio.append("")
        
        # Fragmentos com correções
        fragmentos_com_correcoes = [r for r in resultados if r['correcoes'] > 0]
        
        if fragmentos_com_correcoes:
            relatorio.append("## ⚠️ FRAGMENTOS COM CORREÇÕES")
            relatorio.append("")
            
            for resultado in fragmentos_com_correcoes:
                relatorio.append(f"### {resultado['arquivo']}")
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
            nome_arquivo = "RELATORIO_VALIDACAO_PATOLOGIAS_REQUERENTE.md"
        
        relatorio = self.gerar_relatorio(resultados)
        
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
    
    validador = ValidadorPatologiasRequerente(diretorio_fragmentos)
    
    print("🔍 Iniciando validação de patologias...")
    resultados = validador.processar_todos_fragmentos()
    
    print("📊 Gerando relatório...")
    validador.salvar_resultados(resultados)
    
    print("✅ Validação concluída!")
    print(f"📈 Resumo:")
    print(f"   - Fragmentos analisados: {validador.estatisticas['total_fragmentos']}")
    print(f"   - Fragmentos com correções: {validador.estatisticas['citacoes_removidas']}")
    print(f"   - Patologias corrigidas: {validador.estatisticas['patologias_corrigidas']}")

if __name__ == "__main__":
    main() 