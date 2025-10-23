#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
Versão 2.0 - Baseada na análise real dos fragmentos
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosV2:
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
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade']
        }
        
        # Padrões para identificar trechos sobre o requerente
        self.padroes_requerente = [
            r'parte autora.*?(?:é|está|apresenta|possui|diagnosticada|portadora)',
            r'autor.*?(?:é|está|apresenta|possui|diagnosticada|portador)',
            r'requerente.*?(?:é|está|apresenta|possui|diagnosticada|portador)',
            r'periciado.*?(?:é|está|apresenta|possui|diagnosticada|portador)',
            r'laudo.*?(?:conclui|atestou|diagnosticou).*?(?:que|ser)',
            r'perícia.*?(?:constatou|verificou|atestou).*?(?:que|ser)',
            r'atesta.*?(?:que|ser).*?(?:portador|portadora)',
            r'constatado.*?(?:que|ser).*?(?:portador|portadora)',
            r'diagnóstico.*?(?:de|com).*?(?:portador|portadora)',
            r'CID.*?(?:F\d+|M\d+).*?(?:portador|portadora)',
            r'portador.*?(?:de|com).*?(?:epilepsia|diabetes|depressão|autismo|cegueira)',
            r'portadora.*?(?:de|com).*?(?:epilepsia|diabetes|depressão|autismo|cegueira)'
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
            r'no caso dos autos'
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
            r'critério.*?(?:legal|normativo)'
        ]

    def identificar_patologias_requerente(self, texto: str) -> List[str]:
        """Identifica patologias que realmente se referem ao requerente"""
        patologias_encontradas = []
        
        # Dividir o texto em parágrafos para análise contextual
        paragrafos = texto.split('\n\n')
        
        for paragrafo in paragrafos:
            paragrafo_lower = paragrafo.lower()
            
            # Verificar se o parágrafo se refere ao requerente
            if self._se_refere_ao_requerente(paragrafo_lower):
                # Buscar patologias neste parágrafo
                for patologia, variacoes in self.patologias_comuns.items():
                    for variacao in variacoes:
                        if variacao in paragrafo_lower:
                            patologias_encontradas.append(patologia)
                            break
        
        return list(set(patologias_encontradas))

    def _se_refere_ao_requerente(self, texto: str) -> bool:
        """Verifica se o texto se refere ao requerente"""
        # Verificar padrões de referência ao requerente
        for padrao in self.padroes_requerente:
            if re.search(padrao, texto, re.IGNORECASE):
                return True
        
        # Verificar se NÃO é citação de outras decisões
        for padrao in self.padroes_citacao:
            if re.search(padrao, texto, re.IGNORECASE):
                return False
        
        # Verificar se NÃO é fundamentação legal
        for padrao in self.padroes_fundamentacao:
            if re.search(padrao, texto, re.IGNORECASE):
                return False
        
        return False

    def processar_fragmento(self, arquivo: str) -> Dict:
        """Processa um fragmento específico"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identificar patologias do requerente
        patologias_requerente = self.identificar_patologias_requerente(conteudo)
        
        # Contar todas as menções de patologias (para comparação)
        todas_patologias = []
        for patologia, variacoes in self.patologias_comuns.items():
            for variacao in variacoes:
                if variacao in conteudo.lower():
                    todas_patologias.append(patologia)
        
        return {
            'arquivo': arquivo,
            'patologias_requerente': patologias_requerente,
            'todas_patologias': list(set(todas_patologias)),
            'correcao_aplicada': len(todas_patologias) != len(patologias_requerente)
        }

    def corrigir_fragmento(self, arquivo: str) -> str:
        """Corrige um fragmento específico"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identificar patologias do requerente
        patologias_requerente = self.identificar_patologias_requerente(conteudo)
        
        # Substituir a linha de patologias identificadas
        if patologias_requerente:
            patologias_str = ', '.join(patologias_requerente)
        else:
            patologias_str = 'Nenhuma'
        
        # Substituir a linha de patologias
        padrao_patologia = r'- \*\*Patologia Identificada:\*\* .*'
        nova_linha = f'- **Patologia Identificada:** {patologias_str}'
        
        conteudo_corrigido = re.sub(padrao_patologia, nova_linha, conteudo)
        
        return conteudo_corrigido

    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos"""
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*_decisoes.md'))
        resultados = []
        
        print(f"🔍 Processando {len(arquivos)} fragmentos...")
        
        for arquivo in arquivos:
            resultado = self.processar_fragmento(arquivo)
            resultados.append(resultado)
            
            if resultado['correcao_aplicada']:
                print(f"✅ {os.path.basename(arquivo)}: {len(resultado['todas_patologias'])} → {len(resultado['patologias_requerente'])} patologias")
            else:
                print(f"ℹ️  {os.path.basename(arquivo)}: Sem correção necessária")
        
        return resultados

    def corrigir_todos_fragmentos(self):
        """Corrige todos os fragmentos"""
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*_decisoes.md'))
        arquivos_corrigidos = 0
        
        print(f"🔧 Corrigindo {len(arquivos)} fragmentos...")
        
        for arquivo in arquivos:
            conteudo_corrigido = self.corrigir_fragmento(arquivo)
            
            # Salvar arquivo corrigido
            nome_arquivo = os.path.basename(arquivo)
            nome_corrigido = nome_arquivo.replace('.md', '_CORRIGIDO_V2.md')
            caminho_corrigido = os.path.join(self.diretorio_fragmentos, nome_corrigido)
            
            with open(caminho_corrigido, 'w', encoding='utf-8') as f:
                f.write(conteudo_corrigido)
            
            arquivos_corrigidos += 1
            print(f"✅ {nome_arquivo} → {nome_corrigido}")
        
        return arquivos_corrigidos

    def gerar_relatorio(self, resultados: List[Dict]):
        """Gera relatório detalhado"""
        total_fragmentos = len(resultados)
        fragmentos_corrigidos = sum(1 for r in resultados if r['correcao_aplicada'])
        total_patologias_removidas = sum(
            len(r['todas_patologias']) - len(r['patologias_requerente']) 
            for r in resultados if r['correcao_aplicada']
        )
        
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO 2.0

## 📊 RESUMO EXECUTIVO

- **Total de Fragmentos Processados:** {total_fragmentos}
- **Fragmentos Corrigidos:** {fragmentos_corrigidos}
- **Patologias Removidas (Citações):** {total_patologias_removidas}
- **Taxa de Correção:** {(fragmentos_corrigidos/total_fragmentos)*100:.1f}%

## 🔍 METODOLOGIA APLICADA

### Critérios para Identificação de Patologias do Requerente:
1. **Análise Contextual:** Identificação de trechos que se referem especificamente ao requerente
2. **Padrões de Referência:** Busca por expressões como "parte autora", "autor", "requerente", "periciado"
3. **Exclusão de Citações:** Remoção de patologias mencionadas em citações de outras decisões
4. **Exclusão de Fundamentação:** Remoção de patologias mencionadas em fundamentação legal

### Patrões Identificados:
- **Referência ao Requerente:** "parte autora é portadora de", "autor apresenta", "periciado diagnosticado"
- **Citações:** "outro caso", "jurisprudência", "precedente do STF", "processo nº"
- **Fundamentação:** "art. 20 da Lei", "Constituição Federal", "CPC art."

## 📋 DETALHAMENTO POR FRAGMENTO

"""
        
        for resultado in resultados:
            nome_arquivo = os.path.basename(resultado['arquivo'])
            status = "✅ CORRIGIDO" if resultado['correcao_aplicada'] else "ℹ️ SEM CORREÇÃO"
            
            relatorio += f"""
### {nome_arquivo} - {status}

- **Patologias Identificadas (Requerente):** {', '.join(resultado['patologias_requerente']) if resultado['patologias_requerente'] else 'Nenhuma'}
- **Todas as Menções:** {', '.join(resultado['todas_patologias']) if resultado['todas_patologias'] else 'Nenhuma'}
- **Patologias Removidas:** {len(resultado['todas_patologias']) - len(resultado['patologias_requerente'])}
"""
        
        return relatorio

def main():
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"❌ Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    corretor = CorretorPatologiasFragmentosV2(diretorio_fragmentos)
    
    print("🔍 ANALISANDO FRAGMENTOS...")
    resultados = corretor.processar_todos_fragmentos()
    
    print("\n🔧 APLICANDO CORREÇÕES...")
    arquivos_corrigidos = corretor.corrigir_todos_fragmentos()
    
    print("\n📊 GERANDO RELATÓRIO...")
    relatorio = corretor.gerar_relatorio(resultados)
    
    # Salvar relatório
    with open("RELATORIO_CORRECAO_PATOLOGIAS_V2.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    print(f"\n✅ PROCESSAMENTO CONCLUÍDO!")
    print(f"📁 Fragmentos corrigidos: {arquivos_corrigidos}")
    print(f"📄 Relatório salvo: RELATORIO_CORRECAO_PATOLOGIAS_V2.md")

if __name__ == "__main__":
    main() 