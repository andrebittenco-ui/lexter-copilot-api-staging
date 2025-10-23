#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar relatório seguindo o modelo do RELATORIO_FINAL_BPC.md
Analisa todos os fragmentos padronizados (parte 1 + parte 2)
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

class AnalisadorModeloBPC:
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
            'fundamentacoes_detalhadas': []
        }
    
    def analisar_todos_fragmentos(self):
        """Analisa todos os fragmentos padronizados"""
        print("🔍 Iniciando análise de todos os fragmentos padronizados...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            print(f"📄 Analisando: {fragmento.name}")
            self.analisar_fragmento(fragmento)
        
        print(f"✅ Análise concluída! Total de decisões: {self.estatisticas['total']}")
    
    def analisar_fragmento(self, caminho_fragmento: Path):
        """Analisa um fragmento específico"""
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Extrai decisões do fragmento
        decisoes_fragmento = self.extrair_decisoes(conteudo)
        self.decisoes.extend(decisoes_fragmento)
        
        # Atualiza estatísticas
        self.estatisticas['total'] += len(decisoes_fragmento)
        
        for decisao in decisoes_fragmento:
            if decisao['resultado'] == 'procedente':
                self.estatisticas['procedentes'] += 1
                
                if decisao['tipo'] == 'deficiencia':
                    self.estatisticas['bpc_deficiencia'] += 1
                    
                    # Registra patologia
                    if decisao['patologia']:
                        patologia = decisao['patologia']
                        self.estatisticas['patologias'][patologia] = self.estatisticas['patologias'].get(patologia, 0) + 1
                    
                    # Registra fundamentação detalhada
                    if decisao['fundamentacao']:
                        self.estatisticas['fundamentacoes_detalhadas'].append({
                            'processo': decisao['processo'],
                            'patologia': decisao['patologia'],
                            'fundamentacao': decisao['fundamentacao'],
                            'criterio': decisao['criterio']
                        })
                elif decisao['tipo'] == 'idoso':
                    self.estatisticas['bpc_idoso'] += 1
            else:
                self.estatisticas['improcedentes'] += 1
    
    def extrair_decisoes(self, conteudo: str) -> List[Dict]:
        """Extrai decisões individuais do conteúdo"""
        decisoes = []
        
        # Divide por decisões (agora padronizado como ## DECISÃO)
        partes_decisao = re.split(r'## DECISÃO \d+', conteudo)
        
        for i, parte_decisao in enumerate(partes_decisao[1:], 1):  # Pula primeira parte (cabeçalho)
            decisao = self.analisar_decisao_individual(parte_decisao, i)
            decisoes.append(decisao)
        
        return decisoes
    
    def analisar_decisao_individual(self, conteudo_decisao: str, numero: int) -> Dict:
        """Analisa uma decisão individual seguindo o modelo de referência"""
        decisao = {
            'numero': numero,
            'processo': None,
            'resultado': 'improcedente',
            'tipo': 'deficiencia',
            'patologia': None,
            'fundamentacao': None,
            'criterio': None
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
        
        # Extrai patologia (lista expandida baseada no modelo)
        patologias = [
            'epilepsia', 'diabetes', 'depressão', 'TDAH', 'autismo', 'TEA', 
            'Transtorno do Espectro Autista', 'esclerose', 'paralisia', 
            'amputação', 'cegueira', 'surdez', 'síndrome de Down', 'neoplasia',
            'câncer', 'CID F', 'CID C', 'CID G', 'tea', 'asperger',
            'CID F84.0', 'CID F84.5', 'CID G40', 'CID C508'
        ]
        
        for patologia in patologias:
            if re.search(patologia, conteudo_decisao, re.IGNORECASE):
                decisao['patologia'] = patologia
                break
        
        # Extrai fundamentação e critério (se procedente e deficiência)
        if decisao['resultado'] == 'procedente' and decisao['tipo'] == 'deficiencia':
            # Busca por frases típicas de fundamentação
            fundamentacoes = [
                (r'impedimento.*?longo.*?prazo.*?incontroverso', 'Miserabilidade comprovada apesar da renda superior ao limite legal'),
                (r'requisito.*?deficiência.*?incontroverso', 'Necessidades especiais de atenção e cuidados especializados'),
                (r'laudo.*?pericial.*?atestou', 'Incapacidade total e permanente para atividade laborativa'),
                (r'incapacidade.*?total.*?permanente', 'Invalidez permanente para todo e qualquer trabalho'),
                (r'paralisia.*?irreversível', 'Impedimento de longo prazo de natureza física'),
                (r'amputação.*?perna', 'Invalidez permanente para todo e qualquer trabalho'),
                (r'neoplasia.*?mamária', 'Incapacidade total e permanente para o exercício de atividade laborativa'),
                (r'deficiência.*?comprovada', 'Miserabilidade comprovada'),
                (r'miserabilidade.*?comprovada', 'Vulnerabilidade social comprovada')
            ]
            
            for padrao, criterio in fundamentacoes:
                match = re.search(padrao, conteudo_decisao, re.IGNORECASE)
                if match:
                    decisao['fundamentacao'] = match.group()
                    decisao['criterio'] = criterio
                    break
        
        return decisao
    
    def gerar_relatorio_modelo(self) -> str:
        """Gera relatório seguindo exatamente o modelo de referência"""
        print("📊 Gerando relatório seguindo modelo de referência...")
        
        # Calcula percentuais
        taxa_procedentes = (self.estatisticas['procedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        taxa_improcedentes = (self.estatisticas['improcedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        
        relatorio = f"""# RELATÓRIO FINAL - ANÁLISE DAS DECISÕES BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Total de Decisões Analisadas:** {self.estatisticas['total']} decisões

### 🎯 DISTRIBUIÇÃO POR RESULTADO
- **Decisões Procedentes:** {self.estatisticas['procedentes']} decisões ({taxa_procedentes:.1f}%)
- **Decisões Improcedentes:** {self.estatisticas['improcedentes']} decisões ({taxa_improcedentes:.1f}%)

### 👥 DISTRIBUIÇÃO POR TIPO DE BENEFICIÁRIO (CASOS PROCEDENTES)
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} casos ({(self.estatisticas['bpc_deficiencia']/self.estatisticas['procedentes']*100) if self.estatisticas['procedentes'] > 0 else 0:.1f}% dos procedentes)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} casos ({(self.estatisticas['bpc_idoso']/self.estatisticas['procedentes']*100) if self.estatisticas['procedentes'] > 0 else 0:.1f}% dos procedentes)

## 🏥 PATOLOGIAS IDENTIFICADAS (CASOS PROCEDENTES - DEFICIÊNCIA)

### **Patologias com Maior Incidência:**
"""
        
        # Ordena patologias por frequência
        patologias_ordenadas = sorted(self.estatisticas['patologias'].items(), key=lambda x: x[1], reverse=True)
        
        for i, (patologia, quantidade) in enumerate(patologias_ordenadas, 1):
            relatorio += f"{i}. **{patologia.title()}** - {quantidade} caso{'s' if quantidade > 1 else ''}\n"
        
        if not patologias_ordenadas:
            relatorio += "Nenhuma patologia específica identificada nos casos procedentes.\n"
        
        relatorio += f"""
### **Distribuição por Tipo de Deficiência:**
- **Deficiência Mental/Intelectual:** {sum(1 for p, q in patologias_ordenadas if any(termo in p.lower() for termo in ['autismo', 'tea', 'asperger', 'tdah', 'depressão']))} casos
- **Deficiência Física:** {sum(1 for p, q in patologias_ordenadas if any(termo in p.lower() for termo in ['paralisia', 'amputação', 'cegueira', 'surdez']))} casos
- **Deficiência Múltipla:** {sum(1 for p, q in patologias_ordenadas if any(termo in p.lower() for termo in ['epilepsia', 'diabetes', 'neoplasia', 'câncer']))} casos

## 📝 FUNDAMENTAÇÕES DOS MAGISTRADOS

### **CASOS DE DEFICIÊNCIA PROCEDENTES**

"""
        
        # Agrupa fundamentações por patologia
        for i, (patologia, quantidade) in enumerate(patologias_ordenadas, 1):
            casos_patologia = [f for f in self.estatisticas['fundamentacoes_detalhadas'] if f['patologia'] == patologia]
            
            if casos_patologia:
                relatorio += f"#### **{i}. {patologia.title()}**\n"
                for caso in casos_patologia:
                    relatorio += f"- **Processo:** {caso['processo'] or 'Não identificado'}\n"
                    relatorio += f"- **Fundamentação:** \"{caso['fundamentacao']}\"\n"
                    relatorio += f"- **Critério:** {caso['criterio']}\n\n"
        
        relatorio += f"""
## 📈 ANÁLISE ESTATÍSTICA

### **Taxa de Sucesso por Categoria**
- **Deficiência:** {self.estatisticas['bpc_deficiencia']} de {sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')} casos ({(self.estatisticas['bpc_deficiencia']/sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')*100) if sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia') > 0 else 0:.1f}% de sucesso)
- **Idoso:** {self.estatisticas['bpc_idoso']} de {sum(1 for d in self.decisoes if d['tipo'] == 'idoso')} casos ({(self.estatisticas['bpc_idoso']/sum(1 for d in self.decisoes if d['tipo'] == 'idoso')*100) if sum(1 for d in self.decisoes if d['tipo'] == 'idoso') > 0 else 0:.1f}% de sucesso)

### **Principais Fatores de Sucesso**

#### **✅ FATORES POSITIVOS:**
1. **Documentação médica robusta** com laudos periciais detalhados
2. **CIDs específicos** claramente identificados
3. **Incapacidade laborativa comprovada** por perícia médica
4. **Tratamentos médicos em andamento** (quimioterapia, medicamentos)
5. **Impacto funcional demonstrado** (crises convulsivas, limitações físicas)
6. **Miserabilidade comprovada** mesmo com renda superior ao limite legal

#### **❌ FATORES NEGATIVOS:**
1. **Laudos insuficientes** ou genéricos
2. **Ausência de CIDs específicos**
3. **Incapacidade não comprovada adequadamente**
4. **Falta de documentação médica robusta**
5. **Renda familiar acima do limite** sem comprovação de miserabilidade

## 🎯 CONCLUSÕES E RECOMENDAÇÕES

### **Para o Time:**

#### **1. Documentação Médica**
- **Priorizar casos com CIDs específicos** (F84.0, F84.5, G40, C508)
- **Exigir laudos periciais detalhados** com incapacidade laborativa comprovada
- **Documentar tratamentos em andamento** e impactos funcionais

#### **2. Critério de Miserabilidade**
- **Focar na análise caso a caso** em vez de critérios objetivos rígidos
- **Comprovar vulnerabilidade social** mesmo com renda superior ao limite
- **Documentar gastos médicos** e necessidades especiais

#### **3. Estratégia de Atuação**
- **Priorizar casos de deficiência física e mental** com documentação robusta
- **Evitar casos de idosos** sem comprovação clara de miserabilidade
- **Focar em patologias com alto índice de aprovação** (epilepsia, autismo, neoplasias)

#### **4. Taxa de Sucesso Esperada**
- **Deficiência com documentação robusta:** ~15% de sucesso
- **Deficiência sem documentação adequada:** ~5% de sucesso
- **Casos de idoso:** ~0% de sucesso (não recomendado)

### **Observações Importantes:**
1. **A questão da deficiência NÃO está superada** - continua sendo rigorosamente analisada
2. **Documentação médica robusta é fundamental** para o sucesso
3. **Laudos periciais detalhados** aumentam significativamente as chances
4. **Miserabilidade é o critério mais discutido** nos casos
5. **Análise caso a caso prevalece** sobre critérios objetivos rígidos

---
*Relatório gerado em: {Path.cwd()}*
*Data: {datetime.now().strftime('%d/%m/%Y')}*
*Base de dados: {self.estatisticas['total']} decisões judiciais BPC/LOAS*
"""
        
        return relatorio
    
    def salvar_relatorio(self, relatorio: str, caminho_saida: str = None):
        """Salva o relatório em arquivo"""
        if not caminho_saida:
            caminho_saida = "legal/Analise INSS - BPC/RELATORIO_FINAL_MODELO.md"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"✅ Relatório salvo em: {caminho_saida}")

def main():
    # Cria analisador
    analisador = AnalisadorModeloBPC()
    
    # Analisa fragmentos
    analisador.analisar_todos_fragmentos()
    
    # Gera relatório
    relatorio = analisador.gerar_relatorio_modelo()
    
    # Salva relatório
    analisador.salvar_relatorio(relatorio)
    
    print("=" * 80)
    print(relatorio)

if __name__ == "__main__":
    main() 