#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
VERSÃO 7.0 - Com análise por chunks menores para melhor precisão
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosV7:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Patologias comuns refinadas
        self.patologias_comuns = {
            'epilepsia': ['epilepsia', 'crises convulsivas', 'convulsões', 'crise convulsiva', 'epiléptico'],
            'diabetes': ['diabetes', 'diabetes insulinodependente', 'diabetes mellitus', 'diabético', 'insulinodependente'],
            'depressão': ['depressão', 'depressivo', 'transtorno depressivo', 'deprimido'],
            'tdah': ['tdah', 'transtorno de déficit de atenção', 'déficit de atenção', 'TDAH', 'déficit de atenção e hiperatividade'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'cid f84', 'espectro autista', 'autista'],
            'paralisia cerebral': ['paralisia cerebral', 'pc', 'paralisia'],
            'cegueira': ['cegueira', 'deficiência visual', 'cego', 'ceguinho'],
            'deficiência física': ['deficiência física', 'deficiência motora'],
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
        
        # Indicadores específicos para patologias do requerente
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
        
        # Indicadores para citações/exemplos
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
            r'outros.*casos.*portador[ao]',
            r'ementa.*portador[ao]',
            r'ementa.*autora.*portador[ao]'
        ]

    def _dividir_em_chunks(self, texto: str, tamanho_chunk: int = 500) -> List[str]:
        """Divide o texto em chunks menores para análise mais precisa"""
        
        # Divide por frases primeiro
        frases = re.split(r'[.!?]', texto)
        chunks = []
        chunk_atual = ""
        
        for frase in frases:
            frase = frase.strip()
            if not frase:
                continue
                
            # Se o chunk atual + nova frase ficaria muito grande, salva o atual
            if len(chunk_atual) + len(frase) > tamanho_chunk and chunk_atual:
                chunks.append(chunk_atual.strip())
                chunk_atual = frase
            else:
                chunk_atual += " " + frase if chunk_atual else frase
        
        # Adiciona o último chunk
        if chunk_atual:
            chunks.append(chunk_atual.strip())
        
        return chunks

    def _analisar_chunk_isoladamente(self, chunk: str) -> Set[str]:
        """Analisa um chunk isoladamente para identificar patologias"""
        
        patologias_identificadas = set()
        chunk_lower = chunk.lower()
        
        # Verifica se o chunk contém indicadores de requerente
        tem_indicador_requerente = any(re.search(ind, chunk, re.IGNORECASE) for ind in self.indicadores_requerente)
        tem_indicador_citacao = any(re.search(ind, chunk, re.IGNORECASE) for ind in self.indicadores_citacao)
        
        # Se tem citação, não considera patologias
        if tem_indicador_citacao:
            return patologias_identificadas
        
        # Se tem indicador de requerente, procura patologias
        if tem_indicador_requerente:
            for patologia, variacoes in self.patologias_comuns.items():
                for variacao in variacoes:
                    if variacao in chunk_lower:
                        # Validação adicional: verifica se realmente se refere ao requerente
                        if self._validar_patologia_no_chunk(chunk, patologia):
                            patologias_identificadas.add(patologia)
                            break
        
        return patologias_identificadas

    def _validar_patologia_no_chunk(self, chunk: str, patologia: str) -> bool:
        """Valida se a patologia no chunk realmente se refere ao requerente"""
        
        chunk_lower = chunk.lower()
        
        # Palavras que indicam que é do requerente
        palavras_requerente = ['autora', 'autor', 'requerente', 'parte autora', 'laudo', 'perícia', 'atestou', 'constatou']
        
        # Palavras que indicam que é citação/exemplo
        palavras_citacao = ['jurisprudência', 'precedente', 'outro caso', 'exemplo', 'art.', 'lei', 'fundamentação', 'ementa']
        
        # Verifica se há palavras de requerente
        tem_requerente = any(palavra in chunk_lower for palavra in palavras_requerente)
        
        # Verifica se há palavras de citação
        tem_citacao = any(palavra in chunk_lower for palavra in palavras_citacao)
        
        # Só considera se tem requerente E não tem citação
        return tem_requerente and not tem_citacao

    def _identificar_patologias_requerente(self, texto: str) -> Set[str]:
        """Identifica patologias que realmente se referem ao requerente - VERSÃO CHUNKS"""
        patologias_identificadas = set()
        
        # Divide o texto em chunks menores
        chunks = self._dividir_em_chunks(texto, tamanho_chunk=300)
        
        # Analisa cada chunk isoladamente
        for chunk in chunks:
            patologias_chunk = self._analisar_chunk_isoladamente(chunk)
            patologias_identificadas.update(patologias_chunk)
        
        return patologias_identificadas

    def _corrigir_fragmento(self, arquivo: str) -> Tuple[Dict, List[str]]:
        """Corrige um fragmento específico - VERSÃO CHUNKS"""
        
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
                
                # Substitui a linha da patologia
                conteudo = re.sub(
                    r'- \*\*Patologia Identificada:\*\*.*?(?=\n-|\n##|\n---)',
                    f'- **Patologia Identificada:** {patologias_str}',
                    conteudo,
                    flags=re.DOTALL
                )
        
        # Salva o arquivo corrigido
        nome_arquivo = os.path.basename(arquivo)
        arquivo_corrigido = arquivo.replace('.md', '_CORRIGIDO_V7.md')
        
        with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
            f.write(conteudo)
        
        return {
            'arquivo': nome_arquivo,
            'decisoes_processadas': len(decisoes),
            'patologias_identificadas': sorted(list(todas_patologias)),
            'detalhes_por_decisao': patologias_por_decisao
        }, [arquivo_corrigido]

    def _gerar_relatorio_qualidade(self, resultados: List[Dict]) -> Dict:
        """Gera relatório de qualidade da identificação"""
        
        total_fragmentos = len(resultados)
        fragmentos_com_patologias = sum(1 for r in resultados if r['patologias_identificadas'])
        fragmentos_sem_patologias = total_fragmentos - fragmentos_com_patologias
        
        qualidade = {
            'total_fragmentos': total_fragmentos,
            'fragmentos_com_patologias': fragmentos_com_patologias,
            'fragmentos_sem_patologias': fragmentos_sem_patologias,
            'taxa_identificacao': fragmentos_com_patologias / total_fragmentos * 100 if total_fragmentos > 0 else 0
        }
        
        return qualidade

    def corrigir_todos_fragmentos(self):
        """Corrige todos os fragmentos - VERSÃO CHUNKS"""
        
        print("🔍 INICIANDO CORREÇÃO DE PATOLOGIAS - VERSÃO 7.0 CHUNKS")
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
        
        # Gera relatório de qualidade
        qualidade = self._gerar_relatorio_qualidade(resultados)
        
        # Gera relatório detalhado
        self._gerar_relatorio(resultados, qualidade)
        
        print(f"✅ Processamento concluído!")
        print(f"📊 Fragmentos processados: {qualidade['total_fragmentos']}")
        print(f"🏥 Fragmentos com patologias: {qualidade['fragmentos_com_patologias']}")
        print(f"📈 Taxa de identificação: {qualidade['taxa_identificacao']:.1f}%")
        print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_V7.md")
        print()
        print("🎯 CORREÇÃO FINALIZADA COM SUCESSO!")

    def _gerar_relatorio(self, resultados: List[Dict], qualidade: Dict):
        """Gera relatório detalhado - VERSÃO CHUNKS"""
        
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
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO 7.0 CHUNKS

## 📊 RESUMO GERAL

- **Total de Fragmentos Processados:** {total_fragmentos}
- **Fragmentos com Patologias:** {qualidade['fragmentos_com_patologias']}
- **Fragmentos sem Patologias:** {qualidade['fragmentos_sem_patologias']}
- **Taxa de Identificação:** {qualidade['taxa_identificacao']:.1f}%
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
        with open("RELATORIO_CORRECAO_PATOLOGIAS_V7.md", 'w', encoding='utf-8') as f:
            f.write(relatorio)

if __name__ == "__main__":
    corretor = CorretorPatologiasFragmentosV7("legal/Analise INSS - BPC/fragmentos")
    corretor.corrigir_todos_fragmentos() 