#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para validar a consistência dos parâmetros de classificação entre fragmentos antigos e novos
"""

import os
import re
import glob
from collections import defaultdict, Counter

class ValidadorClassificacao:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        self.patologias_encontradas = Counter()
        self.decisoes_por_fragmento = defaultdict(list)
        self.inconsistencias = []
        
        # Parâmetros de classificação originais (do relatório antigo)
        self.patologias_originais = {
            'autismo': ['autismo', 'tea'],
            'cegueira': ['cegueira', 'deficiência visual'],
            'depressão': ['depressão', 'depressivo'],
            'amputação': ['amputação', 'amputado'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'diabetes': ['diabetes', 'diabético'],
            'epilepsia': ['epilepsia', 'epiléptico'],
            'paralisia': ['paralisia', 'paralítico'],
            'parkinson': ['parkinson'],
            'tdah': ['tdah', 'transtorno de déficit de atenção']
        }
        
        # Parâmetros de classificação atuais (do script novo)
        self.patologias_atuais = {
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista'],
            'cegueira': ['cegueira', 'deficiência visual', 'cego'],
            'depressão': ['depressão', 'depressivo', 'transtorno depressivo'],
            'amputação': ['amputação', 'amputado', 'membro amputado'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor', 'maligno'],
            'diabetes': ['diabetes', 'diabético'],
            'epilepsia': ['epilepsia', 'epiléptico', 'convulsão'],
            'paralisia': ['paralisia', 'paralítico', 'paralisado'],
            'parkinson': ['parkinson', 'parkinsoniano'],
            'tdah': ['tdah', 'transtorno de déficit de atenção'],
            'esquizofrenia': ['esquizofrenia', 'esquizofrênico'],
            'espondilolistese': ['espondilolistese'],
            'escoliose': ['escoliose'],
            'espondilose': ['espondilose'],
            'hiv': ['hiv', 'aids', 'síndrome da imunodeficiência'],
            'alzheimer': ['alzheimer', 'demência'],
            'esclerose': ['esclerose', 'esclerose múltipla'],
            'síndrome de down': ['síndrome de down', 'down'],
            'deficiência intelectual': ['deficiência intelectual', 'retardo mental'],
            'deficiência física': ['deficiência física', 'deficiência motora']
        }
    
    def analisar_fragmento(self, arquivo):
        """Analisa um fragmento específico"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        conteudo_lower = conteudo.lower()
        
        # Contar ocorrências de cada patologia
        patologias_fragmento = {}
        
        # Usar parâmetros atuais para análise
        for patologia, variantes in self.patologias_atuais.items():
            count = 0
            for variante in variantes:
                count += conteudo_lower.count(variante)
            if count > 0:
                patologias_fragmento[patologia] = count
        
        return {
            'arquivo': os.path.basename(arquivo),
            'patologias': patologias_fragmento,
            'tamanho': len(conteudo),
            'processos': re.findall(r'\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}', conteudo)
        }
    
    def validar_consistencia(self):
        """Valida a consistência entre parâmetros antigos e novos"""
        print("=== VALIDAÇÃO DE CONSISTÊNCIA ===\n")
        
        # Verificar diferenças entre parâmetros
        print("1. COMPARAÇÃO DE PARÂMETROS DE CLASSIFICAÇÃO:")
        print("   Parâmetros originais vs. atuais:")
        
        for patologia in self.patologias_originais:
            if patologia in self.patologias_atuais:
                originais = set(self.patologias_originais[patologia])
                atuais = set(self.patologias_atuais[patologia])
                
                if originais != atuais:
                    novos = atuais - originais
                    removidos = originais - atuais
                    print(f"   ⚠️  {patologia.upper()}:")
                    if novos:
                        print(f"      + Novos: {', '.join(novos)}")
                    if removidos:
                        print(f"      - Removidos: {', '.join(removidos)}")
                else:
                    print(f"   ✅ {patologia.upper()}: Consistente")
            else:
                print(f"   ❌ {patologia.upper()}: Não encontrada nos parâmetros atuais")
        
        # Verificar novas patologias
        novas_patologias = set(self.patologias_atuais.keys()) - set(self.patologias_originais.keys())
        if novas_patologias:
            print(f"\n   🆕 Novas patologias adicionadas:")
            for patologia in novas_patologias:
                print(f"      + {patologia}: {', '.join(self.patologias_atuais[patologia])}")
        
        print("\n2. ANÁLISE DOS FRAGMENTOS:")
        
        # Analisar fragmentos antigos (01-12) vs novos (13-47)
        fragmentos_antigos = []
        fragmentos_novos = []
        
        for i in range(1, 48):
            arquivo = f"fragmento_{i:03d}_decisoes.md"
            caminho = os.path.join(self.diretorio_fragmentos, arquivo)
            
            if os.path.exists(caminho):
                resultado = self.analisar_fragmento(caminho)
                
                if i <= 12:
                    fragmentos_antigos.append(resultado)
                else:
                    fragmentos_novos.append(resultado)
        
        print(f"   Fragmentos antigos (01-12): {len(fragmentos_antigos)}")
        print(f"   Fragmentos novos (13-47): {len(fragmentos_novos)}")
        
        # Comparar distribuição de patologias
        print("\n3. DISTRIBUIÇÃO DE PATOLOGIAS:")
        
        patologias_antigas = Counter()
        patologias_novas = Counter()
        
        for fragmento in fragmentos_antigos:
            for patologia, count in fragmento['patologias'].items():
                patologias_antigas[patologia] += count
        
        for fragmento in fragmentos_novos:
            for patologia, count in fragmento['patologias'].items():
                patologias_novas[patologia] += count
        
        print("   Fragmentos antigos (01-12):")
        for patologia, count in patologias_antigas.most_common(10):
            print(f"      {patologia}: {count}")
        
        print("\n   Fragmentos novos (13-47):")
        for patologia, count in patologias_novas.most_common(10):
            print(f"      {patologia}: {count}")
        
        # Verificar inconsistências
        print("\n4. INCONSISTÊNCIAS IDENTIFICADAS:")
        
        # Verificar se há patologias que aparecem muito mais nos novos fragmentos
        for patologia in set(patologias_antigas.keys()) | set(patologias_novas.keys()):
            antiga = patologias_antigas.get(patologia, 0)
            nova = patologias_novas.get(patologia, 0)
            
            if antiga > 0 and nova > 0:
                proporcao = nova / (antiga + nova)
                if proporcao > 0.8:  # Se mais de 80% das ocorrências estão nos novos fragmentos
                    print(f"   ⚠️  {patologia}: {antiga} (antigas) vs {nova} (novas) - Possível inconsistência")
        
        return {
            'fragmentos_antigos': len(fragmentos_antigos),
            'fragmentos_novos': len(fragmentos_novos),
            'patologias_antigas': dict(patologias_antigas),
            'patologias_novas': dict(patologias_novas)
        }

def main():
    diretorio_fragmentos = os.path.join(os.path.dirname(__file__), '..', 'fragmentos')
    validador = ValidadorClassificacao(diretorio_fragmentos)
    
    resultado = validador.validar_consistencia()
    
    print(f"\n=== RESUMO DA VALIDAÇÃO ===")
    print(f"Fragmentos antigos analisados: {resultado['fragmentos_antigos']}")
    print(f"Fragmentos novos analisados: {resultado['fragmentos_novos']}")
    print(f"Patologias diferentes encontradas: {len(set(resultado['patologias_antigas'].keys()) | set(resultado['patologias_novas'].keys()))}")

if __name__ == "__main__":
    main() 