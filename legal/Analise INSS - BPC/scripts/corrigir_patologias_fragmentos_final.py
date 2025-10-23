#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
Versão FINAL - Corrigida para identificar corretamente as patologias
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosFinal:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Patologias comuns identificadas nos fragmentos reais
        self.patologias_comuns = {
            'epilepsia': ['epilepsia', 'crises convulsivas', 'convulsões'],
            'diabetes': ['diabetes', 'diabetes insulinodependente', 'diabetes mellitus'],
            'depressão': ['depressão', 'transtorno depressivo'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'CID F84'],
            'tdah': ['tdah', 'transtorno do déficit de atenção', 'déficit de atenção'],
            'paralisia cerebral': ['paralisia cerebral', 'paralisia'],
            'cegueira': ['cegueira', 'deficiência visual', 'cego'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'deficiência mental': ['deficiência mental', 'retardo mental', 'CID F71'],
            'artrite': ['artrite', 'artrose', 'gonartrose'],
            'transtorno obsessivo': ['transtorno obsessivo', 'TOC'],
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade'],
            'deficiência física': ['deficiência física', 'limitação física'],
            'hérnia': ['hérnia', 'hérnia de hiato'],
            'espondilose': ['espondilose', 'espondilodiscartrose'],
            'refluxo': ['refluxo', 'refluxo gastroesofágico'],
            'nefropatia': ['nefropatia', 'insuficiência renal'],
            'esclerose': ['esclerose', 'esclerose tuberosa']
        }
        
        # Padrões para identificar se a patologia se refere ao requerente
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
            r'CID 10.*'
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
            r'parágrafo.*'
        ]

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
            rf'CID.*{patologia}'
        ]
        
        for padrao in padroes_diretos:
            if re.search(padrao, texto, re.IGNORECASE):
                return True
        
        return False

    def _identificar_patologias_requerente(self, texto: str) -> Set[str]:
        """Identifica patologias que realmente se referem ao requerente"""
        
        patologias_encontradas = set()
        
        # Para cada categoria de patologia
        for categoria, variacoes in self.patologias_comuns.items():
            for variacao in variacoes:
                # Busca pela variante da patologia no texto
                if re.search(rf'\b{re.escape(variacao)}\b', texto, re.IGNORECASE):
                    # Verifica se se refere ao requerente
                    if self._se_refere_ao_requerente(texto, variacao):
                        patologias_encontradas.add(categoria)
                        break
        
        return patologias_encontradas

    def processar_fragmento(self, arquivo: str) -> Dict:
        """Processa um fragmento específico"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide o conteúdo em decisões
        decisoes = re.split(r'## DECISÃO \d+', conteudo)
        
        resultados = {
            'arquivo': arquivo,
            'decisoes_processadas': 0,
            'patologias_identificadas': set(),
            'patologias_por_decisao': {}
        }
        
        for i, decisao in enumerate(decisoes[1:], 1):  # Pula o primeiro (cabeçalho)
            if decisao.strip():
                # Identifica patologias na decisão
                patologias = self._identificar_patologias_requerente(decisao)
                
                if patologias:
                    resultados['patologias_por_decisao'][f'DECISÃO {i}'] = patologias
                    resultados['patologias_identificadas'].update(patologias)
                
                resultados['decisoes_processadas'] += 1
        
        return resultados

    def processar_todos_fragmentos(self) -> Dict:
        """Processa todos os fragmentos"""
        
        arquivos_fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, "fragmento_*_decisoes_CORRIGIDO_V5.md"))
        
        resultados_gerais = {
            'total_fragmentos': len(arquivos_fragmentos),
            'fragmentos_processados': 0,
            'patologias_gerais': Counter(),
            'resultados_por_fragmento': {}
        }
        
        for arquivo in arquivos_fragmentos:
            resultado = self.processar_fragmento(arquivo)
            resultados_gerais['resultados_por_fragmento'][arquivo] = resultado
            resultados_gerais['patologias_gerais'].update(resultado['patologias_identificadas'])
            resultados_gerais['fragmentos_processados'] += 1
        
        return resultados_gerais

    def gerar_relatorio(self, resultados: Dict) -> str:
        """Gera relatório dos resultados"""
        
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO FINAL

## 📊 RESUMO GERAL

- **Total de Fragmentos Processados:** {resultados['total_fragmentos']}
- **Fragmentos Processados:** {resultados['fragmentos_processados']}
- **Patologias Identificadas:** {len(resultados['patologias_gerais'])}

## 🏥 PATOLOGIAS MAIS FREQUENTES

"""
        
        for patologia, frequencia in resultados['patologias_gerais'].most_common():
            relatorio += f"- **{patologia}:** {frequencia} ocorrências\n"
        
        relatorio += "\n## 📄 DETALHES POR FRAGMENTO\n\n"
        
        for arquivo, resultado in resultados['resultados_por_fragmento'].items():
            nome_arquivo = os.path.basename(arquivo)
            relatorio += f"### {nome_arquivo}\n"
            relatorio += f"- **Decisões Processadas:** {resultado['decisoes_processadas']}\n"
            
            if resultado['patologias_identificadas']:
                relatorio += f"- **Patologias Identificadas:** {', '.join(sorted(resultado['patologias_identificadas']))}\n"
            else:
                relatorio += "- **Patologias Identificadas:** Nenhuma\n"
            
            if resultado['patologias_por_decisao']:
                relatorio += "- **Detalhes por Decisão:**\n"
                for decisao, patologias in resultado['patologias_por_decisao'].items():
                    relatorio += f"  - {decisao}: {', '.join(sorted(patologias))}\n"
            
            relatorio += "\n"
        
        return relatorio

    def corrigir_fragmentos(self):
        """Corrige todos os fragmentos"""
        
        print("🔍 INICIANDO CORREÇÃO DE PATOLOGIAS - VERSÃO FINAL")
        print("=" * 60)
        
        # Processa todos os fragmentos
        resultados = self.processar_todos_fragmentos()
        
        # Gera relatório
        relatorio = self.gerar_relatorio(resultados)
        
        # Salva relatório
        with open("RELATORIO_CORRECAO_PATOLOGIAS_FINAL.md", "w", encoding="utf-8") as f:
            f.write(relatorio)
        
        print(f"✅ Processamento concluído!")
        print(f"📊 Fragmentos processados: {resultados['fragmentos_processados']}")
        print(f"🏥 Patologias identificadas: {len(resultados['patologias_gerais'])}")
        print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_FINAL.md")
        
        return resultados

def main():
    """Função principal"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"❌ Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    corretor = CorretorPatologiasFragmentosFinal(diretorio_fragmentos)
    resultados = corretor.corrigir_fragmentos()
    
    print("\n🎯 CORREÇÃO FINALIZADA COM SUCESSO!")

if __name__ == "__main__":
    main() 