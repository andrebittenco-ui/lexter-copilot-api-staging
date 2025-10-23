#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar sumários executivos para cada decisão nos fragmentos
Segue a estrutura especificada pelo usuário
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class GeradorSumariosExecutivos:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def extrair_informacoes_decisao(self, conteudo_decisao: str) -> Dict[str, str]:
        """Extrai informações da decisão para gerar o sumário"""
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
        
        # Determina tipo de benefício
        if re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa Idosa)'
        elif re.search(r'deficiência|deficiente|incapacidade', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa com Deficiência)'
        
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
        
        # Gera palavras-chave
        palavras_chave = []
        if re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Idoso')
        if re.search(r'deficiência|deficiente|incapacidade', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Deficiência')
        if re.search(r'renda|per capita|1/4|salário mínimo', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Renda familiar')
        if re.search(r'miserabilidade|vulnerabilidade|hipossuficiência', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Miserabilidade')
        if re.search(r'laudo|pericial|médico', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Laudo pericial')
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
        print("🔍 Gerando sumários executivos para todas as decisões...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        todos_sumarios = []
        
        for fragmento in fragmentos:
            print(f"📄 Processando: {fragmento.name}")
            sumarios_fragmento = self.processar_fragmento(fragmento)
            todos_sumarios.extend(sumarios_fragmento)
        
        # Salva todos os sumários em um arquivo
        caminho_saida = self.pasta_fragmentos.parent / "SUMARIOS_EXECUTIVOS_TODAS_DECISOES.md"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write("# SUMÁRIOS EXECUTIVOS - TODAS AS DECISÕES BPC/LOAS\n\n")
            f.write(f"**Total de Decisões:** {len(todos_sumarios)}\n")
            f.write(f"**Fragmentos Analisados:** {len(fragmentos)}\n\n")
            f.write("---\n\n")
            
            for sumario in todos_sumarios:
                f.write(sumario)
        
        print(f"✅ Sumários executivos gerados: {len(todos_sumarios)} decisões")
        print(f"📁 Arquivo salvo em: {caminho_saida}")
        
        return todos_sumarios
    
    def gerar_sumarios_por_fragmento(self):
        """Gera sumários executivos separados por fragmento"""
        print("🔍 Gerando sumários executivos por fragmento...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            print(f"📄 Processando: {fragmento.name}")
            
            # Gera sumários para o fragmento
            sumarios = self.processar_fragmento(fragmento)
            
            # Salva em arquivo separado
            nome_arquivo = f"sumarios_{fragmento.name.replace('.md', '')}.md"
            caminho_saida = self.pasta_fragmentos / nome_arquivo
            
            with open(caminho_saida, 'w', encoding='utf-8') as f:
                f.write(f"# SUMÁRIOS EXECUTIVOS - {fragmento.name.upper()}\n\n")
                f.write(f"**Total de Decisões:** {len(sumarios)}\n\n")
                f.write("---\n\n")
                
                for sumario in sumarios:
                    f.write(sumario)
            
            print(f"   ✅ {len(sumarios)} sumários gerados em: {nome_arquivo}")

def main():
    gerador = GeradorSumariosExecutivos()
    
    # Gera sumários consolidados
    print("=" * 80)
    print("📋 GERANDO SUMÁRIOS EXECUTIVOS CONSOLIDADOS")
    print("=" * 80)
    todos_sumarios = gerador.gerar_sumarios_todos_fragmentos()
    
    # Gera sumários por fragmento
    print("\n" + "=" * 80)
    print("📋 GERANDO SUMÁRIOS EXECUTIVOS POR FRAGMENTO")
    print("=" * 80)
    gerador.gerar_sumarios_por_fragmento()
    
    print("\n" + "=" * 80)
    print("✅ PROCESSO CONCLUÍDO!")
    print("=" * 80)
    print(f"📊 Total de sumários gerados: {len(todos_sumarios)}")
    print("📁 Arquivos criados na pasta: legal/Analise INSS - BPC/")

if __name__ == "__main__":
    main() 