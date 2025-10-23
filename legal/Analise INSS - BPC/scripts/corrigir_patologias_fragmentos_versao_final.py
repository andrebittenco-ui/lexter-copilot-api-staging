#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
VERSÃO FINAL - Corrigida para identificar corretamente as patologias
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
            'depressão': ['depressão', 'depressivo', 'transtorno depressivo'],
            'tdah': ['tdah', 'transtorno de déficit de atenção', 'déficit de atenção'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'cid f84'],
            'paralisia cerebral': ['paralisia cerebral', 'pc'],
            'cegueira': ['cegueira', 'deficiência visual', 'cego'],
            'deficiência física': ['deficiência física', 'deficiência motora'],
            'deficiência mental': ['deficiência mental', 'deficiência intelectual'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'artrite': ['artrite', 'artrose'],
            'nefropatia': ['nefropatia', 'doença renal'],
            'transtorno obsessivo': ['transtorno obsessivo', 'toc'],
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade'],
            'hérnia': ['hérnia'],
            'espondilose': ['espondilose'],
            'refluxo': ['refluxo'],
            'esclerose': ['esclerose']
        }
        
        # Indicadores de que a patologia se refere ao requerente
        self.indicadores_requerente = [
            r'laudo.*atest[ao].*portador[ao]',
            r'perícia.*constat[ao].*portador[ao]',
            r'parte autora.*portador[ao]',
            r'autor.*portador[ao]',
            r'requerente.*portador[ao]',
            r'diagnosticad[ao].*com',
            r'portador[ao].*de',
            r'apresenta.*diagnóstico',
            r'constatou.*que.*portador[ao]',
            r'atestou.*que.*portador[ao]',
            r'laudo.*médico.*portador[ao]',
            r'perícia.*médica.*portador[ao]'
        ]
        
        # Indicadores de que NÃO se refere ao requerente (citações)
        self.indicadores_citacao = [
            r'outro.*caso',
            r'jurisprudência',
            r'precedente',
            r'decisão.*anterior',
            r'caso.*similar',
            r'exemplo.*de',
            r'fundamentação',
            r'legislação',
            r'art\.',
            r'lei.*nº',
            r'constituição',
            r'código',
            r'súmula',
            r'enunciado'
        ]

    def _se_refere_ao_requerente(self, texto: str, contexto: str) -> bool:
        """Verifica se a menção à patologia se refere ao requerente"""
        
        # Verifica se há indicadores de que se refere ao requerente
        for indicador in self.indicadores_requerente:
            if re.search(indicador, texto, re.IGNORECASE):
                return True
        
        # Verifica se há indicadores de citação (não se refere ao requerente)
        for indicador in self.indicadores_citacao:
            if re.search(indicador, contexto, re.IGNORECASE):
                return False
        
        # Se não há indicadores claros, analisa o contexto
        palavras_chave_requerente = ['autora', 'autor', 'requerente', 'parte autora', 'laudo', 'perícia']
        palavras_chave_citacao = ['jurisprudência', 'precedente', 'outro caso', 'exemplo']
        
        contexto_lower = contexto.lower()
        
        # Se há palavras-chave de requerente, provavelmente se refere ao requerente
        if any(palavra in contexto_lower for palavra in palavras_chave_requerente):
            return True
        
        # Se há palavras-chave de citação, provavelmente não se refere ao requerente
        if any(palavra in contexto_lower for palavra in palavras_chave_citacao):
            return False
        
        # Por padrão, se não há contexto claro, não considera como do requerente
        return False

    def _identificar_patologias_requerente(self, texto: str) -> Set[str]:
        """Identifica patologias que realmente se referem ao requerente"""
        patologias_identificadas = set()
        
        # Divide o texto em parágrafos para análise contextual
        paragrafos = texto.split('\n\n')
        
        for paragrafo in paragrafos:
            paragrafo_lower = paragrafo.lower()
            
            for patologia, variacoes in self.patologias_comuns.items():
                for variacao in variacoes:
                    if variacao in paragrafo_lower:
                        # Verifica se a menção se refere ao requerente
                        if self._se_refere_ao_requerente(paragrafo, paragrafo):
                            patologias_identificadas.add(patologia)
                            break
        
        return patologias_identificadas

    def _corrigir_fragmento(self, arquivo: str) -> Tuple[Dict, List[str]]:
        """Corrige um fragmento específico"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica as decisões no fragmento
        decisoes = re.findall(r'## DECISÃO \d+.*?(?=## DECISÃO \d+|$)', conteudo, re.DOTALL)
        
        patologias_por_decisao = {}
        todas_patologias = set()
        
        for i, decisao in enumerate(decisoes, 1):
            # Identifica patologias que realmente se referem ao requerente
            patologias = self._identificar_patologias_requerente(decisao)
            
            if patologias:
                patologias_por_decisao[f'DECISÃO {i}'] = sorted(list(patologias))
                todas_patologias.update(patologias)
        
        # Atualiza o sumário executivo
        for decisao_nome, patologias in patologias_por_decisao.items():
            # Encontra a linha da patologia no sumário
            padrao = rf'## {decisao_nome}.*?- \*\*Patologia Identificada:\*\*.*?(?=\n-|\n##|\n---)'
            match = re.search(padrao, conteudo, re.DOTALL)
            
            if match:
                patologias_str = ', '.join(patologias) if patologias else 'Nenhuma'
                nova_linha = f'- **Patologia Identificada:** {patologias_str}'
                
                # Substitui a linha da patologia
                conteudo = re.sub(
                    r'- \*\*Patologia Identificada:\*\*.*?(?=\n-|\n##|\n---)',
                    f'- **Patologia Identificada:** {patologias_str}',
                    conteudo,
                    flags=re.DOTALL
                )
        
        # Salva o arquivo corrigido
        nome_arquivo = os.path.basename(arquivo)
        nome_sem_ext = os.path.splitext(nome_arquivo)[0]
        arquivo_corrigido = arquivo.replace('.md', '_CORRIGIDO_FINAL.md')
        
        with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
            f.write(conteudo)
        
        return {
            'arquivo': nome_arquivo,
            'decisoes_processadas': len(decisoes),
            'patologias_identificadas': sorted(list(todas_patologias)),
            'detalhes_por_decisao': patologias_por_decisao
        }, [arquivo_corrigido]

    def corrigir_todos_fragmentos(self):
        """Corrige todos os fragmentos"""
        
        print("🔍 INICIANDO CORREÇÃO DE PATOLOGIAS - VERSÃO FINAL")
        print("=" * 60)
        
        # Lista todos os fragmentos V5
        fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, "*_CORRIGIDO_V5.md"))
        
        if not fragmentos:
            print("❌ Nenhum fragmento V5 encontrado!")
            return
        
        resultados = []
        arquivos_corrigidos = []
        
        for fragmento in sorted(fragmentos):
            print(f"📄 Processando: {os.path.basename(fragmento)}")
            
            try:
                resultado, arquivos = self._corrigir_fragmento(fragmento)
                resultados.append(resultado)
                arquivos_corrigidos.extend(arquivos)
            except Exception as e:
                print(f"❌ Erro ao processar {fragmento}: {e}")
        
        # Gera relatório
        self._gerar_relatorio(resultados)
        
        print(f"✅ Processamento concluído!")
        print(f"📊 Fragmentos processados: {len(resultados)}")
        print(f"🏥 Patologias identificadas: {len(set().union(*[r['patologias_identificadas'] for r in resultados]))}")
        print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_FINAL.md")
        print()
        print("🎯 CORREÇÃO FINALIZADA COM SUCESSO!")

    def _gerar_relatorio(self, resultados: List[Dict]):
        """Gera relatório detalhado"""
        
        # Estatísticas gerais
        total_fragmentos = len(resultados)
        todas_patologias = set()
        for r in resultados:
            todas_patologias.update(r['patologias_identificadas'])
        
        # Conta frequência das patologias
        contador_patologias = Counter()
        for r in resultados:
            for patologia in r['patologias_identificadas']:
                contador_patologias[patologia] += 1
        
        # Gera relatório
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO FINAL

## 📊 RESUMO GERAL

- **Total de Fragmentos Processados:** {total_fragmentos}
- **Fragmentos Processados:** {total_fragmentos}
- **Patologias Identificadas:** {len(todas_patologias)}

## 🏥 PATOLOGIAS MAIS FREQUENTES

"""
        
        # Adiciona patologias ordenadas por frequência
        for patologia, frequencia in contador_patologias.most_common():
            relatorio += f"- **{patologia}:** {frequencia} ocorrências\n"
        
        relatorio += "\n## 📄 DETALHES POR FRAGMENTO\n\n"
        
        # Adiciona detalhes por fragmento
        for resultado in resultados:
            relatorio += f"### {resultado['arquivo']}\n"
            relatorio += f"- **Decisões Processadas:** {resultado['decisoes_processadas']}\n"
            relatorio += f"- **Patologias Identificadas:** {', '.join(resultado['patologias_identificadas'])}\n"
            relatorio += f"- **Detalhes por Decisão:**\n"
            
            for decisao, patologias in resultado['detalhes_por_decisao'].items():
                relatorio += f"  - {decisao}: {', '.join(patologias)}\n"
            
            relatorio += "\n"
        
        # Salva relatório
        with open("RELATORIO_CORRECAO_PATOLOGIAS_FINAL.md", 'w', encoding='utf-8') as f:
            f.write(relatorio)

if __name__ == "__main__":
    corretor = CorretorPatologiasFragmentosFinal("legal/Analise INSS - BPC/fragmentos")
    corretor.corrigir_todos_fragmentos() 