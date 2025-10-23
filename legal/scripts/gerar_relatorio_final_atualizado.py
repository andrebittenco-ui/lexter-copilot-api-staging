#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar o relatório final atualizado considerando todos os fragmentos (01 a 47)
Estrutura igual ao RELATORIO_FINAL_ATUALIZADO.md
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any
from collections import Counter, defaultdict
from datetime import datetime

class GeradorRelatorioFinalAtualizado:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos", arquivo_saida: str = "legal/Analise INSS - BPC/RELATORIO_FINAL_ATUALIZADO.md"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        self.arquivo_saida = Path(arquivo_saida)
        self.decisoes = []
        self.estatisticas = {
            'total': 0,
            'providos': 0,
            'improvidos': 0,
            'nao_identificados': 0,
            'bpc_deficiencia': 0,
            'bpc_idoso': 0,
            'nao_identificado_tipo': 0
        }
        self.patologias_providas = []
        self.fundamentacoes = []
        self.tempos_duracao = []

    def extrair_infos_sumario(self, texto: str) -> Dict[str, str]:
        info = {
            'processo': '',
            'relator': '',
            'tribunal': '',
            'resultado': '',
            'tipo_beneficio': '',
            'patologia': '',
            'tempo_duracao': '',
            'fundamentacao': ''
        }
        # Processo
        m = re.search(r'Processo:\s*([\d\-\.\/]+)', texto)
        if m:
            info['processo'] = m.group(1)
        # Relator
        m = re.search(r'Relator\(a\):\s*([^\n]+)', texto)
        if m:
            info['relator'] = m.group(1).strip()
        # Tribunal
        m = re.search(r'Tribunal:\s*([^\n]+)', texto)
        if m:
            info['tribunal'] = m.group(1).strip()
        # Resultado
        m = re.search(r'Resultado do Recurso:\s*([^\n]+)', texto)
        if m:
            info['resultado'] = m.group(1).strip().upper()
        # Tipo benefício
        m = re.search(r'Tipo de Benefício:\s*([^\n]+)', texto)
        if m:
            info['tipo_beneficio'] = m.group(1).strip()
        # Tempo de duração
        m = re.search(r'Tempo de Duração:\s*([^\n]+)', texto)
        if m:
            info['tempo_duracao'] = m.group(1).strip()
        # Fundamentação
        m = re.search(r'Fundamentação Principal:\s*([^\n]+)', texto)
        if m:
            info['fundamentacao'] = m.group(1).strip()
        # Patologia (busca por palavras-chave)
        pat = re.search(r'(autismo|cegueira|depressão|amputação|neoplasia|diabetes|epilepsia|paralisia|síndrome de down|câncer|TEA|esclerose|surdez)', texto, re.I)
        if pat:
            info['patologia'] = pat.group(1).capitalize()
        return info

    def processar_fragmentos(self):
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        for frag in fragmentos:
            with open(frag, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            decisoes = re.split(r'## DECISÃO \d+', conteudo)
            for dec in decisoes[1:]:
                sumario = re.search(r'### Sumário Executivo[\s\S]+?---', dec)
                if sumario:
                    info = self.extrair_infos_sumario(sumario.group(0))
                    self.decisoes.append(info)

    def calcular_estatisticas(self):
        for info in self.decisoes:
            self.estatisticas['total'] += 1
            if info['resultado'] == 'PROVIDO':
                self.estatisticas['providos'] += 1
                if info['patologia']:
                    self.patologias_providas.append(info['patologia'])
            elif info['resultado'] == 'IMPROVIDO':
                self.estatisticas['improvidos'] += 1
            else:
                self.estatisticas['nao_identificados'] += 1
            if info['tipo_beneficio'].lower().startswith('bpc def'):
                self.estatisticas['bpc_deficiencia'] += 1
            elif info['tipo_beneficio'].lower().startswith('bpc idoso'):
                self.estatisticas['bpc_idoso'] += 1
            else:
                self.estatisticas['nao_identificado_tipo'] += 1
            if info['fundamentacao']:
                self.fundamentacoes.append(info['fundamentacao'])
            if info['tempo_duracao']:
                self.tempos_duracao.append(info['tempo_duracao'])

    def gerar_relatorio(self):
        total = self.estatisticas['total']
        prov = self.estatisticas['providos']
        impr = self.estatisticas['improvidos']
        nident = self.estatisticas['nao_identificados']
        bpc_def = self.estatisticas['bpc_deficiencia']
        bpc_idoso = self.estatisticas['bpc_idoso']
        bpc_ni = self.estatisticas['nao_identificado_tipo']
        pct_prov = prov / total * 100 if total else 0
        pct_impr = impr / total * 100 if total else 0
        pct_ni = nident / total * 100 if total else 0
        pct_def = bpc_def / total * 100 if total else 0
        pct_idoso = bpc_idoso / total * 100 if total else 0
        pct_ni_tipo = bpc_ni / total * 100 if total else 0
        pat_counter = Counter(self.patologias_providas)
        top_pats = pat_counter.most_common(10)
        tempo_medio = self.calcular_tempo_medio()
        data_hoje = datetime.now().strftime('%d/%m/%Y')
        rel = f"""# RELATÓRIO FINAL ATUALIZADO - BPC/LOAS

**Data do relatório:** {data_hoje}

## 1. DADOS GERAIS
- **Total de decisões analisadas:** {total}
- **Decisões procedentes:** {prov} ({pct_prov:.1f}%)
- **Decisões improcedentes:** {impr} ({pct_impr:.1f}%)
- **Não identificadas:** {nident} ({pct_ni:.1f}%)

## 2. DISTRIBUIÇÃO POR TIPO DE BENEFÍCIO
- **BPC por Deficiência:** {bpc_def} ({pct_def:.1f}%)
- **BPC por Idoso:** {bpc_idoso} ({pct_idoso:.1f}%)
- **Não identificado:** {bpc_ni} ({pct_ni_tipo:.1f}%)

## 3. PATOLOGIAS MAIS FREQUENTES (CASOS PROCEDENTES)
"""
        for i, (pat, qtd) in enumerate(top_pats, 1):
            rel += f"{i}. **{pat}** - {qtd} casos\n"
        rel += f"\n## 4. TEMPO MÉDIO DE DURAÇÃO DOS PROCESSOS\n- **Tempo médio:** {tempo_medio}\n"
        rel += "\n## 5. PRINCIPAIS FUNDAMENTAÇÕES\n"
        fund_counter = Counter(self.fundamentacoes)
        for fund, qtd in fund_counter.most_common(5):
            rel += f"- {fund} ({qtd} casos)\n"
        rel += "\n---\n\n*Relatório gerado automaticamente a partir dos fragmentos 01 a 47.*\n"
        with open(self.arquivo_saida, 'w', encoding='utf-8') as f:
            f.write(rel)
        print(f"✅ Relatório atualizado salvo em: {self.arquivo_saida}")

    def calcular_tempo_medio(self) -> str:
        # Extrai apenas tempos em meses
        meses = []
        for t in self.tempos_duracao:
            m = re.search(r'(\d+)\s*mes', t)
            if m:
                meses.append(int(m.group(1)))
        if meses:
            media = sum(meses) / len(meses)
            return f"{media:.1f} meses"
        return "Não calculado"

def main():
    gerador = GeradorRelatorioFinalAtualizado()
    gerador.processar_fragmentos()
    gerador.calcular_estatisticas()
    gerador.gerar_relatorio()

if __name__ == "__main__":
    main()