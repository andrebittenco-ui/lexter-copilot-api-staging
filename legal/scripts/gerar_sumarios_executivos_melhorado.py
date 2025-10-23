#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script melhorado para gerar sumários executivos para cada decisão nos fragmentos
Corrige a prioridade de classificação e adiciona palavras-chave específicas
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class GeradorSumariosExecutivosMelhorado:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def extrair_informacoes_decisao(self, conteudo_decisao: str) -> Dict[str, str]:
        """Extrai informações da decisão para gerar o sumário com critérios melhorados"""
        info = {
            'relator': 'Não identificado',
            'tribunal': 'Não identificado',
            'recorrente': 'Parte autora',
            'recorrido': 'INSS',
            'tipo_beneficio': 'Benefício Assistencial',
            'data_pedido': 'Não identificada',
            'resultado_recurso': 'Não identificado',
            'decisao_final': 'Não identificada',
            'palavras_chave': []
        }
        
        # Extrai relator
        relator_match = re.search(r'RELATOR[A-Z\s]*:?\s*([A-Z\s]+)', conteudo_decisao, re.IGNORECASE)
        if relator_match:
            info['relator'] = relator_match.group(1).strip()
        
        # Extrai tribunal
        tribunal_match = re.search(r'TRIBUNAL\s+([A-Z\s0-9ª]+)', conteudo_decisao, re.IGNORECASE)
        if tribunal_match:
            info['tribunal'] = tribunal_match.group(1).strip()
        else:
            # Busca por padrões alternativos
            if re.search(r'TRF4', conteudo_decisao, re.IGNORECASE):
                info['tribunal'] = 'TRF4'
            elif re.search(r'JUSTIÇA FEDERAL', conteudo_decisao, re.IGNORECASE):
                info['tribunal'] = 'Justiça Federal'
        
        # Determina tipo de benefício com prioridade para deficiência
        # CRITÉRIO MELHORADO: Deficiência tem prioridade sobre idoso
        if re.search(r'deficiência|deficiente|incapacidade|laudo|médico|exames|CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa com Deficiência)'
        elif re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa Idosa)'
        
        # Extrai resultado do recurso
        if re.search(r'PROVIDO|PROCEDENTE|FAVORÁVEL|CONCEDIDO|DEFERIDO', conteudo_decisao, re.IGNORECASE):
            info['resultado_recurso'] = 'Provido'
            info['decisao_final'] = 'Benefício concedido'
        elif re.search(r'IMPROVIDO|IMPROCEDENTE|DESFAVORÁVEL|NEGADO|INDEFERIDO', conteudo_decisao, re.IGNORECASE):
            info['resultado_recurso'] = 'Improvido'
            info['decisao_final'] = 'Benefício negado'
        else:
            info['resultado_recurso'] = 'Não identificado'
            info['decisao_final'] = 'Não identificada'
        
        # Extrai data do pedido administrativo
        data_match = re.search(r'(\d{2}/\d{2}/\d{4})', conteudo_decisao)
        if data_match:
            info['data_pedido'] = data_match.group(1)
        
        # Gera palavras-chave com critérios melhorados
        palavras_chave = []
        
        # Palavras-chave para BPC Deficiência (prioridade)
        if re.search(r'deficiência|deficiente|incapacidade', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Deficiência')
        if re.search(r'laudo|médico|exames|pericial', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Laudo médico')
        if re.search(r'CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Diagnóstico médico')
        
        # Palavras-chave para BPC Idoso (sem prioridade)
        if re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Idoso')
        
        # Palavras-chave gerais
        if re.search(r'renda|per capita|1/4|salário mínimo', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Renda familiar')
        if re.search(r'miserabilidade|vulnerabilidade|hipossuficiência', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Miserabilidade')
        if re.search(r'depressão|epilepsia|diabetes|autismo|TEA', conteudo_decisao, re.IGNORECASE):
            palavras_chave.extend(re.findall(r'depressão|epilepsia|diabetes|autismo|TEA', conteudo_decisao, re.IGNORECASE))
        
        info['palavras_chave'] = list(set(palavras_chave))  # Remove duplicatas
        
        return info
    
    def gerar_sumario_executivo(self, info: Dict[str, str], numero_decisao: int, numero_fragmento: int) -> str:
        """Gera o sumário executivo no formato especificado"""
        sumario = f"""## SUMÁRIO EXECUTIVO - DECISÃO {numero_decisao} (Fragmento {numero_fragmento:03d})

- **Relator(a):** {info['relator']}
- **Tribunal:** {info['tribunal']}
- **Recorrente:** {info['recorrente']}
- **Recorrido(a):** {info['recorrido']}
- **Tipo de Benefício:** {info['tipo_beneficio']}
- **Data do Pedido Administrativo:** {info['data_pedido']}
- **Resultado do Recurso:** {info['resultado_recurso']}
- **Decisão Final:** {info['decisao_final']}
- **Palavras-chave:** {', '.join(info['palavras_chave']) if info['palavras_chave'] else 'Não identificadas'}

---
"""
        return sumario
    
    def processar_fragmento(self, caminho_fragmento: Path) -> List[str]:
        """Processa um fragmento e gera sumários para todas as decisões"""
        sumarios = []
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Extrai número do fragmento
        numero_fragmento = int(caminho_fragmento.name.split('_')[1])
        
        # Divide por decisões
        partes_decisao = re.split(r'## DECISÃO \d+', conteudo)
        
        for i, parte_decisao in enumerate(partes_decisao[1:], 1):  # Pula primeira parte (cabeçalho)
            # Extrai informações da decisão
            info = self.extrair_informacoes_decisao(parte_decisao)
            
            # Gera sumário executivo
            sumario = self.gerar_sumario_executivo(info, i, numero_fragmento)
            sumarios.append(sumario)
        
        return sumarios
    
    def gerar_sumarios_todos_fragmentos(self):
        """Gera sumários executivos para todos os fragmentos"""
        print("🔍 Gerando sumários executivos melhorados para todas as decisões...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        todos_sumarios = []
        estatisticas = {'deficiencia': 0, 'idoso': 0, 'nao_identificado': 0}
        
        for fragmento in fragmentos:
            print(f"📄 Processando: {fragmento.name}")
            sumarios_fragmento = self.processar_fragmento(fragmento)
            todos_sumarios.extend(sumarios_fragmento)
            
            # Conta estatísticas
            for sumario in sumarios_fragmento:
                if 'Pessoa com Deficiência' in sumario:
                    estatisticas['deficiencia'] += 1
                elif 'Pessoa Idosa' in sumario:
                    estatisticas['idoso'] += 1
                else:
                    estatisticas['nao_identificado'] += 1
        
        # Salva todos os sumários em um arquivo
        caminho_saida = self.pasta_fragmentos.parent / "SUMARIOS_EXECUTIVOS_MELHORADOS.md"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write("# SUMÁRIOS EXECUTIVOS MELHORADOS - TODAS AS DECISÕES BPC/LOAS\n\n")
            f.write(f"**Total de Decisões:** {len(todos_sumarios)}\n")
            f.write(f"**Fragmentos Analisados:** {len(fragmentos)}\n\n")
            f.write("## 📊 ESTATÍSTICAS DE CLASSIFICAÇÃO\n\n")
            f.write(f"- **BPC Deficiência:** {estatisticas['deficiencia']} casos ({estatisticas['deficiencia']/len(todos_sumarios)*100:.1f}%)\n")
            f.write(f"- **BPC Idoso:** {estatisticas['idoso']} casos ({estatisticas['idoso']/len(todos_sumarios)*100:.1f}%)\n")
            f.write(f"- **Não identificado:** {estatisticas['nao_identificado']} casos ({estatisticas['nao_identificado']/len(todos_sumarios)*100:.1f}%)\n\n")
            f.write("## 🔧 MELHORIAS IMPLEMENTADAS\n\n")
            f.write("1. **Prioridade corrigida:** Deficiência tem prioridade sobre idoso\n")
            f.write("2. **Palavras-chave expandidas:** Adicionados 'laudo', 'médico', 'exames', 'CID', 'patologia', 'diagnóstico'\n")
            f.write("3. **Classificação mais precisa:** Baseada em critérios médicos e jurídicos\n\n")
            f.write("---\n\n")
            
            for sumario in todos_sumarios:
                f.write(sumario)
        
        print(f"✅ Sumários executivos melhorados gerados: {len(todos_sumarios)} decisões")
        print(f"📁 Arquivo salvo em: {caminho_saida}")
        print(f"📊 Estatísticas: {estatisticas['deficiencia']} deficiência, {estatisticas['idoso']} idoso, {estatisticas['nao_identificado']} não identificado")
        
        return todos_sumarios, estatisticas
    
    def analisar_fragmentos_melhorado(self):
        """Analisa os fragmentos com critérios melhorados"""
        print("🔍 Analisando fragmentos com critérios melhorados...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        estatisticas_por_parte = {
            'parte_1': {'total': 0, 'deficiencia': 0, 'idoso': 0, 'nao_identificado': 0},
            'parte_2': {'total': 0, 'deficiencia': 0, 'idoso': 0, 'nao_identificado': 0}
        }
        
        for fragmento in fragmentos:
            numero_fragmento = int(fragmento.name.split('_')[1])
            
            # Determina se é parte 1 ou parte 2
            if numero_fragmento <= 12:
                parte = 'parte_1'
            else:
                parte = 'parte_2'
            
            print(f"📄 Analisando {fragmento.name} ({parte})")
            
            with open(fragmento, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Conta decisões
            decisoes = len(re.findall(r'## DECISÃO \d+', conteudo))
            estatisticas_por_parte[parte]['total'] += decisoes
            
            # Analisa cada decisão
            partes_decisao = re.split(r'## DECISÃO \d+', conteudo)
            
            for parte_decisao in partes_decisao[1:]:  # Pula primeira parte (cabeçalho)
                # Aplica critérios melhorados
                if re.search(r'deficiência|deficiente|incapacidade|laudo|médico|exames|CID|patologia|diagnóstico', parte_decisao, re.IGNORECASE):
                    estatisticas_por_parte[parte]['deficiencia'] += 1
                elif re.search(r'idoso|65 anos|idade avançada', parte_decisao, re.IGNORECASE):
                    estatisticas_por_parte[parte]['idoso'] += 1
                else:
                    estatisticas_por_parte[parte]['nao_identificado'] += 1
        
        # Exibe resultados
        print("\n" + "="*80)
        print("📊 ANÁLISE MELHORADA POR PARTE")
        print("="*80)
        
        for parte, stats in estatisticas_por_parte.items():
            print(f"\n🔍 {parte.upper()}:")
            print(f"   Total de decisões: {stats['total']}")
            print(f"   BPC Deficiência: {stats['deficiencia']} ({stats['deficiencia']/stats['total']*100:.1f}%)")
            print(f"   BPC Idoso: {stats['idoso']} ({stats['idoso']/stats['total']*100:.1f}%)")
            print(f"   Não identificado: {stats['nao_identificado']} ({stats['nao_identificado']/stats['total']*100:.1f}%)")
        
        return estatisticas_por_parte

def main():
    gerador = GeradorSumariosExecutivosMelhorado()
    
    # Analisa fragmentos com critérios melhorados
    print("=" * 80)
    print("📋 ANÁLISE MELHORADA DOS FRAGMENTOS")
    print("=" * 80)
    estatisticas_analise = gerador.analisar_fragmentos_melhorado()
    
    # Gera sumários melhorados
    print("\n" + "=" * 80)
    print("📋 GERANDO SUMÁRIOS EXECUTIVOS MELHORADOS")
    print("=" * 80)
    todos_sumarios, estatisticas_sumarios = gerador.gerar_sumarios_todos_fragmentos()
    
    print("\n" + "=" * 80)
    print("✅ PROCESSO CONCLUÍDO!")
    print("=" * 80)
    print(f"📊 Total de sumários gerados: {len(todos_sumarios)}")
    print(f"📁 Arquivo criado: legal/Analise INSS - BPC/SUMARIOS_EXECUTIVOS_MELHORADOS.md")
    print("\n🔧 MELHORIAS IMPLEMENTADAS:")
    print("✅ Prioridade corrigida: Deficiência > Idoso")
    print("✅ Palavras-chave expandidas: laudo, médico, exames, CID, patologia, diagnóstico")
    print("✅ Classificação mais precisa baseada em critérios médicos")

if __name__ == "__main__":
    main() 