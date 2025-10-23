#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
VERSÃO 8.0 - Com análise por chunks menores e validação específica dos fragmentos
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosV8:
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
            'esclerose': ['esclerose', 'esclerose múltipla', 'esclerose lateral amiotrófica'],
            'esquizofrenia': ['esquizofrenia', 'esquizofrênico'],
            'deficiência auditiva': ['deficiência auditiva', 'surdez', 'surdo']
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
            r'portador[ao].*de.*desde.*anos',
            r'examinado.*portador[ao].*de',
            r'paciente.*portador[ao].*de',
            r'histórico.*portador[ao].*de',
            r'diagnóstico.*portador[ao].*de'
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

    def _dividir_em_chunks_menores(self, texto: str, tamanho_chunk: int = 200) -> List[str]:
        """Divide o texto em chunks ainda menores para análise mais precisa"""
        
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
        palavras_requerente = ['autora', 'autor', 'requerente', 'parte autora', 'laudo', 'perícia', 'atestou', 'constatou', 'examinado', 'paciente', 'histórico', 'diagnóstico']
        
        # Palavras que indicam que é citação/exemplo
        palavras_citacao = ['jurisprudência', 'precedente', 'outro caso', 'exemplo', 'art.', 'lei', 'fundamentação', 'ementa']
        
        # Verifica se há palavras de requerente
        tem_requerente = any(palavra in chunk_lower for palavra in palavras_requerente)
        
        # Verifica se há palavras de citação
        tem_citacao = any(palavra in chunk_lower for palavra in palavras_citacao)
        
        # Só considera se tem requerente E não tem citação
        return tem_requerente and not tem_citacao

    def _identificar_patologias_requerente(self, texto: str) -> Set[str]:
        """Identifica patologias que realmente se referem ao requerente - VERSÃO CHUNKS MENORES"""
        patologias_identificadas = set()
        
        # Divide o texto em chunks menores
        chunks = self._dividir_em_chunks_menores(texto, tamanho_chunk=200)
        
        # Analisa cada chunk isoladamente
        for chunk in chunks:
            patologias_chunk = self._analisar_chunk_isoladamente(chunk)
            patologias_identificadas.update(patologias_chunk)
        
        return patologias_identificadas

    def _extrair_informacoes_completas(self, decisao: str) -> Dict:
        """Extrai informações completas da decisão para o sumário executivo"""
        
        info = {
            'relator': '',
            'tribunal': '',
            'recorrente': '',
            'recorrido': '',
            'tipo_beneficio': '',
            'data_pedido': '',
            'resultado_recurso': '',
            'decisao_final': '',
            'palavras_chave': '',
            'tempo_duracao': '',
            'processo': '',
            'patologias': set()
        }
        
        # Extrai patologias
        info['patologias'] = self._identificar_patologias_requerente(decisao)
        
        # Extrai outras informações usando regex
        relator_match = re.search(r'RELATOR[:\s]*([^,\n]+)', decisao, re.IGNORECASE)
        if relator_match:
            info['relator'] = relator_match.group(1).strip()
        
        tribunal_match = re.search(r'Tribunal[:\s]*([^,\n]+)', decisao, re.IGNORECASE)
        if tribunal_match:
            info['tribunal'] = tribunal_match.group(1).strip()
        
        # Extrai data do pedido
        data_match = re.search(r'(\d{2}/\d{2}/\d{4})', decisao)
        if data_match:
            info['data_pedido'] = data_match.group(1)
        
        # Extrai resultado do recurso
        if 'provido' in decisao.lower():
            info['resultado_recurso'] = 'Provido'
        elif 'improvido' in decisao.lower():
            info['resultado_recurso'] = 'Improvido'
        
        # Extrai decisão final
        if 'concedido' in decisao.lower():
            info['decisao_final'] = 'Benefício concedido'
        elif 'negado' in decisao.lower():
            info['decisao_final'] = 'Benefício negado'
        
        # Extrai tempo de duração
        tempo_match = re.search(r'(\d+)\s*ano\(s\)\s*e\s*(\d+)\s*mes\(es\)', decisao)
        if tempo_match:
            info['tempo_duracao'] = f"{tempo_match.group(1)} ano(s) e {tempo_match.group(2)} mes(es)"
        
        # Extrai número do processo
        processo_match = re.search(r'(\d{4,}[-.]\d{2,}[-.]\d{4,}[-.]\d{2,}[-.]\d{2,})', decisao)
        if processo_match:
            info['processo'] = processo_match.group(1)
        
        return info

    def _corrigir_fragmento(self, arquivo: str) -> Tuple[Dict, List[str]]:
        """Corrige um fragmento específico - VERSÃO CHUNKS MENORES"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica as decisões no fragmento
        decisoes = re.findall(r'## DECISÃO \d+.*?(?=## DECISÃO \d+|$)', conteudo, re.DOTALL)
        
        patologias_por_decisao = {}
        todas_patologias = set()
        informacoes_completas = {}
        
        for i, decisao in enumerate(decisoes, 1):
            # Extrai informações completas
            info = self._extrair_informacoes_completas(decisao)
            informacoes_completas[f'DECISÃO {i}'] = info
            
            # Identifica patologias que realmente se referem ao requerente
            patologias = info['patologias']
            
            if patologias:
                patologias_por_decisao[f'DECISÃO {i}'] = sorted(list(patologias))
                todas_patologias.update(patologias)
        
        # Atualiza o sumário executivo com informações mais completas
        for decisao_nome, info in informacoes_completas.items():
            # Encontra a seção do sumário executivo
            padrao = rf'## {decisao_nome}.*?### 📋 SUMÁRIO EXECUTIVO.*?(?=\n##|\n---)'
            match = re.search(padrao, conteudo, re.DOTALL)
            
            if match:
                # Cria novo sumário executivo mais completo
                novo_sumario = f"""### 📋 SUMÁRIO EXECUTIVO - {decisao_nome}

- **Relator(a):** {info['relator']}
- **Tribunal:** {info['tribunal']}
- **Recorrente:** {info['recorrente']}
- **Recorrido(a):** {info['recorrido']}
- **Tipo de Benefício:** {info['tipo_beneficio']}
- **Patologia Identificada:** {', '.join(sorted(info['patologias'])) if info['patologias'] else 'Nenhuma'}
- **Data do Pedido Administrativo:** {info['data_pedido']}
- **Resultado do Recurso:** {info['resultado_recurso']}
- **Decisão Final:** {info['decisao_final']}
- **Palavras-chave:** {info['palavras_chave']}

---
- **Tempo de Duração:** {info['tempo_duracao']}
 - Processo: {info['processo']}

"""
                
                # Substitui o sumário executivo
                conteudo = re.sub(
                    rf'### 📋 SUMÁRIO EXECUTIVO.*?(?=\n##|\n---)',
                    novo_sumario,
                    conteudo,
                    flags=re.DOTALL
                )
        
        # Salva o arquivo corrigido
        nome_arquivo = os.path.basename(arquivo)
        arquivo_corrigido = arquivo.replace('.md', '_CORRIGIDO_V8.md')
        
        with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
            f.write(conteudo)
        
        return {
            'arquivo': nome_arquivo,
            'decisoes_processadas': len(decisoes),
            'patologias_identificadas': sorted(list(todas_patologias)),
            'detalhes_por_decisao': patologias_por_decisao,
            'informacoes_completas': informacoes_completas
        }, [arquivo_corrigido]

    def _validar_fragmentos_especificos(self, fragmentos_especificos: List[str]) -> Dict:
        """Valida especificamente os fragmentos mencionados"""
        
        resultados_validacao = {}
        
        for fragmento in fragmentos_especificos:
            # Tenta diferentes padrões de nome de arquivo
            possiveis_arquivos = [
                os.path.join(self.diretorio_fragmentos, f"{fragmento}_CORRIGIDO_V5_CORRIGIDO_V7.md"),
                os.path.join(self.diretorio_fragmentos, f"{fragmento}_decisoes_CORRIGIDO_V5_CORRIGIDO_V7.md"),
                os.path.join(self.diretorio_fragmentos, f"{fragmento}_decisoes_CORRIGIDO_V5.md"),
                os.path.join(self.diretorio_fragmentos, f"{fragmento}_decisoes.md")
            ]
            
            arquivo_encontrado = None
            for arquivo_path in possiveis_arquivos:
                if os.path.exists(arquivo_path):
                    arquivo_encontrado = arquivo_path
                    break
            
            if arquivo_encontrado:
                print(f"🔍 Validando fragmento específico: {fragmento}")
                
                with open(arquivo_encontrado, 'r', encoding='utf-8') as f:
                    conteudo = f.read()
                
                # Identifica as decisões
                decisoes = re.findall(r'## DECISÃO \d+.*?(?=## DECISÃO \d+|$)', conteudo, re.DOTALL)
                
                validacao_fragmento = {
                    'total_decisoes': len(decisoes),
                    'decisoes_com_patologias': 0,
                    'patologias_identificadas': set(),
                    'detalhes_decisoes': {}
                }
                
                for i, decisao in enumerate(decisoes, 1):
                    # Analisa com chunks menores
                    patologias = self._identificar_patologias_requerente(decisao)
                    
                    if patologias:
                        validacao_fragmento['decisoes_com_patologias'] += 1
                        validacao_fragmento['patologias_identificadas'].update(patologias)
                        validacao_fragmento['detalhes_decisoes'][f'DECISÃO {i}'] = sorted(list(patologias))
                
                resultados_validacao[fragmento] = validacao_fragmento
                
                print(f"  ✅ {validacao_fragmento['decisoes_com_patologias']}/{validacao_fragmento['total_decisoes']} decisões com patologias")
                print(f"  🏥 Patologias: {', '.join(sorted(validacao_fragmento['patologias_identificadas']))}")
            else:
                print(f"❌ Fragmento {fragmento} não encontrado! Tentou:")
                for arquivo_path in possiveis_arquivos:
                    print(f"    - {arquivo_path}")
        
        return resultados_validacao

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
        """Corrige todos os fragmentos - VERSÃO CHUNKS MENORES"""
        
        print("🔍 INICIANDO CORREÇÃO DE PATOLOGIAS - VERSÃO 8.0 CHUNKS MENORES")
        print("=" * 70)
        
        # Lista todos os fragmentos V7
        fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, "*_CORRIGIDO_V5_CORRIGIDO_V7.md"))
        
        if not fragmentos:
            print("❌ Nenhum fragmento V7 encontrado!")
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
        
        # Valida fragmentos específicos
        fragmentos_especificos = ['fragmento_009', 'fragmento_019', 'fragmento_022', 'fragmento_031', 'fragmento_035', 'fragmento_037', 'fragmento_038', 'fragmento_040', 'fragmento_047']
        
        print("\n🔍 VALIDANDO FRAGMENTOS ESPECÍFICOS")
        print("=" * 50)
        
        resultados_validacao = self._validar_fragmentos_especificos(fragmentos_especificos)
        
        # Gera relatório de qualidade
        qualidade = self._gerar_relatorio_qualidade(resultados)
        
        # Gera relatório detalhado
        self._gerar_relatorio(resultados, qualidade, resultados_validacao)
        
        print(f"\n✅ Processamento concluído!")
        print(f"📊 Fragmentos processados: {qualidade['total_fragmentos']}")
        print(f"🏥 Fragmentos com patologias: {qualidade['fragmentos_com_patologias']}")
        print(f"📈 Taxa de identificação: {qualidade['taxa_identificacao']:.1f}%")
        print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_V8.md")
        print()
        print("🎯 CORREÇÃO FINALIZADA COM SUCESSO!")

    def _gerar_relatorio(self, resultados: List[Dict], qualidade: Dict, resultados_validacao: Dict):
        """Gera relatório detalhado - VERSÃO CHUNKS MENORES"""
        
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
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO 8.0 CHUNKS MENORES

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
        
        relatorio += "\n## 🔍 VALIDAÇÃO DOS FRAGMENTOS ESPECÍFICOS\n\n"
        
        # Adiciona validação dos fragmentos específicos
        for fragmento, validacao in resultados_validacao.items():
            relatorio += f"### {fragmento}\n"
            relatorio += f"- **Total de Decisões:** {validacao['total_decisoes']}\n"
            relatorio += f"- **Decisões com Patologias:** {validacao['decisoes_com_patologias']}\n"
            relatorio += f"- **Patologias Identificadas:** {', '.join(sorted(validacao['patologias_identificadas']))}\n"
            relatorio += f"- **Detalhes por Decisão:**\n"
            
            for decisao, patologias in validacao['detalhes_decisoes'].items():
                relatorio += f"  - {decisao}: {', '.join(patologias)}\n"
            
            relatorio += "\n"
        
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
        with open("RELATORIO_CORRECAO_PATOLOGIAS_V8.md", 'w', encoding='utf-8') as f:
            f.write(relatorio)

if __name__ == "__main__":
    corretor = CorretorPatologiasFragmentosV8("legal/Analise INSS - BPC/fragmentos")
    corretor.corrigir_todos_fragmentos() 