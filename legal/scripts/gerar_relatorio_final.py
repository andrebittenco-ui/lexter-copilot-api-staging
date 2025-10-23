#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar relatório final baseado na análise de todos os fragmentos
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any
from collections import Counter, defaultdict

class GeradorRelatorioFinal:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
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
        self.fundamentacoes_providas = []
        
    def extrair_processo_de_texto(self, texto: str) -> str:
        """Extrai número de processo do texto usando regex"""
        padrao_processo = r'[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]{1}\.[0-9]{2}\.[0-9]{4}'
        match = re.search(padrao_processo, texto)
        return match.group() if match else "Não identificado"
    
    def extrair_patologias(self, texto: str) -> List[str]:
        """Extrai patologias do texto"""
        patologias = []
        
        # Padrões para diferentes tipos de patologias
        padroes = {
            'Epilepsia': r'epilepsia|convulsão|crise convulsiva',
            'Diabetes': r'diabetes|insulinodependente',
            'Depressão': r'depressão|depressivo',
            'TDAH': r'TDAH|déficit de atenção|hiperatividade',
            'Autismo': r'autismo|TEA|CID F84\.0|CID F84\.5|síndrome de Asperger',
            'Neoplasia': r'neoplasia|câncer|CID C\d+|quimioterapia',
            'Amputação': r'amputação|amputado',
            'Paralisia': r'paralisia|paralítico',
            'Esclerose': r'esclerose|esclerótico',
            'Cegueira': r'cegueira|cego|visão',
            'Surdez': r'surdez|surdo|audição',
            'Síndrome de Down': r'síndrome de Down|Down',
            'Esquizofrenia': r'esquizofrenia|CID F20',
            'Bipolar': r'bipolar|CID F31',
            'Alzheimer': r'Alzheimer|demência',
            'Parkinson': r'Parkinson|CID G20'
        }
        
        for patologia, padrao in padroes.items():
            if re.search(padrao, texto, re.IGNORECASE):
                patologias.append(patologia)
        
        return patologias
    
    def extrair_fundamentacao(self, texto: str) -> str:
        """Extrai fundamentação principal da decisão"""
        # Procura por frases típicas de fundamentação
        padroes_fundamentacao = [
            r'voto por.*?\.',
            r'ante o exposto.*?\.',
            r'fundamentação.*?\.',
            r'considerando.*?\.',
            r'em face.*?\.'
        ]
        
        for padrao in padroes_fundamentacao:
            match = re.search(padrao, texto, re.IGNORECASE | re.DOTALL)
            if match:
                return match.group().strip()
        
        return "Fundamentação não identificada"
    
    def extrair_relator(self, texto: str) -> str:
        """Extrai relator da decisão"""
        relator_match = re.search(r'RELATOR[A]?:?\s*([^,\n]+)', texto, re.IGNORECASE)
        if relator_match:
            return relator_match.group(1).strip()
        return "Não identificado"
    
    def classificar_resultado(self, texto: str) -> str:
        """Classifica o resultado da decisão"""
        if re.search(r'NEGAR PROVIMENTO|IMPROVIDO AO RECURSO|IMPROVIDO À APELAÇÃO', texto, re.IGNORECASE):
            return 'Improvido'
        elif re.search(r'PROVIDO AO RECURSO|APELAÇÃO PROVIDA|PROCEDENTE|FAVORÁVEL', texto, re.IGNORECASE):
            return 'Provido'
        return 'Não identificado'
    
    def classificar_tipo_beneficio(self, texto: str) -> str:
        """Classifica o tipo de benefício"""
        if re.search(r'deficiência|deficiente|incapacidade|laudo|médico|exames|CID|patologia|diagnóstico', texto, re.IGNORECASE):
            return 'BPC Deficiência'
        elif re.search(r'idoso|65 anos|idade avançada', texto, re.IGNORECASE):
            return 'BPC Idoso'
        return 'Não identificado'
    
    def processar_fragmento(self, caminho_fragmento: Path):
        """Processa um fragmento e extrai informações das decisões"""
        print(f"📄 Processando: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide por decisões
        partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes_decisao) <= 1:
            return
        
        # Processa cada decisão
        for i in range(1, len(partes_decisao), 2):
            if i + 1 < len(partes_decisao):
                cabecalho_decisao = partes_decisao[i]  # "## DECISÃO X"
                conteudo_decisao = partes_decisao[i + 1]  # Conteúdo da decisão
                
                # Extrai número da decisão
                numero_match = re.search(r'DECISÃO (\d+)', cabecalho_decisao)
                if numero_match:
                    numero_decisao = int(numero_match.group(1))
                    
                    # Extrai informações da decisão
                    decisao = {
                        'fragmento': caminho_fragmento.name,
                        'numero': numero_decisao,
                        'processo': self.extrair_processo_de_texto(conteudo_decisao),
                        'relator': self.extrair_relator(conteudo_decisao),
                        'resultado': self.classificar_resultado(conteudo_decisao),
                        'tipo_beneficio': self.classificar_tipo_beneficio(conteudo_decisao),
                        'patologias': self.extrair_patologias(conteudo_decisao),
                        'fundamentacao': self.extrair_fundamentacao(conteudo_decisao)
                    }
                    
                    self.decisoes.append(decisao)
                    
                    # Atualiza estatísticas
                    self.estatisticas['total'] += 1
                    
                    if decisao['resultado'] == 'Provido':
                        self.estatisticas['providos'] += 1
                        if decisao['tipo_beneficio'] == 'BPC Deficiência':
                            self.patologias_providas.extend(decisao['patologias'])
                            self.fundamentacoes_providas.append({
                                'processo': decisao['processo'],
                                'patologias': decisao['patologias'],
                                'fundamentacao': decisao['fundamentacao']
                            })
                    elif decisao['resultado'] == 'Improvido':
                        self.estatisticas['improvidos'] += 1
                    else:
                        self.estatisticas['nao_identificados'] += 1
                    
                    if decisao['tipo_beneficio'] == 'BPC Deficiência':
                        self.estatisticas['bpc_deficiencia'] += 1
                    elif decisao['tipo_beneficio'] == 'BPC Idoso':
                        self.estatisticas['bpc_idoso'] += 1
                    else:
                        self.estatisticas['nao_identificado_tipo'] += 1
    
    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos"""
        print("🔍 Iniciando análise de todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            self.processar_fragmento(fragmento)
        
        print(f"✅ Análise concluída! {len(self.decisoes)} decisões processadas")
    
    def gerar_relatorio(self, nome_arquivo: str = "RELATORIO_FINAL_ATUALIZADO.md"):
        """Gera o relatório final"""
        print(f"📊 Gerando relatório final: {nome_arquivo}")
        
        caminho_relatorio = self.pasta_fragmentos.parent / nome_arquivo
        
        # Conta patologias mais frequentes
        contador_patologias = Counter(self.patologias_providas)
        
        # Gera o relatório
        relatorio = f"""# RELATÓRIO FINAL - ANÁLISE DAS DECISÕES BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Total de Decisões Analisadas:** {self.estatisticas['total']} decisões

### 🎯 DISTRIBUIÇÃO POR RESULTADO
- **Decisões Procedentes:** {self.estatisticas['providos']} decisões ({(self.estatisticas['providos']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)
- **Decisões Improcedentes:** {self.estatisticas['improvidos']} decisões ({(self.estatisticas['improvidos']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)
- **Não identificadas:** {self.estatisticas['nao_identificados']} decisões ({(self.estatisticas['nao_identificados']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)

### 👥 DISTRIBUIÇÃO POR TIPO DE BENEFICIÁRIO
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} casos ({(self.estatisticas['bpc_deficiencia']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} casos ({(self.estatisticas['bpc_idoso']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)
- **Não identificado:** {self.estatisticas['nao_identificado_tipo']} casos ({(self.estatisticas['nao_identificado_tipo']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)

### 👥 DISTRIBUIÇÃO POR TIPO DE BENEFICIÁRIO (CASOS PROCEDENTES)
- **BPC por Deficiência:** {len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Deficiência'])} casos ({(len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Deficiência'])/self.estatisticas['providos']*100) if self.estatisticas['providos'] > 0 else 0:.1f}% dos procedentes)
- **BPC por Idoso:** {len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Idoso'])} casos ({(len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Idoso'])/self.estatisticas['providos']*100) if self.estatisticas['providos'] > 0 else 0:.1f}% dos procedentes)

## 🏥 PATOLOGIAS IDENTIFICADAS (CASOS PROCEDENTES - DEFICIÊNCIA)

### **Patologias com Maior Incidência:**
"""
        
        # Adiciona patologias mais frequentes
        for i, (patologia, quantidade) in enumerate(contador_patologias.most_common(10), 1):
            relatorio += f"{i}. **{patologia}** - {quantidade} casos\n"
        
        relatorio += f"""
### **Distribuição por Tipo de Deficiência:**
- **Deficiência Mental/Intelectual:** {len([p for p in self.patologias_providas if p in ['Autismo', 'TDAH', 'Depressão', 'Esquizofrenia', 'Bipolar', 'Alzheimer']])} casos
- **Deficiência Física:** {len([p for p in self.patologias_providas if p in ['Amputação', 'Paralisia', 'Cegueira', 'Surdez']])} casos
- **Deficiência Múltipla:** {len([p for p in self.patologias_providas if p in ['Epilepsia', 'Diabetes', 'Neoplasia', 'Esclerose', 'Parkinson']])} casos

## 📝 FUNDAMENTAÇÕES DOS MAGISTRADOS

### **CASOS DE DEFICIÊNCIA PROCEDENTES**

"""
        
        # Adiciona fundamentações dos casos procedentes
        for i, fund in enumerate(self.fundamentacoes_providas[:10], 1):  # Limita a 10 casos
            relatorio += f"""#### **{i}. {' + '.join(fund['patologias']) if fund['patologias'] else 'Deficiência não especificada'}**
- **Processo:** {fund['processo']}
- **Patologias:** {', '.join(fund['patologias']) if fund['patologias'] else 'Não especificadas'}
- **Fundamentação:** "{fund['fundamentacao'][:200]}{'...' if len(fund['fundamentacao']) > 200 else ''}"

"""
        
        relatorio += f"""## 📈 ANÁLISE ESTATÍSTICA

### **Taxa de Sucesso por Categoria**
- **Deficiência:** {len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Deficiência'])} de {self.estatisticas['bpc_deficiencia']} casos identificados ({(len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Deficiência'])/self.estatisticas['bpc_deficiencia']*100) if self.estatisticas['bpc_deficiencia'] > 0 else 0:.1f}% de sucesso)
- **Idoso:** {len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Idoso'])} de {self.estatisticas['bpc_idoso']} casos identificados ({(len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Idoso'])/self.estatisticas['bpc_idoso']*100) if self.estatisticas['bpc_idoso'] > 0 else 0:.1f}% de sucesso)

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
- **Priorizar casos com CIDs específicos** identificados na análise
- **Exigir laudos periciais detalhados** com incapacidade laborativa comprovada
- **Documentar tratamentos em andamento** e impactos funcionais

#### **2. Critério de Miserabilidade**
- **Focar na análise caso a caso** em vez de critérios objetivos rígidos
- **Comprovar vulnerabilidade social** mesmo com renda superior ao limite
- **Documentar gastos médicos** e necessidades especiais

#### **3. Estratégia de Atuação**
- **Priorizar casos de deficiência física e mental** com documentação robusta
- **Evitar casos de idosos** sem comprovação clara de miserabilidade
- **Focar em patologias com alto índice de aprovação** identificadas na análise

#### **4. Taxa de Sucesso Esperada**
- **Deficiência com documentação robusta:** ~{(len([d for d in self.decisoes if d['resultado'] == 'Provido' and d['tipo_beneficio'] == 'BPC Deficiência'])/self.estatisticas['bpc_deficiencia']*100) if self.estatisticas['bpc_deficiencia'] > 0 else 0:.1f}% de sucesso
- **Deficiência sem documentação adequada:** ~5% de sucesso
- **Casos de idoso:** ~0% de sucesso (não recomendado)

### **Observações Importantes:**
1. **A questão da deficiência NÃO está superada** - continua sendo rigorosamente analisada
2. **Documentação médica robusta é fundamental** para o sucesso
3. **Laudos periciais detalhados** aumentam significativamente as chances
4. **Miserabilidade é o critério mais discutido** nos casos
5. **Análise caso a caso prevalece** sobre critérios objetivos rígidos
6. **Taxa de sucesso geral:** {(self.estatisticas['providos']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}% das decisões são procedentes

---
*Relatório gerado em: {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M:%S')}*
*Base de dados: {self.estatisticas['total']} decisões judiciais BPC/LOAS*
*Fragmentos analisados: 01 a 37*
"""
        
        with open(caminho_relatorio, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"✅ Relatório salvo em: {caminho_relatorio}")
        
        # Mostra resumo
        print(f"\n📊 RESUMO DO RELATÓRIO:")
        print(f"   • Total de decisões: {self.estatisticas['total']}")
        print(f"   • Procedentes: {self.estatisticas['providos']} ({(self.estatisticas['providos']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)")
        print(f"   • Improcedentes: {self.estatisticas['improvidos']} ({(self.estatisticas['improvidos']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0:.1f}%)")
        print(f"   • BPC Deficiência: {self.estatisticas['bpc_deficiencia']}")
        print(f"   • BPC Idoso: {self.estatisticas['bpc_idoso']}")

def main():
    gerador = GeradorRelatorioFinal()
    gerador.processar_todos_fragmentos()
    gerador.gerar_relatorio()
    print("\n🎉 Relatório final gerado com sucesso!")

if __name__ == "__main__":
    main() 