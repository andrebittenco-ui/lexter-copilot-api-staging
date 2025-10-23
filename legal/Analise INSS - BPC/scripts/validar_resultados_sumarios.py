#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para validar os parâmetros de classificação dos resultados nos sumários executivos
"""

import os
import re
import glob
from collections import defaultdict, Counter

class ValidadorResultados:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        self.resultados_encontrados = Counter()
        self.inconsistencias = []
        self.decisoes_analisadas = 0
        
    def extrair_resultado_sumario(self, conteudo):
        """Extrai o resultado do sumário executivo"""
        # Padrão exato encontrado nos fragmentos
        padrao = r'- \*\*Resultado do Recurso:\*\*\s*(Provido|Improvido|Não identificado)'
        
        match = re.search(padrao, conteudo, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        
        return None
    
    def analisar_fragmento(self, arquivo):
        """Analisa um fragmento específico"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Dividir em decisões
        decisoes = self.dividir_decisoes(conteudo)
        
        resultados_fragmento = []
        for i, decisao in enumerate(decisoes, 1):
            resultado = self.extrair_resultado_sumario(decisao)
            if resultado:
                resultados_fragmento.append(resultado)
                self.resultados_encontrados[resultado] += 1
                self.decisoes_analisadas += 1
                
                # Verificar inconsistências
                self.verificar_inconsistencia(decisao, resultado, arquivo, i)
        
        return resultados_fragmento
    
    def dividir_decisoes(self, conteudo):
        """Divide o conteúdo em decisões individuais"""
        # Padrões mais específicos baseados no formato real
        marcadores = [
            r'## DECISÃO \d+',
            r'### 📋 SUMÁRIO EXECUTIVO - DECISÃO \d+',
            r'### 📋 SUMÁRIO EXECUTIVO',
            r'Acórdão',
            r'PODER JUDICIÁRIO'
        ]
        
        # Encontrar todas as posições dos marcadores
        posicoes = []
        for marcador in marcadores:
            for match in re.finditer(marcador, conteudo):
                posicoes.append(match.start())
        
        posicoes.sort()
        
        # Dividir o conteúdo
        decisoes = []
        for i in range(len(posicoes)):
            inicio = posicoes[i]
            fim = posicoes[i + 1] if i + 1 < len(posicoes) else len(conteudo)
            decisao = conteudo[inicio:fim].strip()
            if decisao:
                decisoes.append(decisao)
        
        return decisoes
    
    def verificar_inconsistencia(self, decisao, resultado, arquivo, numero_decisao):
        """Verifica inconsistências na classificação"""
        # Verificar se há contradições no texto
        texto_lower = decisao.lower()
        
        # Palavras que indicam procedência
        palavras_procedente = [
            'procedente', 'provido', 'concedido', 'dar provimento',
            'benefício concedido', 'condenar', 'obrigação de fazer',
            'dar provimento ao recurso', 'procedente o pedido'
        ]
        
        # Palavras que indicam improcedência
        palavras_improcedente = [
            'improcedente', 'improvido', 'negado', 'negar provimento',
            'benefício negado', 'julgar improcedente', 'indeferir',
            'negar provimento ao recurso', 'improcedente o pedido'
        ]
        
        # Verificar contradições
        if resultado and 'provido' in resultado.lower():
            for palavra in palavras_improcedente:
                if palavra in texto_lower:
                    self.inconsistencias.append({
                        'arquivo': arquivo,
                        'decisao': numero_decisao,
                        'resultado_sumario': resultado,
                        'contradicao': palavra,
                        'tipo': 'PROVIDO mas contém palavra de improcedência'
                    })
        
        elif resultado and 'improvido' in resultado.lower():
            for palavra in palavras_procedente:
                if palavra in texto_lower:
                    self.inconsistencias.append({
                        'arquivo': arquivo,
                        'decisao': numero_decisao,
                        'resultado_sumario': resultado,
                        'contradicao': palavra,
                        'tipo': 'IMPROVIDO mas contém palavra de procedência'
                    })
    
    def analisar_todos_fragmentos(self):
        """Analisa todos os fragmentos"""
        arquivos_fragmentos = glob.glob(os.path.join(self.diretorio_fragmentos, 'fragmento_*.md'))
        
        print("🔍 ANALISANDO PARÂMETROS DE CLASSIFICAÇÃO DOS RESULTADOS")
        print("=" * 70)
        
        for arquivo in sorted(arquivos_fragmentos):
            nome_arquivo = os.path.basename(arquivo)
            resultados = self.analisar_fragmento(arquivo)
            
            print(f"\n📄 {nome_arquivo}")
            print(f"   Resultados encontrados: {len(resultados)}")
            if resultados:
                print(f"   Distribuição: {dict(Counter(resultados))}")
        
        print("\n" + "=" * 70)
        print("📊 RESUMO GERAL")
        print(f"Total de decisões analisadas: {self.decisoes_analisadas}")
        print(f"Distribuição dos resultados:")
        for resultado, quantidade in self.resultados_encontrados.most_common():
            percentual = (quantidade / self.decisoes_analisadas) * 100
            print(f"  {resultado}: {quantidade} ({percentual:.1f}%)")
        
        if self.inconsistencias:
            print(f"\n⚠️  INCONSISTÊNCIAS ENCONTRADAS: {len(self.inconsistencias)}")
            for inconsistencia in self.inconsistencias:
                print(f"  - {inconsistencia['arquivo']} (Decisão {inconsistencia['decisao']})")
                print(f"    Resultado: {inconsistencia['resultado_sumario']}")
                print(f"    Contradição: {inconsistencia['contradicao']}")
                print(f"    Tipo: {inconsistencia['tipo']}")
        else:
            print("\n✅ Nenhuma inconsistência encontrada!")
        
        return self.resultados_encontrados, self.inconsistencias

def main():
    diretorio_fragmentos = '../fragmentos'
    validador = ValidadorResultados(diretorio_fragmentos)
    resultados, inconsistencias = validador.analisar_todos_fragmentos()
    
    # Salvar relatório
    with open('../RELATORIO_VALIDACAO_RESULTADOS.md', 'w', encoding='utf-8') as f:
        f.write("# RELATÓRIO DE VALIDAÇÃO DOS RESULTADOS - BPC/LOAS\n\n")
        f.write("**Data:** 07/08/2025\n")
        f.write("**Objetivo:** Validar a consistência dos parâmetros de classificação dos resultados\n\n")
        
        f.write("## 📊 RESUMO EXECUTIVO\n\n")
        f.write(f"- **Total de decisões analisadas:** {validador.decisoes_analisadas}\n")
        f.write(f"- **Inconsistências encontradas:** {len(inconsistencias)}\n\n")
        
        f.write("## 📈 DISTRIBUIÇÃO DOS RESULTADOS\n\n")
        for resultado, quantidade in resultados.most_common():
            percentual = (quantidade / validador.decisoes_analisadas) * 100
            f.write(f"- **{resultado}:** {quantidade} ({percentual:.1f}%)\n")
        
        if inconsistencias:
            f.write("\n## ⚠️ INCONSISTÊNCIAS DETECTADAS\n\n")
            for inconsistencia in inconsistencias:
                f.write(f"### {inconsistencia['arquivo']} - Decisão {inconsistencia['decisao']}\n")
                f.write(f"- **Resultado no sumário:** {inconsistencia['resultado_sumario']}\n")
                f.write(f"- **Contradição encontrada:** {inconsistencia['contradicao']}\n")
                f.write(f"- **Tipo:** {inconsistencia['tipo']}\n\n")
        
        f.write("\n## 🔍 METODOLOGIA\n\n")
        f.write("1. **Extração de resultados:** Busca por padrões específicos nos sumários executivos\n")
        f.write("2. **Verificação de consistência:** Comparação entre resultado declarado e conteúdo textual\n")
        f.write("3. **Identificação de contradições:** Detecção de palavras que contradizem o resultado declarado\n")
        f.write("4. **Análise estatística:** Contagem e percentualização dos resultados\n")

if __name__ == "__main__":
    main() 