#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script melhorado para processar decisões judiciais BPC/LOAS usando padrões identificados
"""

import re
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple

class ProcessadorDecisoesV3:
    def __init__(self):
        self.decisoes = []
        self.contador = 0
        # Padrões identificados pelo usuário
        self.padrao_inicio = r'Poder Judiciário.*?RECURSO CÍVEL.*?RELATOR.*?VOTO'
        self.padrao_fim = r'Identificações de pessoas físicas foram ocultadas'
        
    def extrair_decisoes_completas(self, conteudo: str) -> List[str]:
        """Extrai decisões completas usando os padrões identificados."""
        print("Extraindo decisões usando padrões identificados...")
        
        # Encontrar todas as ocorrências do padrão de fim
        padroes_fim = list(re.finditer(self.padrao_fim, conteudo, re.IGNORECASE))
        print(f"Encontrados {len(padroes_fim)} padrões de fim")
        
        decisoes_completas = []
        posicao_atual = 0
        
        for i, match_fim in enumerate(padroes_fim):
            fim = match_fim.end()
            
            # Encontrar o início da decisão (padrão anterior)
            padrao_inicio_match = re.search(self.padrao_inicio, conteudo[posicao_atual:fim], re.IGNORECASE | re.DOTALL)
            
            if padrao_inicio_match:
                inicio = posicao_atual + padrao_inicio_match.start()
                decisao_completa = conteudo[inicio:fim].strip()
                
                if len(decisao_completa) > 500:  # Filtrar apenas decisões com conteúdo significativo
                    decisoes_completas.append(decisao_completa)
                
                posicao_atual = fim
            else:
                # Se não encontrar padrão de início, procurar pelo próximo padrão de fim
                posicao_atual = fim
        
        print(f"Extraídas {len(decisoes_completas)} decisões completas")
        return decisoes_completas
    
    def extrair_informacoes(self, decisao: str) -> Dict:
        """Extrai informações específicas da decisão."""
        info = {
            'recorrente': '',
            'recorrido': '',
            'tipo_beneficio': '',
            'patologias': '',
            'data_pedido': '',
            'resultado_recurso': '',
            'decisao_final': '',
            'numero_processo': '',
            'relator': '',
            'data_decisao': ''
        }
        
        # Extrair número do processo
        processo_match = re.search(r'RECURSO CÍVEL Nº (\d+[.-]\d+[.-]\d+[.-]\d+[.-]\d+)', decisao)
        if processo_match:
            info['numero_processo'] = processo_match.group(1)
        
        # Extrair relator (melhorado)
        relator_match = re.search(r'RELATOR[A]?:?\s*([^,\n]+?)(?:\s+VOTO|\s*$)', decisao)
        if relator_match:
            info['relator'] = relator_match.group(1).strip()
        
        # Extrair data da decisão
        data_match = re.search(r'(\d{2}/\d{2}/\d{4})', decisao)
        if data_match:
            info['data_decisao'] = data_match.group(1)
        
        # Determinar tipo de benefício
        if re.search(r'BPC|LOAS|benefício assistencial|prestação continuada', decisao, re.IGNORECASE):
            if re.search(r'deficiência|deficiente|impedimento|CID', decisao, re.IGNORECASE):
                info['tipo_beneficio'] = 'BPC Deficiente'
            elif re.search(r'idoso|idade|65 anos', decisao, re.IGNORECASE):
                info['tipo_beneficio'] = 'BPC Idoso'
            else:
                info['tipo_beneficio'] = 'BPC (tipo não especificado)'
        
        # Extrair patologias (melhorado)
        patologias = []
        padroes_patologia = [
            r'CID[-\s]?(\d+[.]?\d*)',
            r'(epilepsia|diabetes|depressão|TDAH|autismo|neoplasia|AVC|esclerose|paralisia|amputação)',
            r'(câncer|tumor|maligno|metástase)',
            r'(hipertensão|cardiopatia|insuficiência cardíaca)',
            r'(artrite|artrose|osteoporose)',
            r'(cegueira|surdez|deficiência visual|deficiência auditiva)',
            r'(paraplegia|tetraplegia|hemiplegia)',
            r'(síndrome de down|síndrome de asperger)',
            r'(esquizofrenia|transtorno bipolar|ansiedade)',
            r'(diabetes insulinodependente|diabetes tipo 1|diabetes tipo 2)',
            r'(fibromialgia|espondilite|artrite reumatoide)',
            r'(parkinson|alzheimer|demência)',
            r'(insuficiência renal|nefropatia)',
            r'(hepatite|cirrose|insuficiência hepática)',
            r'(tuberculose|hanseníase)'
        ]
        
        for padrao in padroes_patologia:
            matches = re.finditer(padrao, decisao, re.IGNORECASE)
            for match in matches:
                patologia = match.group(1) if match.groups() else match.group(0)
                if patologia not in patologias:
                    patologias.append(patologia)
        
        info['patologias'] = ', '.join(patologias) if patologias else 'Não identificadas'
        
        # Extrair data do pedido (melhorado)
        data_pedido_match = re.search(r'requerimento.*?(\d{2}/\d{2}/\d{4})', decisao, re.IGNORECASE)
        if data_pedido_match:
            info['data_pedido'] = data_pedido_match.group(1)
        else:
            # Tentar extrair do número do processo (ano)
            ano_match = re.search(r'(\d{4})', info['numero_processo'])
            if ano_match:
                info['data_pedido'] = f"Ano {ano_match.group(1)}"
        
        # Determinar resultado do recurso (melhorado)
        if re.search(r'PROVIDO|PROVIDA|CONCEDIDO|DEFERIDO|PROCEDENTE', decisao, re.IGNORECASE):
            info['resultado_recurso'] = 'PROVIDO'
        elif re.search(r'IMPROVIDO|IMPROVIDA|INDEFERIDO|NEGADO|IMPROCEDENTE', decisao, re.IGNORECASE):
            info['resultado_recurso'] = 'IMPROVIDO'
        else:
            info['resultado_recurso'] = 'Não especificado'
        
        # Determinar decisão final (melhorado)
        if re.search(r'benefício.*?concedido|procedente|deferido|provido', decisao, re.IGNORECASE):
            info['decisao_final'] = 'BENEFÍCIO CONCEDIDO'
        elif re.search(r'improcedente|indeferido|negado|improvedido', decisao, re.IGNORECASE):
            info['decisao_final'] = 'BENEFÍCIO NEGADO'
        else:
            info['decisao_final'] = 'Não especificado'
        
        # Extrair recorrente e recorrido (melhorado)
        if 'INSS' in decisao and 'parte autora' in decisao.lower():
            info['recorrente'] = 'Parte Autora'
            info['recorrido'] = 'INSS'
        elif 'INSS' in decisao:
            info['recorrente'] = 'INSS'
            info['recorrido'] = 'Parte Autora'
        else:
            info['recorrente'] = 'Não identificado'
            info['recorrido'] = 'Não identificado'
        
        return info
    
    def criar_sumario_executivo(self, info: Dict) -> str:
        """Cria o sumário executivo com as informações extraídas."""
        sumario = f"""# SUMÁRIO EXECUTIVO - DECISÃO JUDICIAL BPC/LOAS

## Informações Gerais
- **Número do Processo**: {info['numero_processo']}
- **Relator**: {info['relator']}
- **Data da Decisão**: {info['data_decisao']}

## Dados das Partes
- **Recorrente**: {info['recorrente']}
- **Recorrido**: {info['recorrido']}

## Informações do Benefício
- **Tipo de Benefício**: {info['tipo_beneficio']}
- **Patologias do Requerente**: {info['patologias']}
- **Data do Pedido**: {info['data_pedido']}

## Resultado
- **Resultado do Recurso**: {info['resultado_recurso']}
- **Decisão Final**: {info['decisao_final']}

---
"""
        return sumario
    
    def processar_arquivo(self, caminho_arquivo: str, diretorio_saida: str):
        """Processa um arquivo de decisões usando padrões identificados."""
        print(f"Processando arquivo: {caminho_arquivo}")
        
        try:
            with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
        except UnicodeDecodeError:
            with open(caminho_arquivo, 'r', encoding='latin-1') as f:
                conteudo = f.read()
        
        # Extrair decisões completas usando padrões identificados
        decisoes = self.extrair_decisoes_completas(conteudo)
        
        total_decisoes = 0
        
        for i, decisao in enumerate(decisoes):
            self.contador += 1
            info = self.extrair_informacoes(decisao)
            
            # Criar nome do arquivo
            numero_processo_limpo = re.sub(r'[^\w]', '_', info['numero_processo'])
            nome_arquivo = f"decisao_{self.contador:03d}_{numero_processo_limpo}.md"
            caminho_arquivo_saida = os.path.join(diretorio_saida, nome_arquivo)
            
            # Criar conteúdo do arquivo
            sumario = self.criar_sumario_executivo(info)
            conteudo_completo = f"{sumario}\n## DECISÃO COMPLETA\n\n{decisao}"
            
            # Salvar arquivo
            with open(caminho_arquivo_saida, 'w', encoding='utf-8') as f:
                f.write(conteudo_completo)
            
            print(f"Criado arquivo: {nome_arquivo}")
            total_decisoes += 1
        
        print(f"Total de decisões processadas no arquivo: {total_decisoes}")
    
    def processar_todos_arquivos(self, arquivos: List[str], diretorio_saida: str):
        """Processa todos os arquivos de decisões."""
        # Criar diretório de saída se não existir
        os.makedirs(diretorio_saida, exist_ok=True)
        
        for arquivo in arquivos:
            if os.path.exists(arquivo):
                self.processar_arquivo(arquivo, diretorio_saida)
            else:
                print(f"Arquivo não encontrado: {arquivo}")
        
        print(f"\nProcessamento concluído! Total de {self.contador} decisões fragmentadas.")

def main():
    """Função principal."""
    # Arquivos a serem processados
    arquivos = [
        "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/acordaos parte 1.md",
        "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/acordaos formatados parte 2.md",
        "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/acordaos formatados parte 3.md"
    ]
    
    # Diretório de saída
    diretorio_saida = "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analise INSS - BPC/fragmentos/decisoes_fragmentadas_v3"
    
    # Processar arquivos
    processador = ProcessadorDecisoesV3()
    processador.processar_todos_arquivos(arquivos, diretorio_saida)

if __name__ == "__main__":
    main() 