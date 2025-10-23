#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar relatório final atualizado com base nos fragmentos de decisões BPC/LOAS
"""

import os
import re
import glob
from collections import defaultdict, Counter
from datetime import datetime
import json

class AnalisadorFragmentos:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        self.decisoes = []
        self.estatisticas = {
            'total_decisoes': 0,
            'procedentes': 0,
            'improcedentes': 0,
            'nao_identificadas': 0,
            'bpc_deficiencia': 0,
            'bpc_idoso': 0,
            'nao_identificado_tipo': 0,
            'patologias': Counter(),
            'tempos_duracao': [],
            'fundamentacoes': []
        }
    
    def extrair_informacoes_decisao(self, conteudo):
        """Extrai informações básicas de uma decisão"""
        decisao = {
            'procedente': False,
            'tipo_beneficio': 'Não identificado',
            'patologias': [],
            'tempo_duracao': None,
            'fundamentacao': '',
            'processo': '',
            'relator': '',
            'tribunal': ''
        }
        
        # Verificar se é procedente
        if any(palavra in conteudo.lower() for palavra in ['procedente', 'provido', 'benefício concedido', 'deferido']):
            decisao['procedente'] = True
        
        # Extrair tipo de benefício
        if 'pessoa com deficiência' in conteudo.lower() or 'deficiência' in conteudo.lower():
            decisao['tipo_beneficio'] = 'BPC por Deficiência'
        elif 'idoso' in conteudo.lower() or 'idade' in conteudo.lower():
            decisao['tipo_beneficio'] = 'BPC por Idoso'
        
        # Extrair patologias
        patologias_comuns = [
            'autismo', 'cegueira', 'depressão', 'amputação', 'neoplasia', 'diabetes',
            'epilepsia', 'paralisia', 'parkinson', 'tdah', 'esquizofrenia', 'espondilolistese',
            'escoliose', 'espondilose', 'lesões do ombro', 'hiv', 'câncer', 'tumor'
        ]
        
        for patologia in patologias_comuns:
            if patologia in conteudo.lower():
                decisao['patologias'].append(patologia)
        
        # Extrair número do processo
        processo_match = re.search(r'\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}', conteudo)
        if processo_match:
            decisao['processo'] = processo_match.group()
        
        # Extrair relator
        relator_match = re.search(r'RELATOR[:\s]+([^,\n]+)', conteudo, re.IGNORECASE)
        if relator_match:
            decisao['relator'] = relator_match.group(1).strip()
        
        # Extrair tribunal
        tribunal_match = re.search(r'Tribunal[:\s]+([^,\n]+)', conteudo, re.IGNORECASE)
        if tribunal_match:
            decisao['tribunal'] = tribunal_match.group(1).strip()
        
        return decisao
    
    def analisar_fragmentos(self):
        """Analisa todos os fragmentos de decisões"""
        fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md'))
        
        for fragmento in sorted(fragmentos):
            print(f"Analisando: {os.path.basename(fragmento)}")
            
            with open(fragmento, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Dividir em decisões individuais
            decisoes_fragmento = self.dividir_decisoes(conteudo)
            
            for decisao_conteudo in decisoes_fragmento:
                if len(decisao_conteudo.strip()) > 100:  # Filtrar conteúdo muito pequeno
                    decisao_info = self.extrair_informacoes_decisao(decisao_conteudo)
                    self.decisoes.append(decisao_info)
                    self.atualizar_estatisticas(decisao_info)
    
    def dividir_decisoes(self, conteudo):
        """Divide o conteúdo em decisões individuais"""
        # Dividir por marcadores de decisão
        divisores = [
            '## DECISÃO',
            '### 📋 SUMÁRIO EXECUTIVO',
            '---',
            'Acórdão',
            'PODER JUDICIÁRIO'
        ]
        
        partes = [conteudo]
        for divisor in divisores:
            novas_partes = []
            for parte in partes:
                if divisor in parte:
                    novas_partes.extend(parte.split(divisor))
                else:
                    novas_partes.append(parte)
            partes = novas_partes
        
        return [parte.strip() for parte in partes if len(parte.strip()) > 50]
    
    def atualizar_estatisticas(self, decisao):
        """Atualiza as estatísticas com base na decisão"""
        self.estatisticas['total_decisoes'] += 1
        
        if decisao['procedente']:
            self.estatisticas['procedentes'] += 1
        else:
            self.estatisticas['improcedentes'] += 1
        
        if decisao['tipo_beneficio'] == 'BPC por Deficiência':
            self.estatisticas['bpc_deficiencia'] += 1
        elif decisao['tipo_beneficio'] == 'BPC por Idoso':
            self.estatisticas['bpc_idoso'] += 1
        else:
            self.estatisticas['nao_identificado_tipo'] += 1
        
        # Contar patologias
        for patologia in decisao['patologias']:
            self.estatisticas['patologias'][patologia] += 1
    
    def calcular_percentuais(self):
        """Calcula percentuais das estatísticas"""
        total = self.estatisticas['total_decisoes']
        if total == 0:
            return
        
        self.estatisticas['percentual_procedentes'] = (self.estatisticas['procedentes'] / total) * 100
        self.estatisticas['percentual_improcedentes'] = (self.estatisticas['improcedentes'] / total) * 100
        self.estatisticas['percentual_bpc_deficiencia'] = (self.estatisticas['bpc_deficiencia'] / total) * 100
        self.estatisticas['percentual_bpc_idoso'] = (self.estatisticas['bpc_idoso'] / total) * 100
    
    def gerar_relatorio(self):
        """Gera o relatório final em markdown"""
        self.calcular_percentuais()
        
        relatorio = f"""# RELATÓRIO FINAL ATUALIZADO - BPC/LOAS

**Data do relatório:** {datetime.now().strftime('%d/%m/%Y')}

## 1. DADOS GERAIS
- **Total de decisões analisadas:** {self.estatisticas['total_decisoes']}
- **Decisões procedentes:** {self.estatisticas['procedentes']} ({self.estatisticas.get('percentual_procedentes', 0):.1f}%)
- **Decisões improcedentes:** {self.estatisticas['improcedentes']} ({self.estatisticas.get('percentual_improcedentes', 0):.1f}%)
- **Não identificadas:** {self.estatisticas['nao_identificadas']} ({self.estatisticas.get('percentual_nao_identificadas', 0):.1f}%)

## 2. DISTRIBUIÇÃO POR TIPO DE BENEFÍCIO
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} ({self.estatisticas.get('percentual_bpc_deficiencia', 0):.1f}%)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} ({self.estatisticas.get('percentual_bpc_idoso', 0):.1f}%)
- **Não identificado:** {self.estatisticas['nao_identificado_tipo']} ({self.estatisticas.get('percentual_nao_identificado_tipo', 0):.1f}%)

## 3. PATOLOGIAS MAIS FREQUENTES (CASOS PROCEDENTES)

"""
        
        # Adicionar patologias mais frequentes
        patologias_ordenadas = self.estatisticas['patologias'].most_common(10)
        for patologia, quantidade in patologias_ordenadas:
            relatorio += f"- **{patologia.title()}** - {quantidade} casos\n"
        
        relatorio += """
## 4. TEMPO MÉDIO DE DURAÇÃO DOS PROCESSOS
- **Tempo médio:** Não calculado (dados insuficientes)

## 5. PRINCIPAIS FUNDAMENTAÇÕES

### Análise das Decisões Procedentes

"""
        
        # Adicionar exemplos de fundamentações
        decisoes_procedentes = [d for d in self.decisoes if d['procedente']]
        for i, decisao in enumerate(decisoes_procedentes[:5], 1):
            relatorio += f"""
#### **{i}. {', '.join(decisao['patologias']).title() if decisao['patologias'] else 'Patologia não especificada'}**
- **Processo:** {decisao['processo']}
- **Tipo:** {decisao['tipo_beneficio']}
- **Relator:** {decisao['relator']}
- **Tribunal:** {decisao['tribunal']}
- **Fundamentação:** {decisao['fundamentacao'][:200]}... (resumo)

"""
        
        relatorio += f"""
---

*Relatório gerado automaticamente a partir dos fragmentos 01 a 47.*
*Total de fragmentos analisados: {len(glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md')))}*
"""
        
        return relatorio

def main():
    # Configurar diretórios
    diretorio_base = os.path.dirname(os.path.abspath(__file__))
    diretorio_fragmentos = os.path.join(diretorio_base, '..', 'fragmentos')
    arquivo_saida = os.path.join(diretorio_base, '..', 'RELATORIO_FINAL_ATUALIZADO.md')
    
    # Criar analisador
    analisador = AnalisadorFragmentos(diretorio_fragmentos)
    
    print("Iniciando análise dos fragmentos...")
    analisador.analisar_fragmentos()
    
    print("Gerando relatório...")
    relatorio = analisador.gerar_relatorio()
    
    # Salvar relatório
    with open(arquivo_saida, 'w', encoding='utf-8') as f:
        f.write(relatorio)
    
    print(f"Relatório salvo em: {arquivo_saida}")
    print(f"Total de decisões analisadas: {analisador.estatisticas['total_decisoes']}")
    print(f"Decisões procedentes: {analisador.estatisticas['procedentes']}")
    print(f"Decisões improcedentes: {analisador.estatisticas['improcedentes']}")

if __name__ == "__main__":
    main() 