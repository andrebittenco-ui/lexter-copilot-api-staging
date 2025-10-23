#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para analisar e corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
Versão de análise completa
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple
import json

class AnalisadorClassificacaoPatologias:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Patologias comuns identificadas nos fragmentos
        self.patologias_comuns = {
            'epilepsia': ['epilepsia', 'crises convulsivas', 'convulsões', 'convulsão'],
            'diabetes': ['diabetes', 'diabetes insulinodependente', 'diabetes mellitus', 'diabético'],
            'depressão': ['depressão', 'transtorno depressivo'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'CID F84', 'autismo infantil'],
            'tdah': ['tdah', 'transtorno do déficit de atenção', 'déficit de atenção'],
            'paralisia cerebral': ['paralisia cerebral', 'paralisia'],
            'cegueira': ['cegueira', 'deficiência visual', 'cego'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'deficiência mental': ['deficiência mental', 'retardo mental', 'CID F71', 'deficiência intelectual'],
            'artrite': ['artrite', 'artrose', 'gonartrose'],
            'transtorno obsessivo': ['transtorno obsessivo', 'TOC'],
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade'],
            'deficiência física': ['deficiência física', 'limitação física'],
            'hérnia': ['hérnia', 'hérnia de hiato'],
            'espondilose': ['espondilose', 'espondilodiscartrose'],
            'refluxo': ['refluxo', 'refluxo gastroesofágico'],
            'nefropatia': ['nefropatia', 'insuficiência renal'],
            'esclerose': ['esclerose', 'esclerose tuberosa'],
            'parkinson': ['parkinson', 'doença de parkinson'],
            'alzheimer': ['alzheimer', 'doença de alzheimer'],
            'esquizofrenia': ['esquizofrenia', 'esquizofrênico'],
            'bipolar': ['bipolar', 'transtorno bipolar'],
            'síndrome de down': ['síndrome de down', 'down'],
            'lúpus': ['lúpus', 'lupus'],
            'fibromialgia': ['fibromialgia'],
            'osteoporose': ['osteoporose'],
            'osteomielite': ['osteomielite'],
            'escoliose': ['escoliose'],
            'lordose': ['lordose'],
            'cifose': ['cifose'],
            'osteocondrite': ['osteocondrite'],
            'hiv': ['hiv', 'aids', 'síndrome da imunodeficiência'],
            'amputação': ['amputação', 'amputado'],
            'deficiência auditiva': ['deficiência auditiva', 'surdez', 'surdo']
        }
        
        # Padrões para identificar contexto do requerente
        self.padroes_requerente = [
            r'laudo.*atesta.*(?:que|que a|que o).*',
            r'perícia.*constatou.*(?:que|que a|que o).*',
            r'diagnosticado.*com.*',
            r'portador.*de.*',
            r'portadora.*de.*',
            r'apresenta.*',
            r'é.*acometido.*de.*',
            r'é.*acometida.*de.*',
            r'CID.*F\d+',
            r'CID.*\d+',
            r'CID-10.*',
            r'CID 10.*',
            r'autor.*apresenta.*',
            r'autora.*apresenta.*',
            r'requerente.*apresenta.*',
            r'parte autora.*apresenta.*',
            r'periciado.*apresenta.*',
            r'periciada.*apresenta.*'
        ]
        
        # Padrões para excluir citações e fundamentação legal
        self.padroes_exclusao = [
            r'conforme.*jurisprudência',
            r'segundo.*entendimento',
            r'nos termos.*',
            r'de acordo.*com.*',
            r'conforme.*precedente',
            r'outro.*caso',
            r'outra.*decisão',
            r'processo.*nº',
            r'REsp.*',
            r'RE.*',
            r'STJ.*',
            r'STF.*',
            r'TRF.*',
            r'Lei.*\d+',
            r'Art\.\s*\d+',
            r'§\s*\d+',
            r'inciso.*',
            r'parágrafo.*',
            r'EMENTA.*',
            r'ACÓRDÃO.*',
            r'VOTO.*',
            r'RELATÓRIO.*'
        ]
        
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
            'acompanhamento', 'consultas', 'exames', 'sintomas', 'periciado',
            'periciada'
        ]
        
        self.estatisticas = {
            'total_fragmentos': 0,
            'total_decisoes': 0,
            'patologias_corrigidas': 0,
            'citacoes_removidas': 0,
            'patologias_por_fragmento': defaultdict(Counter),
            'problemas_identificados': []
        }

    def _se_refere_ao_requerente(self, texto: str, patologia: str) -> bool:
        """Verifica se a patologia se refere ao requerente"""
        
        # Busca por padrões que indicam que a patologia se refere ao requerente
        for padrao in self.padroes_requerente:
            if re.search(padrao, texto, re.IGNORECASE):
                return True
        
        # Busca por padrões de exclusão (citações, fundamentação legal)
        for padrao in self.padroes_exclusao:
            if re.search(padrao, texto, re.IGNORECASE):
                return False
        
        # Busca específica por menções diretas ao requerente
        padroes_diretos = [
            rf'laudo.*{patologia}',
            rf'perícia.*{patologia}',
            rf'diagnosticado.*{patologia}',
            rf'portador.*{patologia}',
            rf'portadora.*{patologia}',
            rf'apresenta.*{patologia}',
            rf'é.*{patologia}',
            rf'autor.*{patologia}',
            rf'autora.*{patologia}',
            rf'requerente.*{patologia}',
            rf'parte autora.*{patologia}',
            rf'periciado.*{patologia}',
            rf'periciada.*{patologia}'
        ]
        
        for padrao in padroes_diretos:
            if re.search(padrao, texto, re.IGNORECASE):
                return True
        
        return False

    def _identificar_patologias_requerente(self, texto: str) -> Set[str]:
        """Identifica patologias que se referem ao requerente"""
        patologias_requerente = set()
        
        # Dividir o texto em parágrafos para análise mais precisa
        paragrafos = texto.split('\n\n')
        
        for paragrafo in paragrafos:
            paragrafo_lower = paragrafo.lower()
            
            # Verificar se é contexto do requerente
            tem_palavras_requerente = any(palavra in paragrafo_lower for palavra in self.palavras_requerente)
            tem_palavras_citacao = any(palavra in paragrafo_lower for palavra in self.palavras_citacao)
            
            # Se tem palavras de citação, provavelmente não é contexto do requerente
            if tem_palavras_citacao and not tem_palavras_requerente:
                continue
            
            # Buscar patologias no parágrafo
            for patologia, variantes in self.patologias_comuns.items():
                for variante in variantes:
                    if variante in paragrafo_lower:
                        if self._se_refere_ao_requerente(paragrafo, variante):
                            patologias_requerente.add(patologia)
                            break
        
        return patologias_requerente

    def _extrair_patologias_sumario(self, texto: str) -> Set[str]:
        """Extrai patologias do sumário executivo"""
        patologias_sumario = set()
        
        # Buscar linha de patologias no sumário
        padrao_patologias = r'Patologias Identificadas:\s*(.+)'
        match = re.search(padrao_patologias, texto, re.IGNORECASE)
        
        if match:
            patologias_texto = match.group(1).strip()
            # Dividir por vírgula e limpar
            patologias_lista = [p.strip().lower() for p in patologias_texto.split(',')]
            
            # Mapear para patologias padronizadas
            for patologia in patologias_lista:
                for patologia_padrao, variantes in self.patologias_comuns.items():
                    if any(variante in patologia for variante in variantes):
                        patologias_sumario.add(patologia_padrao)
                        break
        
        return patologias_sumario

    def analisar_fragmento(self, arquivo: str) -> Dict:
        """Analisa um fragmento específico"""
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Extrair patologias do sumário
            patologias_sumario = self._extrair_patologias_sumario(conteudo)
            
            # Extrair patologias do requerente do texto completo
            patologias_requerente = self._identificar_patologias_requerente(conteudo)
            
            # Identificar problemas
            problemas = []
            
            # Verificar se há patologias no sumário que não são do requerente
            patologias_incorretas = patologias_sumario - patologias_requerente
            if patologias_incorretas:
                problemas.append(f"Patologias incorretas no sumário: {patologias_incorretas}")
            
            # Verificar se há patologias do requerente que não estão no sumário
            patologias_faltantes = patologias_requerente - patologias_sumario
            if patologias_faltantes:
                problemas.append(f"Patologias faltantes no sumário: {patologias_faltantes}")
            
            return {
                'arquivo': arquivo,
                'patologias_sumario': list(patologias_sumario),
                'patologias_requerente': list(patologias_requerente),
                'patologias_incorretas': list(patologias_incorretas),
                'patologias_faltantes': list(patologias_faltantes),
                'problemas': problemas,
                'tem_problemas': len(problemas) > 0
            }
            
        except Exception as e:
            return {
                'arquivo': arquivo,
                'erro': str(e),
                'tem_problemas': True
            }

    def processar_todos_fragmentos(self) -> List[Dict]:
        """Processa todos os fragmentos"""
        resultados = []
        
        # Buscar todos os arquivos de fragmentos
        padrao_arquivos = os.path.join(self.diretorio_fragmentos, "fragmento_*.md")
        arquivos = glob.glob(padrao_arquivos)
        
        print(f"Encontrados {len(arquivos)} fragmentos para análise...")
        
        for arquivo in arquivos:
            print(f"Analisando {os.path.basename(arquivo)}...")
            resultado = self.analisar_fragmento(arquivo)
            resultados.append(resultado)
            
            if resultado.get('tem_problemas', False):
                self.estatisticas['problemas_identificados'].append(resultado)
        
        self.estatisticas['total_fragmentos'] = len(arquivos)
        self.estatisticas['total_decisoes'] = sum(len(r.get('patologias_sumario', [])) for r in resultados)
        
        return resultados

    def gerar_relatorio(self, resultados: List[Dict]) -> str:
        """Gera relatório detalhado da análise"""
        relatorio = []
        relatorio.append("# RELATÓRIO DE ANÁLISE DE CLASSIFICAÇÃO DE PATOLOGIAS")
        relatorio.append("")
        relatorio.append(f"## RESUMO EXECUTIVO")
        relatorio.append(f"- Total de fragmentos analisados: {self.estatisticas['total_fragmentos']}")
        relatorio.append(f"- Fragmentos com problemas: {len(self.estatisticas['problemas_identificados'])}")
        relatorio.append(f"- Total de decisões: {self.estatisticas['total_decisoes']}")
        relatorio.append("")
        
        # Fragmentos com problemas
        if self.estatisticas['problemas_identificados']:
            relatorio.append("## FRAGMENTOS COM PROBLEMAS IDENTIFICADOS")
            relatorio.append("")
            
            for problema in self.estatisticas['problemas_identificados']:
                relatorio.append(f"### {os.path.basename(problema['arquivo'])}")
                relatorio.append("")
                
                if 'erro' in problema:
                    relatorio.append(f"**ERRO:** {problema['erro']}")
                    relatorio.append("")
                else:
                    relatorio.append(f"**Patologias no sumário:** {', '.join(problema['patologias_sumario'])}")
                    relatorio.append(f"**Patologias do requerente:** {', '.join(problema['patologias_requerente'])}")
                    relatorio.append("")
                    
                    if problema['patologias_incorretas']:
                        relatorio.append(f"**Patologias incorretas:** {', '.join(problema['patologias_incorretas'])}")
                        relatorio.append("")
                    
                    if problema['patologias_faltantes']:
                        relatorio.append(f"**Patologias faltantes:** {', '.join(problema['patologias_faltantes'])}")
                        relatorio.append("")
                    
                    if problema['problemas']:
                        relatorio.append("**Problemas identificados:**")
                        for problema_texto in problema['problemas']:
                            relatorio.append(f"- {problema_texto}")
                        relatorio.append("")
        else:
            relatorio.append("## RESULTADO")
            relatorio.append("Nenhum problema foi identificado na classificação das patologias.")
            relatorio.append("")
        
        return '\n'.join(relatorio)

    def corrigir_fragmento(self, arquivo: str, patologias_corretas: Set[str]) -> bool:
        """Corrige as patologias em um fragmento específico"""
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Substituir linha de patologias
            padrao_patologias = r'(Patologias Identificadas:\s*).+'
            nova_linha = f"Patologias Identificadas: {', '.join(sorted(patologias_corretas))}"
            
            novo_conteudo = re.sub(padrao_patologias, nova_linha, conteudo, flags=re.IGNORECASE)
            
            if novo_conteudo != conteudo:
                with open(arquivo, 'w', encoding='utf-8') as f:
                    f.write(novo_conteudo)
                return True
            
            return False
            
        except Exception as e:
            print(f"Erro ao corrigir {arquivo}: {e}")
            return False

    def corrigir_fragmentos_com_problemas(self, resultados: List[Dict]) -> int:
        """Corrige todos os fragmentos com problemas identificados"""
        corrigidos = 0
        
        for resultado in resultados:
            if resultado.get('tem_problemas', False) and 'erro' not in resultado:
                arquivo = resultado['arquivo']
                patologias_corretas = set(resultado['patologias_requerente'])
                
                if self.corrigir_fragmento(arquivo, patologias_corretas):
                    corrigidos += 1
                    print(f"Corrigido: {os.path.basename(arquivo)}")
        
        return corrigidos

def main():
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    analisador = AnalisadorClassificacaoPatologias(diretorio_fragmentos)
    
    print("Iniciando análise de classificação de patologias...")
    resultados = analisador.processar_todos_fragmentos()
    
    # Gerar relatório
    relatorio = analisador.gerar_relatorio(resultados)
    
    # Salvar relatório
    with open("relatorio_analise_patologias.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    print("\n" + "="*50)
    print("ANÁLISE CONCLUÍDA")
    print("="*50)
    print(f"Fragmentos analisados: {analisador.estatisticas['total_fragmentos']}")
    print(f"Fragmentos com problemas: {len(analisador.estatisticas['problemas_identificados'])}")
    print(f"Relatório salvo em: relatorio_analise_patologias.md")
    
    # Perguntar se deseja corrigir
    if analisador.estatisticas['problemas_identificados']:
        resposta = input("\nDeseja corrigir os fragmentos com problemas? (s/n): ")
        if resposta.lower() == 's':
            corrigidos = analisador.corrigir_fragmentos_com_problemas(resultados)
            print(f"\nFragmentos corrigidos: {corrigidos}")

if __name__ == "__main__":
    main() 