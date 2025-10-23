#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar relatório completo das decisões BPC/LOAS
Analisa todos os fragmentos (parte 1 + parte 2) e gera estatísticas detalhadas
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class AnalisadorCompletoDecisoesBPC:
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
            'fundamentacoes': [],
            'parte1': {'total': 0, 'procedentes': 0, 'improcedentes': 0},
            'parte2': {'total': 0, 'procedentes': 0, 'improcedentes': 0}
        }
    
    def analisar_fragmentos(self):
        """Analisa todos os fragmentos disponíveis"""
        print("🔍 Iniciando análise completa dos fragmentos...")
        
        # Lista todos os fragmentos
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            print(f"Analisando: {fragmento.name}")
            self.analisar_fragmento(fragmento)
        
        print(f"✅ Análise concluída! Total de decisões: {self.estatisticas['total']}")
    
    def analisar_fragmento(self, caminho_fragmento: Path):
        """Analisa um fragmento específico"""
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica se é parte 1 ou parte 2
        numero_fragmento = int(caminho_fragmento.stem.split('_')[1])
        parte = "parte1" if numero_fragmento <= 12 else "parte2"
        
        # Extrai decisões do fragmento
        decisoes_fragmento = self.extrair_decisoes(conteudo, parte)
        self.decisoes.extend(decisoes_fragmento)
        
        # Atualiza estatísticas
        self.estatisticas['total'] += len(decisoes_fragmento)
        self.estatisticas[f'{parte}']['total'] += len(decisoes_fragmento)
        
        for decisao in decisoes_fragmento:
            if decisao['resultado'] == 'procedente':
                self.estatisticas['procedentes'] += 1
                self.estatisticas[f'{parte}']['procedentes'] += 1
                
                if decisao['tipo'] == 'deficiencia':
                    self.estatisticas['bpc_deficiencia'] += 1
                elif decisao['tipo'] == 'idoso':
                    self.estatisticas['bpc_idoso'] += 1
                
                # Registra patologia
                if decisao['patologia']:
                    patologia = decisao['patologia'].lower()
                    self.estatisticas['patologias'][patologia] = self.estatisticas['patologias'].get(patologia, 0) + 1
                
                # Registra fundamentação
                if decisao['fundamentacao']:
                    self.estatisticas['fundamentacoes'].append({
                        'processo': decisao['processo'],
                        'patologia': decisao['patologia'],
                        'fundamentacao': decisao['fundamentacao']
                    })
            else:
                self.estatisticas['improcedentes'] += 1
                self.estatisticas[f'{parte}']['improcedentes'] += 1
    
    def extrair_decisoes(self, conteudo: str, parte: str) -> List[Dict]:
        """Extrai decisões individuais do conteúdo"""
        decisoes = []
        
        # Padrões para identificar decisões
        padroes_decisao = [
            r'## Decisão (\d+)',
            r'RECURSO CÍVEL.*?Nº ([0-9-\.]+)',
            r'REMESSA NECESSÁRIA.*?Nº ([0-9-\.]+)',
            r'APELAÇÃO CÍVEL.*?Nº ([0-9-\.]+)'
        ]
        
        # Divide por decisões
        partes_decisao = re.split(r'## Decisão \d+', conteudo)
        
        for i, parte_decisao in enumerate(partes_decisao[1:], 1):  # Pula primeira parte (cabeçalho)
            decisao = self.analisar_decisao_individual(parte_decisao, i, parte)
            decisoes.append(decisao)
        
        return decisoes
    
    def analisar_decisao_individual(self, conteudo_decisao: str, numero: int, parte: str) -> Dict:
        """Analisa uma decisão individual"""
        decisao = {
            'numero': numero,
            'parte': parte,
            'processo': None,
            'resultado': 'improcedente',
            'tipo': 'deficiencia',
            'patologia': None,
            'fundamentacao': None
        }
        
        # Extrai número do processo
        processo_match = re.search(r'[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]{1}\.[0-9]{2}\.[0-9]{4}', conteudo_decisao)
        if processo_match:
            decisao['processo'] = processo_match.group()
        
        # Identifica resultado
        if re.search(r'PROVIDO|PROCEDENTE|FAVORÁVEL|CONCEDIDO|DEFERIDO', conteudo_decisao, re.IGNORECASE):
            decisao['resultado'] = 'procedente'
        
        # Identifica tipo (deficiência ou idoso)
        if re.search(r'65 anos|idoso|idade avançada|pessoa idosa', conteudo_decisao, re.IGNORECASE):
            decisao['tipo'] = 'idoso'
        
        # Extrai patologia
        patologias = [
            'epilepsia', 'diabetes', 'depressão', 'TDAH', 'autismo', 'TEA', 
            'Transtorno do Espectro Autista', 'esclerose', 'paralisia', 
            'amputação', 'cegueira', 'surdez', 'síndrome de Down', 'neoplasia',
            'câncer', 'CID F', 'CID C', 'CID G'
        ]
        
        for patologia in patologias:
            if re.search(patologia, conteudo_decisao, re.IGNORECASE):
                decisao['patologia'] = patologia
                break
        
        # Extrai fundamentação (se procedente)
        if decisao['resultado'] == 'procedente':
            # Busca por frases típicas de fundamentação
            fundamentacoes = [
                r'deficiência.*?comprovada',
                r'incapacidade.*?total.*?permanente',
                r'miserabilidade.*?comprovada',
                r'requisito.*?deficiência.*?incontroverso',
                r'laudo.*?pericial.*?atestou'
            ]
            
            for padrao in fundamentacoes:
                match = re.search(padrao, conteudo_decisao, re.IGNORECASE)
                if match:
                    decisao['fundamentacao'] = match.group()
                    break
        
        return decisao
    
    def gerar_relatorio(self) -> str:
        """Gera relatório completo"""
        print("📊 Gerando relatório completo...")
        
        # Calcular taxas com proteção contra divisão por zero
        taxa_geral = (self.estatisticas['procedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        taxa_parte1 = (self.estatisticas['parte1']['procedentes']/self.estatisticas['parte1']['total']*100) if self.estatisticas['parte1']['total'] > 0 else 0
        taxa_parte2 = (self.estatisticas['parte2']['procedentes']/self.estatisticas['parte2']['total']*100) if self.estatisticas['parte2']['total'] > 0 else 0
        
        relatorio = f"""# RELATÓRIO COMPLETO - ANÁLISE DAS DECISÕES BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Total de Decisões Analisadas:** {self.estatisticas['total']} decisões

### 🎯 DISTRIBUIÇÃO GERAL POR RESULTADO
- **Decisões Procedentes:** {self.estatisticas['procedentes']} ({taxa_geral:.1f}%)
- **Decisões Improcedentes:** {self.estatisticas['improcedentes']} ({100-taxa_geral:.1f}%)

### 📈 COMPARAÇÃO ENTRE PARTES
| Métrica | Parte 1 | Parte 2 | Total |
|---------|---------|---------|-------|
| **Total de Decisões** | {self.estatisticas['parte1']['total']} | {self.estatisticas['parte2']['total']} | {self.estatisticas['total']} |
| **Procedentes** | {self.estatisticas['parte1']['procedentes']} | {self.estatisticas['parte2']['procedentes']} | {self.estatisticas['procedentes']} |
| **Improcedentes** | {self.estatisticas['parte1']['improcedentes']} | {self.estatisticas['parte2']['improcedentes']} | {self.estatisticas['improcedentes']} |
| **Taxa de Sucesso** | {taxa_parte1:.1f}% | {taxa_parte2:.1f}% | {taxa_geral:.1f}% |

### 👥 DISTRIBUIÇÃO DOS CASOS PROCEDENTES
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} casos ({self.estatisticas['bpc_deficiencia']/self.estatisticas['procedentes']*100:.1f}% dos procedentes)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} casos ({self.estatisticas['bpc_idoso']/self.estatisticas['procedentes']*100:.1f}% dos procedentes)

## 🏥 PATOLOGIAS IDENTIFICADAS (CASOS PROCEDENTES - DEFICIÊNCIA)

### **Patologias com Maior Incidência:**
"""
        
        # Ordena patologias por frequência
        patologias_ordenadas = sorted(self.estatisticas['patologias'].items(), key=lambda x: x[1], reverse=True)
        
        for patologia, quantidade in patologias_ordenadas:
            relatorio += f"- **{patologia.title()}:** {quantidade} caso(s)\n"
        
        relatorio += f"""
## 📝 FUNDAMENTAÇÕES DOS MAGISTRADOS

### CASOS DE DEFICIÊNCIA PROCEDENTES
"""
        
        for fund in self.estatisticas['fundamentacoes']:
            relatorio += f"""**Processo:** {fund['processo'] or 'Não identificado'}
**Patologia:** {fund['patologia'] or 'Não especificada'}
**Fundamentação:** {fund['fundamentacao']}
---
"""
        
        # Calcular taxas de sucesso por categoria com proteção contra divisão por zero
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
*Relatório gerado automaticamente em {Path.cwd()}*
"""
        
        return relatorio
    
    def salvar_relatorio(self, relatorio: str, caminho_saida: str = None):
        """Salva o relatório em arquivo"""
        if not caminho_saida:
            caminho_saida = "legal/Analise INSS - BPC/RELATORIO_COMPLETO_BPC.md"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"✅ Relatório salvo em: {caminho_saida}")

def main():
    # Cria analisador
    analisador = AnalisadorCompletoDecisoesBPC()
    
    # Analisa fragmentos
    analisador.analisar_fragmentos()
    
    # Gera relatório
    relatorio = analisador.gerar_relatorio()
    
    # Salva relatório
    analisador.salvar_relatorio(relatorio)
    
    print("=" * 80)
    print(relatorio)

if __name__ == "__main__":
    main() 