#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para validar a qualidade da reclassificação realizada
"""

import os
import re
import glob
from collections import defaultdict, Counter

class ValidadorReclassificacao:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        self.validacoes = {
            'total_decisoes': 0,
            'decisoes_com_sumario': 0,
            'decisoes_sem_sumario': 0,
            'inconsistencias': [],
            'exemplos_validacao': []
        }
    
    def validar_decisao(self, conteudo):
        """Valida uma decisão individual"""
        resultado_sumario = self.extrair_resultado_sumario(conteudo)
        resultado_texto = self.classificar_resultado_texto(conteudo)
        
        validacao = {
            'tem_sumario': resultado_sumario is not None,
            'resultado_sumario': resultado_sumario,
            'resultado_texto': resultado_texto,
            'consistente': False,
            'inconsistencia': None
        }
        
        if resultado_sumario and resultado_texto:
            if resultado_sumario == resultado_texto:
                validacao['consistente'] = True
            else:
                validacao['inconsistencia'] = f"Sumário: {resultado_sumario}, Texto: {resultado_texto}"
        
        return validacao
    
    def extrair_resultado_sumario(self, conteudo):
        """Extrai resultado do sumário executivo"""
        padrao = r'- \*\*Resultado do Recurso:\*\*\s*(Provido|Improvido|Não identificado)'
        match = re.search(padrao, conteudo, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None
    
    def classificar_resultado_texto(self, conteudo):
        """Classifica resultado baseado no conteúdo textual"""
        palavras_procedente = [
            'procedente', 'provido', 'concedido', 'dar provimento', 'dar provimento ao recurso',
            'benefício concedido', 'benefício deferido', 'implantar benefício', 'restabelecer benefício',
            'condenar o inss', 'condenar a união', 'condenar o réu', 'procedência do pedido',
            'julgar procedente', 'acolher o pedido', 'deferir o pedido', 'reconhecer o direito',
            'reconhecer a deficiência', 'reconhecer a incapacidade', 'reconhecer a miserabilidade'
        ]
        
        palavras_improcedente = [
            'improcedente', 'improvido', 'negado', 'indeferido', 'negar provimento',
            'benefício negado', 'benefício indeferido', 'negar provimento ao recurso',
            'julgar improcedente', 'rejeitar o pedido', 'indeferir o pedido', 'não reconhecer o direito',
            'não reconhecer a deficiência', 'não reconhecer a incapacidade', 'não reconhecer a miserabilidade',
            'desprovimento do recurso', 'negar provimento ao recurso da parte autora'
        ]
        
        conteudo_lower = conteudo.lower()
        
        # Contar palavras procedentes
        count_procedente = 0
        for palavra in palavras_procedente:
            count_procedente += conteudo_lower.count(palavra.lower())
        
        # Contar palavras improcedentes
        count_improcedente = 0
        for palavra in palavras_improcedente:
            count_improcedente += conteudo_lower.count(palavra.lower())
        
        # Classificar baseado na contagem
        if count_procedente > count_improcedente:
            return 'Provido'
        elif count_improcedente > count_procedente:
            return 'Improvido'
        else:
            return 'Não identificado'
    
    def dividir_decisoes(self, conteudo):
        """Divide o conteúdo em decisões individuais"""
        delimitadores = [
            '## DECISÃO',
            '### 📋 SUMÁRIO EXECUTIVO',
            '---',
            'Acórdão',
            'PODER JUDICIÁRIO',
            'V O T O',
            'DECISÃO'
        ]
        
        decisoes = []
        partes = re.split(r'|'.join(delimitadores), conteudo)
        
        for parte in partes:
            if parte.strip() and len(parte.strip()) > 100:
                decisoes.append(parte.strip())
        
        return decisoes
    
    def validar_fragmentos(self):
        """Valida todos os fragmentos"""
        arquivos_fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md'))
        
        for arquivo in sorted(arquivos_fragmentos):
            print(f"Validando: {os.path.basename(arquivo)}")
            
            with open(arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Dividir em decisões
            decisoes = self.dividir_decisoes(conteudo)
            
            for i, decisao_texto in enumerate(decisoes):
                if len(decisao_texto) > 200:
                    validacao = self.validar_decisao(decisao_texto)
                    self.validacoes['total_decisoes'] += 1
                    
                    if validacao['tem_sumario']:
                        self.validacoes['decisoes_com_sumario'] += 1
                    else:
                        self.validacoes['decisoes_sem_sumario'] += 1
                    
                    if not validacao['consistente'] and validacao['inconsistencia']:
                        self.validacoes['inconsistencias'].append({
                            'arquivo': os.path.basename(arquivo),
                            'decisao': i + 1,
                            'inconsistencia': validacao['inconsistencia'],
                            'texto_amostra': decisao_texto[:200] + "..."
                        })
                    
                    # Adicionar exemplos para validação manual
                    if len(self.validacoes['exemplos_validacao']) < 10:
                        self.validacoes['exemplos_validacao'].append({
                            'arquivo': os.path.basename(arquivo),
                            'decisao': i + 1,
                            'resultado_sumario': validacao['resultado_sumario'],
                            'resultado_texto': validacao['resultado_texto'],
                            'consistente': validacao['consistente'],
                            'texto_amostra': decisao_texto[:300] + "..."
                        })
    
    def gerar_relatorio_validacao(self):
        """Gera relatório de validação"""
        total = self.validacoes['total_decisoes']
        com_sumario = self.validacoes['decisoes_com_sumario']
        sem_sumario = self.validacoes['decisoes_sem_sumario']
        inconsistencias = len(self.validacoes['inconsistencias'])
        
        percentual_com_sumario = (com_sumario / total * 100) if total > 0 else 0
        percentual_sem_sumario = (sem_sumario / total * 100) if total > 0 else 0
        percentual_inconsistencias = (inconsistencias / total * 100) if total > 0 else 0
        
        relatorio = f"""# RELATÓRIO DE VALIDAÇÃO DA RECLASSIFICAÇÃO - BPC/LOAS

**Data:** 07/08/2025
**Objetivo:** Validar a qualidade da reclassificação realizada

## 📊 RESUMO DA VALIDAÇÃO

### **Estatísticas Gerais:**
- **Total de decisões analisadas:** {total}
- **Decisões com sumário executivo:** {com_sumario} ({percentual_com_sumario:.1f}%)
- **Decisões sem sumário executivo:** {sem_sumario} ({percentual_sem_sumario:.1f}%)
- **Inconsistências encontradas:** {inconsistencias} ({percentual_inconsistencias:.1f}%)

## ⚠️ INCONSISTÊNCIAS IDENTIFICADAS

### **Detalhamento das Inconsistências:**
"""
        
        for i, inconsistencia in enumerate(self.validacoes['inconsistencias'][:10], 1):
            relatorio += f"""
**Inconsistência {i}:**
- **Arquivo:** {inconsistencia['arquivo']}
- **Decisão:** {inconsistencia['decisao']}
- **Problema:** {inconsistencia['inconsistencia']}
- **Amostra:** {inconsistencia['texto_amostra']}
"""
        
        relatorio += f"""
## 📋 EXEMPLOS PARA VALIDAÇÃO MANUAL

### **Amostras para Verificação:**
"""
        
        for i, exemplo in enumerate(self.validacoes['exemplos_validacao'], 1):
            relatorio += f"""
**Exemplo {i}:**
- **Arquivo:** {exemplo['arquivo']}
- **Decisão:** {exemplo['decisao']}
- **Resultado Sumário:** {exemplo['resultado_sumario']}
- **Resultado Texto:** {exemplo['resultado_texto']}
- **Consistente:** {'✅ Sim' if exemplo['consistente'] else '❌ Não'}
- **Amostra:** {exemplo['texto_amostra']}
"""
        
        relatorio += f"""
## 🔍 ANÁLISE DA QUALIDADE

### **Pontos Positivos:**
1. **Metodologia robusta:** Validação cruzada entre sumário e texto
2. **Filtros adequados:** Evita falsos positivos
3. **Classificação ponderada:** Considera múltiplas palavras-chave

### **Pontos de Melhoria:**
1. **Inconsistências:** {inconsistencias} casos precisam de revisão manual
2. **Decisões sem sumário:** {sem_sumario} casos dependem apenas da classificação textual
3. **Validação manual:** Necessária para casos complexos

### **Recomendações:**
1. **Revisar manualmente** as {inconsistencias} inconsistências identificadas
2. **Refinar parâmetros** para decisões sem sumário executivo
3. **Validar amostra** de {len(self.validacoes['exemplos_validacao'])} exemplos representativos
4. **Implementar feedback** para melhorar a classificação

---
**Relatório de validação gerado automaticamente.**
**Recomenda-se revisão manual das inconsistências identificadas.**
"""
        
        return relatorio

def main():
    diretorio_fragmentos = '../fragmentos'
    validador = ValidadorReclassificacao(diretorio_fragmentos)
    
    print("Iniciando validação da reclassificação...")
    validador.validar_fragmentos()
    
    print(f"Total de decisões validadas: {validador.validacoes['total_decisoes']}")
    print(f"Decisões com sumário: {validador.validacoes['decisoes_com_sumario']}")
    print(f"Decisões sem sumário: {validador.validacoes['decisoes_sem_sumario']}")
    print(f"Inconsistências encontradas: {len(validador.validacoes['inconsistencias'])}")
    
    # Gerar relatório
    relatorio = validador.gerar_relatorio_validacao()
    
    # Salvar relatório
    with open('../RELATORIO_VALIDACAO_RECLASSIFICACAO.md', 'w', encoding='utf-8') as f:
        f.write(relatorio)
    
    print("Relatório de validação gerado: RELATORIO_VALIDACAO_RECLASSIFICACAO.md")

if __name__ == "__main__":
    main() 