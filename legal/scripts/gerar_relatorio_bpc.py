#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar relatório completo das decisões BPC/LOAS
Analisa todos os fragmentos e gera estatísticas detalhadas
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class AnalisadorDecisoesBPC:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        self.decisoes = []
        self.estatisticas = {
            'total': 0,
            'procedentes': 0,
            'improcedentes': 0,
            'bpc_deficiencia': 0,
            'bpc_idoso': 0,
            'patologias': {},
            'fundamentacoes': []
        }
    
    def analisar_fragmentos(self):
        """Analisa todos os fragmentos para extrair dados das decisões"""
        for arquivo in self.pasta_fragmentos.glob("fragmento_*.md"):
            if arquivo.name == "INDICE_FRAGMENTOS.md":
                continue
                
            print(f"Analisando: {arquivo.name}")
            self.analisar_fragmento(arquivo)
    
    def analisar_fragmento(self, arquivo: Path):
        """Analisa um fragmento específico"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide em decisões individuais
        decisoes = re.split(r'## DECISÃO \d+ - Processo:', conteudo)
        
        for decisao in decisoes[1:]:  # Pula o primeiro que é cabeçalho
            self.analisar_decisao(decisao)
    
    def analisar_decisao(self, texto_decisao: str):
        """Analisa uma decisão individual"""
        decisao = {
            'procedente': False,
            'tipo': None,  # 'deficiencia' ou 'idoso'
            'patologia': None,
            'fundamentacao': None,
            'processo': None
        }
        
        # Extrair número do processo
        processo_match = re.search(r'(\d{4,}-\d{2}\.\d{4}\.\d{2}\.\d{2}\.\d{2})', texto_decisao)
        if processo_match:
            decisao['processo'] = processo_match.group(1)
        
        # Verificar se é procedente
        if any(termo in texto_decisao.upper() for termo in ['PROVIDO', 'PROCEDENTE', 'FAVORÁVEL', 'CONCEDIDO', 'DEFERIDO']):
            decisao['procedente'] = True
            self.estatisticas['procedentes'] += 1
        else:
            self.estatisticas['improcedentes'] += 1
        
        # Identificar tipo (deficiência ou idoso)
        if any(termo in texto_decisao.lower() for termo in ['deficiência', 'deficiente', 'impedimento de longo prazo']):
            decisao['tipo'] = 'deficiencia'
            if decisao['procedente']:
                self.estatisticas['bpc_deficiencia'] += 1
        elif any(termo in texto_decisao.lower() for termo in ['65 anos', 'idoso', 'idade avançada']):
            decisao['tipo'] = 'idoso'
            if decisao['procedente']:
                self.estatisticas['bpc_idoso'] += 1
        
        # Extrair patologia (apenas para casos de deficiência procedentes)
        if decisao['procedente'] and decisao['tipo'] == 'deficiencia':
            patologia = self.extrair_patologia(texto_decisao)
            if patologia:
                decisao['patologia'] = patologia
                if patologia not in self.estatisticas['patologias']:
                    self.estatisticas['patologias'][patologia] = 0
                self.estatisticas['patologias'][patologia] += 1
        
        # Extrair fundamentação (apenas para casos procedentes)
        if decisao['procedente']:
            fundamentacao = self.extrair_fundamentacao(texto_decisao)
            if fundamentacao:
                decisao['fundamentacao'] = fundamentacao
                self.estatisticas['fundamentacoes'].append({
                    'processo': decisao['processo'],
                    'tipo': decisao['tipo'],
                    'patologia': decisao['patologia'],
                    'fundamentacao': fundamentacao
                })
        
        self.decisoes.append(decisao)
        self.estatisticas['total'] += 1
    
    def extrair_patologia(self, texto: str) -> str:
        """Extrai a patologia da decisão"""
        # Padrões para identificar patologias
        padroes = [
            r'CID F84\.0[^0-9]*Autismo infantil',
            r'CID F84\.5[^0-9]*Síndrome de Asperger',
            r'CID F84[^0-9]*Transtorno do Espectro Autista',
            r'CID F71[^0-9]*Retardo mental moderado',
            r'CID F41[^0-9]*Transtorno ansioso/depressivo',
            r'CID G40[^0-9]*Epilepsia',
            r'CID C508[^0-9]*Neoplasia mamária',
            r'epilepsia[^.]*desde os \d+ meses',
            r'diabetes[^.]*insulinodependente',
            r'depressão[^.]*e TDAH',
            r'autismo[^.]*infantil',
            r'neoplasia[^.]*mamária',
            r'amputação[^.]*da perna',
            r'paralisia[^.]*irreversível',
            r'cegueira[^.]*',
            r'surdez[^.]*',
            r'síndrome de Down[^.]*'
        ]
        
        for padrao in padroes:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                return match.group(0).strip()
        
        return None
    
    def extrair_fundamentacao(self, texto: str) -> str:
        """Extrai a fundamentação do magistrado sobre a deficiência"""
        # Busca por trechos que fundamentam o reconhecimento da deficiência
        padroes_fundamentacao = [
            r'impedimento de longo prazo[^.]*incontroverso',
            r'deficiência[^.]*comprovada',
            r'incapacidade[^.]*total e permanente',
            r'laudo médico[^.]*atestou',
            r'perícia médica[^.]*constatou',
            r'diagnóstico[^.]*confirmado',
            r'requisito deficiência[^.]*incontroverso'
        ]
        
        for padrao in padroes_fundamentacao:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                return match.group(0).strip()
        
        return None
    
    def gerar_relatorio(self) -> str:
        """Gera o relatório completo"""
        relatorio = f"""
# RELATÓRIO DE ANÁLISE DAS DECISÕES BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Total de Decisões Analisadas:** {self.estatisticas['total']}

### 🎯 DISTRIBUIÇÃO POR RESULTADO
- **Decisões Procedentes:** {self.estatisticas['procedentes']} ({self.estatisticas['procedentes']/self.estatisticas['total']*100:.1f}%)
- **Decisões Improcedentes:** {self.estatisticas['improcedentes']} ({self.estatisticas['improcedentes']/self.estatisticas['total']*100:.1f}%)

### 👥 DISTRIBUIÇÃO POR TIPO DE BENEFICIÁRIO (CASOS PROCEDENTES)
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} ({self.estatisticas['bpc_deficiencia']/self.estatisticas['procedentes']*100:.1f}% dos procedentes)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} ({self.estatisticas['bpc_idoso']/self.estatisticas['procedentes']*100:.1f}% dos procedentes)

## 🏥 PATOLOGIAS IDENTIFICADAS (CASOS PROCEDENTES - DEFICIÊNCIA)

"""
        
        if self.estatisticas['patologias']:
            for patologia, quantidade in sorted(self.estatisticas['patologias'].items(), key=lambda x: x[1], reverse=True):
                relatorio += f"- **{patologia}:** {quantidade} caso(s)\n"
        else:
            relatorio += "- Nenhuma patologia específica identificada nos casos procedentes\n"
        
        relatorio += f"""
## 📝 FUNDAMENTAÇÕES DOS MAGISTRADOS

### CASOS DE DEFICIÊNCIA PROCEDENTES
"""
        
        for fund in self.estatisticas['fundamentacoes']:
            if fund['tipo'] == 'deficiencia':
                relatorio += f"""
**Processo:** {fund['processo']}
**Patologia:** {fund['patologia'] or 'Não especificada'}
**Fundamentação:** {fund['fundamentacao']}

---
"""
        
        relatorio += f"""
### CASOS DE IDOSO PROCEDENTES
"""
        
        for fund in self.estatisticas['fundamentacoes']:
            if fund['tipo'] == 'idoso':
                relatorio += f"""
**Processo:** {fund['processo']}
**Fundamentação:** {fund['fundamentacao']}

---
"""
        
        # Calcular taxas de sucesso com proteção contra divisão por zero
        total_deficiencia = sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')
        total_idoso = sum(1 for d in self.decisoes if d['tipo'] == 'idoso')
        
        taxa_deficiencia = (self.estatisticas['bpc_deficiencia']/total_deficiencia*100) if total_deficiencia > 0 else 0
        taxa_idoso = (self.estatisticas['bpc_idoso']/total_idoso*100) if total_idoso > 0 else 0
        
        relatorio += f"""
## 📈 ANÁLISE ESTATÍSTICA

### Taxa de Sucesso por Categoria
- **Deficiência:** {self.estatisticas['bpc_deficiencia']} de {total_deficiencia} casos ({taxa_deficiencia:.1f}% de sucesso)
- **Idoso:** {self.estatisticas['bpc_idoso']} de {total_idoso} casos ({taxa_idoso:.1f}% de sucesso)

### Principais Observações
1. **Documentação médica robusta** é fundamental para casos de deficiência
2. **Laudos periciais detalhados** aumentam significativamente as chances de aprovação
3. **CIDs específicos** são essenciais para o reconhecimento da deficiência
4. **Miserabilidade** continua sendo o critério mais discutido nos casos
5. **Análise caso a caso** prevalece sobre critérios objetivos rígidos

---
*Relatório gerado automaticamente em {Path().cwd()}*
"""
        
        return relatorio

def main():
    analisador = AnalisadorDecisoesBPC()
    print("🔍 Iniciando análise dos fragmentos...")
    analisador.analisar_fragmentos()
    
    print("📊 Gerando relatório...")
    relatorio = analisador.gerar_relatorio()
    
    # Salvar relatório
    arquivo_relatorio = Path("legal/Analise INSS - BPC/RELATORIO_BPC.md")
    with open(arquivo_relatorio, 'w', encoding='utf-8') as f:
        f.write(relatorio)
    
    print(f"✅ Relatório salvo em: {arquivo_relatorio}")
    print("\n" + "="*80)
    print(relatorio)

if __name__ == "__main__":
    main() 