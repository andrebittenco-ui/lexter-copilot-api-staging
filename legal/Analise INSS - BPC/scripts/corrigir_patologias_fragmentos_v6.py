#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
VERSÃO 6.0 - Com todos os refinamentos implementados
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosV6:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Patologias comuns refinadas com mais variações
        self.patologias_comuns = {
            'epilepsia': ['epilepsia', 'crises convulsivas', 'convulsões', 'crise convulsiva', 'epiléptico'],
            'diabetes': ['diabetes', 'diabetes insulinodependente', 'diabetes mellitus', 'diabético', 'insulinodependente'],
            'depressão': ['depressão', 'depressivo', 'transtorno depressivo', 'deprimido', 'depressão'],
            'tdah': ['tdah', 'transtorno de déficit de atenção', 'déficit de atenção', 'TDAH', 'déficit de atenção e hiperatividade'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'cid f84', 'espectro autista', 'autista'],
            'paralisia cerebral': ['paralisia cerebral', 'pc', 'paralisia', 'paralisia cerebral'],
            'cegueira': ['cegueira', 'deficiência visual', 'cego', 'ceguinho'],
            'deficiência física': ['deficiência física', 'deficiência motora', 'deficiência física'],
            'deficiência mental': ['deficiência mental', 'deficiência intelectual', 'retardo mental'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor', 'canceroso'],
            'artrite': ['artrite', 'artrose', 'artrítico'],
            'nefropatia': ['nefropatia', 'doença renal', 'insuficiência renal'],
            'transtorno obsessivo': ['transtorno obsessivo', 'toc', 'obsessivo'],
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade', 'ansioso'],
            'hérnia': ['hérnia', 'herniário'],
            'espondilose': ['espondilose', 'espondilólise'],
            'refluxo': ['refluxo', 'refluxo gastroesofágico'],
            'esclerose': ['esclerose', 'esclerose múltipla', 'esclerose lateral amiotrófica']
        }
        
        # Indicadores refinados para patologias do requerente
        self.indicadores_requerente = [
            r'laudo.*médico.*atest[ao].*portador[ao]',
            r'perícia.*médica.*constat[ao].*portador[ao]',
            r'parte autora.*portador[ao].*de',
            r'autor.*portador[ao].*de',
            r'requerente.*portador[ao].*de',
            r'diagnosticad[ao].*com.*CID',
            r'atestou.*que.*portador[ao].*de',
            r'constatou.*que.*portador[ao].*de',
            r'laudo.*pericial.*portador[ao].*de',
            r'perícia.*atest[ao].*portador[ao].*de',
            r'portador[ao].*de.*desde',
            r'portador[ao].*de.*há',
            r'portador[ao].*de.*desde.*idade',
            r'portador[ao].*de.*desde.*meses',
            r'portador[ao].*de.*desde.*anos'
        ]
        
        # Indicadores refinados para citações
        self.indicadores_citacao = [
            r'jurisprudência.*portador[ao]',
            r'precedente.*portador[ao]',
            r'outro.*caso.*portador[ao]',
            r'exemplo.*de.*portador[ao]',
            r'fundamentação.*portador[ao]',
            r'art\.\s*\d+.*portador[ao]',
            r'lei.*nº.*portador[ao]',
            r'constituição.*portador[ao]',
            r'súmula.*portador[ao]',
            r'enunciado.*portador[ao]',
            r'decisão.*anterior.*portador[ao]',
            r'caso.*similar.*portador[ao]',
            r'outros.*casos.*portador[ao]'
        ]

    def _analisar_contexto_decisao(self, decisao: str) -> Dict[str, bool]:
        """Analisa o contexto completo da decisão"""
        
        contexto = {
            'tem_laudo_medico': False,
            'tem_pericia': False,
            'tem_diagnostico': False,
            'tem_citacao_jurisprudencia': False,
            'tem_fundamentacao': False,
            'tem_requerente': False
        }
        
        decisao_lower = decisao.lower()
        
        # Verifica elementos do contexto
        if 'laudo médico' in decisao_lower or 'laudo pericial' in decisao_lower:
            contexto['tem_laudo_medico'] = True
        
        if 'perícia' in decisao_lower:
            contexto['tem_pericia'] = True
        
        if 'diagnóstico' in decisao_lower or 'diagnosticado' in decisao_lower:
            contexto['tem_diagnostico'] = True
        
        if 'jurisprudência' in decisao_lower or 'precedente' in decisao_lower:
            contexto['tem_citacao_jurisprudencia'] = True
        
        if 'fundamentação' in decisao_lower or 'art.' in decisao_lower:
            contexto['tem_fundamentacao'] = True
        
        if 'parte autora' in decisao_lower or 'autor' in decisao_lower or 'requerente' in decisao_lower:
            contexto['tem_requerente'] = True
        
        return contexto

    def _validar_patologia_requerente(self, frase: str, patologia: str) -> bool:
        """Valida se a patologia realmente se refere ao requerente"""
        
        # Verifica se há palavras-chave que indicam que é do requerente
        palavras_requerente = ['autora', 'autor', 'requerente', 'parte autora', 'laudo', 'perícia', 'atestou', 'constatou']
        palavras_citacao = ['jurisprudência', 'precedente', 'outro caso', 'exemplo', 'art.', 'lei', 'fundamentação']
        
        frase_lower = frase.lower()
        
        # Se há palavras de requerente E não há palavras de citação
        tem_requerente = any(palavra in frase_lower for palavra in palavras_requerente)
        tem_citacao = any(palavra in frase_lower for palavra in palavras_citacao)
        
        return tem_requerente and not tem_citacao

    def _identificar_patologias_por_frase(self, texto: str) -> Set[str]:
        """Identifica patologias analisando frases específicas"""
        patologias_identificadas = set()
        
        # Divide em frases (não apenas parágrafos)
        frases = re.split(r'[.!?]', texto)
        
        for frase in frases:
            frase_lower = frase.lower()
            
            # Verifica se a frase contém indicadores de requerente
            if any(re.search(ind, frase, re.IGNORECASE) for ind in self.indicadores_requerente):
                # Procura patologias nesta frase específica
                for patologia, variacoes in self.patologias_comuns.items():
                    for variacao in variacoes:
                        if variacao in frase_lower:
                            # Valida se realmente se refere ao requerente
                            if self._validar_patologia_requerente(frase, patologia):
                                patologias_identificadas.add(patologia)
                                break
        
        return patologias_identificadas

    def _validar_casos_complexos(self, fragmento: str) -> List[str]:
        """Valida casos complexos que precisam de análise manual"""
        
        casos_complexos = []
        
        # Identifica casos que podem ter ambiguidade
        if 'jurisprudência' in fragmento.lower() and 'portador' in fragmento.lower():
            casos_complexos.append('Possível citação de jurisprudência')
        
        if 'outro caso' in fragmento.lower() and 'portador' in fragmento.lower():
            casos_complexos.append('Possível referência a outro caso')
        
        if 'exemplo' in fragmento.lower() and 'portador' in fragmento.lower():
            casos_complexos.append('Possível exemplo')
        
        if 'precedente' in fragmento.lower() and 'portador' in fragmento.lower():
            casos_complexos.append('Possível precedente')
        
        return casos_complexos

    def _identificar_patologias_requerente(self, texto: str) -> Set[str]:
        """Identifica patologias que realmente se referem ao requerente - VERSÃO REFINADA"""
        patologias_identificadas = set()
        
        # Analisa o contexto da decisão
        contexto = self._analisar_contexto_decisao(texto)
        
        # Se não há elementos de requerente, não identifica patologias
        if not contexto['tem_requerente']:
            return patologias_identificadas
        
        # Se há muitas citações, é mais rigoroso
        if contexto['tem_citacao_jurisprudencia']:
            # Aplica critérios mais rigorosos
            frases = re.split(r'[.!?]', texto)
            
            for frase in frases:
                frase_lower = frase.lower()
                
                # Só considera se há indicadores muito específicos de requerente
                indicadores_especificos = [
                    r'laudo.*médico.*atest[ao].*portador[ao]',
                    r'perícia.*médica.*constat[ao].*portador[ao]',
                    r'parte autora.*portador[ao].*de',
                    r'diagnosticad[ao].*com.*CID'
                ]
                
                if any(re.search(ind, frase, re.IGNORECASE) for ind in indicadores_especificos):
                    for patologia, variacoes in self.patologias_comuns.items():
                        for variacao in variacoes:
                            if variacao in frase_lower:
                                patologias_identificadas.add(patologia)
                                break
        else:
            # Aplica análise normal
            patologias_identificadas = self._identificar_patologias_por_frase(texto)
        
        return patologias_identificadas

    def _corrigir_fragmento(self, arquivo: str) -> Tuple[Dict, List[str]]:
        """Corrige um fragmento específico - VERSÃO REFINADA"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica as decisões no fragmento
        decisoes = re.findall(r'## DECISÃO \d+.*?(?=## DECISÃO \d+|$)', conteudo, re.DOTALL)
        
        patologias_por_decisao = {}
        todas_patologias = set()
        casos_complexos = []
        
        for i, decisao in enumerate(decisoes, 1):
            # Identifica patologias que realmente se referem ao requerente
            patologias = self._identificar_patologias_requerente(decisao)
            
            # Valida casos complexos
            complexos = self._validar_casos_complexos(decisao)
            if complexos:
                casos_complexos.extend(complexos)
            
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
                
                # Substitui a linha da patologia
                conteudo = re.sub(
                    r'- \*\*Patologia Identificada:\*\*.*?(?=\n-|\n##|\n---)',
                    f'- **Patologia Identificada:** {patologias_str}',
                    conteudo,
                    flags=re.DOTALL
                )
        
        # Salva o arquivo corrigido
        nome_arquivo = os.path.basename(arquivo)
        arquivo_corrigido = arquivo.replace('.md', '_CORRIGIDO_V6.md')
        
        with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
            f.write(conteudo)
        
        return {
            'arquivo': nome_arquivo,
            'decisoes_processadas': len(decisoes),
            'patologias_identificadas': sorted(list(todas_patologias)),
            'detalhes_por_decisao': patologias_por_decisao,
            'casos_complexos': casos_complexos
        }, [arquivo_corrigido]

    def _gerar_relatorio_qualidade(self, resultados: List[Dict]) -> Dict:
        """Gera relatório de qualidade da identificação"""
        
        total_fragmentos = len(resultados)
        fragmentos_com_patologias = sum(1 for r in resultados if r['patologias_identificadas'])
        fragmentos_sem_patologias = total_fragmentos - fragmentos_com_patologias
        
        total_casos_complexos = sum(len(r.get('casos_complexos', [])) for r in resultados)
        
        qualidade = {
            'total_fragmentos': total_fragmentos,
            'fragmentos_com_patologias': fragmentos_com_patologias,
            'fragmentos_sem_patologias': fragmentos_sem_patologias,
            'taxa_identificacao': fragmentos_com_patologias / total_fragmentos * 100 if total_fragmentos > 0 else 0,
            'total_casos_complexos': total_casos_complexos
        }
        
        return qualidade

    def corrigir_todos_fragmentos(self):
        """Corrige todos os fragmentos - VERSÃO REFINADA"""
        
        print("🔍 INICIANDO CORREÇÃO DE PATOLOGIAS - VERSÃO 6.0 REFINADA")
        print("=" * 70)
        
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
        
        # Gera relatório de qualidade
        qualidade = self._gerar_relatorio_qualidade(resultados)
        
        # Gera relatório detalhado
        self._gerar_relatorio(resultados, qualidade)
        
        print(f"✅ Processamento concluído!")
        print(f"📊 Fragmentos processados: {qualidade['total_fragmentos']}")
        print(f"🏥 Fragmentos com patologias: {qualidade['fragmentos_com_patologias']}")
        print(f"📈 Taxa de identificação: {qualidade['taxa_identificacao']:.1f}%")
        print(f"⚠️  Casos complexos identificados: {qualidade['total_casos_complexos']}")
        print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_V6.md")
        print()
        print("🎯 CORREÇÃO FINALIZADA COM SUCESSO!")

    def _gerar_relatorio(self, resultados: List[Dict], qualidade: Dict):
        """Gera relatório detalhado - VERSÃO REFINADA"""
        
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
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO 6.0 REFINADA

## 📊 RESUMO GERAL

- **Total de Fragmentos Processados:** {total_fragmentos}
- **Fragmentos com Patologias:** {qualidade['fragmentos_com_patologias']}
- **Fragmentos sem Patologias:** {qualidade['fragmentos_sem_patologias']}
- **Taxa de Identificação:** {qualidade['taxa_identificacao']:.1f}%
- **Casos Complexos Identificados:** {qualidade['total_casos_complexos']}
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
            
            if resultado.get('casos_complexos'):
                relatorio += f"- **Casos Complexos:** {', '.join(resultado['casos_complexos'])}\n"
            
            relatorio += "\n"
        
        # Salva relatório
        with open("RELATORIO_CORRECAO_PATOLOGIAS_V6.md", 'w', encoding='utf-8') as f:
            f.write(relatorio)

if __name__ == "__main__":
    corretor = CorretorPatologiasFragmentosV6("legal/Analise INSS - BPC/fragmentos")
    corretor.corrigir_todos_fragmentos() 