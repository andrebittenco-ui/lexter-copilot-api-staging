#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extrator Melhorado de Fragmentos BPC/LOAS
VERSÃO 1.0 - Baseado na análise de 20 fragmentos
Implementa extração contextual e validação cruzada
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple, Optional
from datetime import datetime
import json

class ExtratorFragmentosMelhorado:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Padrões para extração de informações específicas
        self.padroes_relator = [
            r'RELATOR[A]?\s*:\s*([A-Z\s]+)',
            r'Juiz[ao]?\s+Federal\s+([A-Z\s]+)',
            r'Desembargador[ao]?\s+Federal\s+([A-Z\s]+)',
            r'Ministr[ao]?\s+([A-Z\s]+)',
            r'VOTO\s+([A-Z\s]+)',
            r'RELATÓRIO\s+([A-Z\s]+)'
        ]
        
        self.padroes_tribunal = [
            r'TRIBUNAL\s+([A-Z\s]+)',
            r'JUSTIÇA\s+([A-Z\s]+)',
            r'PODER\s+JUDICIÁRIO\s+([A-Z\s]+)',
            r'TRF\s*(\d+)\s*ª?\s*REGIÃO',
            r'TJ\s*([A-Z\s]+)',
            r'STJ',
            r'STF'
        ]
        
        # Padrões para patologias específicas
        self.padroes_patologia = [
            r'CID[-\s]*(\d+[\.-]\d+)',
            r'diagnóstico\s+de\s+([^,\.]+)',
            r'portador[ao]?\s+de\s+([^,\.]+)',
            r'apresenta\s+([^,\.]+)',
            r'com\s+([^,\.]+)',
            r'portador[ao]?\s+([^,\.]+)',
            r'deficiência\s+([^,\.]+)',
            r'transtorno\s+([^,\.]+)',
            r'doença\s+([^,\.]+)'
        ]
        
        # Patologias comuns para validação
        self.patologias_comuns = {
            'depressão': ['depressão', 'depressivo', 'depressiva'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista'],
            'paralisia cerebral': ['paralisia cerebral', 'pc'],
            'esquizofrenia': ['esquizofrenia', 'esquizofrênico'],
            'diabetes': ['diabetes', 'diabético'],
            'epilepsia': ['epilepsia', 'epiléptico'],
            'cegueira': ['cegueira', 'cego', 'deficiência visual'],
            'deficiência mental': ['deficiência mental', 'retardo mental'],
            'deficiência física': ['deficiência física', 'deficiência motora'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'transtorno obsessivo': ['transtorno obsessivo', 'toc'],
            'tdah': ['tdah', 'transtorno do déficit de atenção']
        }
        
        # Padrões para informações econômicas
        self.padroes_renda = [
            r'renda\s+(?:de|total|familiar)\s+[R$]?\s*([\d\.,]+)',
            r'R\$\s*([\d\.,]+)\s+(?:mensal|por mês)',
            r'salário\s+(?:mínimo|de)\s+[R$]?\s*([\d\.,]+)',
            r'per capita\s+[R$]?\s*([\d\.,]+)'
        ]
        
        # Padrões para datas
        self.padroes_data = [
            r'(\d{2}/\d{2}/\d{4})',
            r'(\d{2}-\d{2}-\d{4})',
            r'(\d{2}\.\d{2}\.\d{4})'
        ]
        
        # Padrões para idade
        self.padroes_idade = [
            r'(\d+)\s+anos?\s+de\s+idade',
            r'idade\s+de\s+(\d+)\s+anos',
            r'nascido[ao]?\s+em\s+(\d{4})',
            r'(\d+)\s+anos'
        ]

    def extrair_informacoes_completas(self, texto: str) -> Dict:
        """Extrai informações completas do texto da decisão"""
        
        resultado = {
            'relator_completo': self._extrair_relator_completo(texto),
            'tribunal_completo': self._extrair_tribunal_completo(texto),
            'patologias_especificas': self._extrair_patologias_especificas(texto),
            'idade_requerente': self._extrair_idade_requerente(texto),
            'renda_familiar': self._extrair_renda_familiar(texto),
            'data_pedido': self._extrair_data_pedido(texto),
            'resultado_real': self._extrair_resultado_real(texto),
            'fundamentacao_principal': self._extrair_fundamentacao_principal(texto),
            'condicoes_especificas': self._extrair_condicoes_especificas(texto)
        }
        
        return resultado

    def _extrair_relator_completo(self, texto: str) -> str:
        """Extrai nome completo do relator"""
        
        for padrao in self.padroes_relator:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                # Buscar contexto completo
                for match in matches:
                    # Procurar por padrões mais completos
                    padrao_completo = rf'RELATOR[A]?\s*:\s*([A-Z\s]+(?:\s+[A-Z\s]+)*)'
                    matches_completos = re.findall(padrao_completo, texto, re.IGNORECASE)
                    if matches_completos:
                        return matches_completos[0].strip()
                    return match.strip()
        
        return "Não identificado"

    def _extrair_tribunal_completo(self, texto: str) -> str:
        """Extrai nome completo do tribunal"""
        
        for padrao in self.padroes_tribunal:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                # Buscar contexto completo
                padrao_completo = rf'TRIBUNAL\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)'
                matches_completos = re.findall(padrao_completo, texto, re.IGNORECASE)
                if matches_completos:
                    return matches_completos[0].strip()
                return matches[0].strip()
        
        return "Não identificado"

    def _extrair_patologias_especificas(self, texto: str) -> List[str]:
        """Extrai patologias específicas mencionadas no texto"""
        
        patologias_encontradas = set()
        
        # Buscar por padrões específicos
        for padrao in self.padroes_patologia:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            for match in matches:
                if match and len(match.strip()) > 3:
                    patologias_encontradas.add(match.strip().lower())
        
        # Buscar por patologias comuns mencionadas
        for patologia, variacoes in self.patologias_comuns.items():
            for variacao in variacoes:
                if re.search(rf'\b{variacao}\b', texto, re.IGNORECASE):
                    patologias_encontradas.add(patologia)
        
        # Buscar por CID
        cids = re.findall(r'CID[-\s]*(\d+[\.-]\d+)', texto, re.IGNORECASE)
        for cid in cids:
            patologias_encontradas.add(f"CID {cid}")
        
        return list(patologias_encontradas)

    def _extrair_idade_requerente(self, texto: str) -> Optional[int]:
        """Extrai idade do requerente"""
        
        for padrao in self.padroes_idade:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                try:
                    idade = int(matches[0])
                    if 0 <= idade <= 120:  # Validação básica
                        return idade
                except ValueError:
                    continue
        
        return None

    def _extrair_renda_familiar(self, texto: str) -> Dict:
        """Extrai informações de renda familiar"""
        
        resultado = {
            'valor_total': None,
            'per_capita': None,
            'composicao': [],
            'despesas': []
        }
        
        # Buscar valores de renda
        for padrao in self.padroes_renda:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                try:
                    valor = float(matches[0].replace('.', '').replace(',', '.'))
                    if not resultado['valor_total']:
                        resultado['valor_total'] = valor
                except ValueError:
                    continue
        
        # Buscar composição familiar
        composicao_padroes = [
            r'composição\s+familiar[:\s]*([^\.]+)',
            r'grupo\s+familiar[:\s]*([^\.]+)',
            r'núcleo\s+familiar[:\s]*([^\.]+)'
        ]
        
        for padrao in composicao_padroes:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                resultado['composicao'] = [m.strip() for m in matches[0].split(',')]
                break
        
        return resultado

    def _extrair_data_pedido(self, texto: str) -> Optional[str]:
        """Extrai data do pedido"""
        
        # Buscar por padrões de data
        for padrao in self.padroes_data:
            matches = re.findall(padrao, texto)
            if matches:
                return matches[0]
        
        # Buscar por contexto específico
        contexto_data = [
            r'requerimento\s+em\s+(\d{2}/\d{2}/\d{4})',
            r'pedido\s+em\s+(\d{2}/\d{2}/\d{4})',
            r'data\s+do\s+pedido[:\s]*(\d{2}/\d{2}/\d{4})'
        ]
        
        for padrao in contexto_data:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                return matches[0]
        
        return None

    def _extrair_resultado_real(self, texto: str) -> Dict:
        """Extrai resultado real da decisão"""
        
        resultado = {
            'provido': False,
            'negado': False,
            'parcial': False,
            'fundamentacao': ''
        }
        
        # Buscar por palavras-chave de resultado
        if re.search(r'\bprovido\b', texto, re.IGNORECASE):
            resultado['provido'] = True
        if re.search(r'\bnegado\b', texto, re.IGNORECASE):
            resultado['negado'] = True
        if re.search(r'\bparcial\b', texto, re.IGNORECASE):
            resultado['parcial'] = True
        
        # Extrair fundamentação
        fundamentacao_padroes = [
            r'fundamentação[:\s]*([^\.]+)',
            r'motivo[:\s]*([^\.]+)',
            r'razão[:\s]*([^\.]+)'
        ]
        
        for padrao in fundamentacao_padroes:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                resultado['fundamentacao'] = matches[0].strip()
                break
        
        return resultado

    def _extrair_fundamentacao_principal(self, texto: str) -> str:
        """Extrai fundamentação principal da decisão"""
        
        # Buscar por seções específicas
        secoes = [
            r'FUNDAMENTAÇÃO[:\s]*([^\.]+)',
            r'RAZÕES[:\s]*([^\.]+)',
            r'MOTIVOS[:\s]*([^\.]+)'
        ]
        
        for padrao in secoes:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                return matches[0].strip()
        
        return "Não identificada"

    def _extrair_condicoes_especificas(self, texto: str) -> List[str]:
        """Extrai condições específicas mencionadas"""
        
        condicoes = []
        
        # Buscar por condições específicas
        padroes_condicoes = [
            r'condição\s+de\s+([^,\.]+)',
            r'situação\s+de\s+([^,\.]+)',
            r'necessidade\s+de\s+([^,\.]+)',
            r'dependência\s+de\s+([^,\.]+)',
            r'limitação\s+de\s+([^,\.]+)'
        ]
        
        for padrao in padroes_condicoes:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            for match in matches:
                if match and len(match.strip()) > 3:
                    condicoes.append(match.strip())
        
        return condicoes

    def processar_fragmento(self, arquivo: str) -> Dict:
        """Processa um fragmento completo"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Dividir em decisões
        decisoes = self._dividir_em_decisoes(conteudo)
        
        resultado = {
            'arquivo': arquivo,
            'total_decisoes': len(decisoes),
            'decisoes_processadas': []
        }
        
        for i, decisao in enumerate(decisoes, 1):
            info_decisao = self.extrair_informacoes_completas(decisao)
            info_decisao['numero_decisao'] = i
            info_decisao['texto_completo'] = decisao[:500] + "..." if len(decisao) > 500 else decisao
            
            resultado['decisoes_processadas'].append(info_decisao)
        
        return resultado

    def _dividir_em_decisoes(self, texto: str) -> List[str]:
        """Divide o texto em decisões individuais"""
        
        # Padrões para identificar início de decisões
        padroes_decisao = [
            r'## DECISÃO \d+',
            r'### 📋 SUMÁRIO EXECUTIVO - DECISÃO \d+',
            r'---\s*\n\s*## DECISÃO \d+'
        ]
        
        # Dividir por marcadores de decisão
        partes = re.split(r'## DECISÃO \d+', texto)
        
        if len(partes) > 1:
            return [parte.strip() for parte in partes[1:] if parte.strip()]
        
        # Se não encontrar divisão clara, dividir por separadores
        partes = re.split(r'---\s*\n', texto)
        return [parte.strip() for parte in partes if parte.strip()]

    def processar_todos_fragmentos(self) -> Dict:
        """Processa todos os fragmentos no diretório"""
        
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, "*.md"))
        
        resultados = {
            'total_arquivos': len(arquivos),
            'arquivos_processados': [],
            'estatisticas': {
                'total_decisoes': 0,
                'patologias_identificadas': Counter(),
                'tribunais_identificados': Counter(),
                'resultados_identificados': Counter()
            }
        }
        
        for arquivo in arquivos:
            try:
                resultado = self.processar_fragmento(arquivo)
                resultados['arquivos_processados'].append(resultado)
                
                # Atualizar estatísticas
                resultados['estatisticas']['total_decisoes'] += resultado['total_decisoes']
                
                for decisao in resultado['decisoes_processadas']:
                    # Patologias
                    for patologia in decisao['patologias_especificas']:
                        resultados['estatisticas']['patologias_identificadas'][patologia] += 1
                    
                    # Tribunais
                    if decisao['tribunal_completo'] != "Não identificado":
                        resultados['estatisticas']['tribunais_identificados'][decisao['tribunal_completo']] += 1
                    
                    # Resultados
                    if decisao['resultado_real']['provido']:
                        resultados['estatisticas']['resultados_identificados']['Provido'] += 1
                    elif decisao['resultado_real']['negado']:
                        resultados['estatisticas']['resultados_identificados']['Negado'] += 1
                    elif decisao['resultado_real']['parcial']:
                        resultados['estatisticas']['resultados_identificados']['Parcial'] += 1
                
            except Exception as e:
                print(f"Erro ao processar {arquivo}: {e}")
        
        return resultados

    def gerar_relatorio(self, resultados: Dict) -> str:
        """Gera relatório detalhado dos resultados"""
        
        relatorio = f"""
# RELATÓRIO DE EXTRAÇÃO MELHORADA - FRAGMENTOS BPC/LOAS

## 📊 RESUMO GERAL

- **Total de Arquivos Processados**: {resultados['total_arquivos']}
- **Total de Decisões Identificadas**: {resultados['estatisticas']['total_decisoes']}

## 📈 ESTATÍSTICAS DETALHADAS

### 🏛️ Tribunais Identificados
"""
        
        for tribunal, count in resultados['estatisticas']['tribunais_identificados'].most_common(10):
            relatorio += f"- **{tribunal}**: {count} decisões\n"
        
        relatorio += "\n### 🏥 Patologias Identificadas\n"
        
        for patologia, count in resultados['estatisticas']['patologias_identificadas'].most_common(15):
            relatorio += f"- **{patologia}**: {count} ocorrências\n"
        
        relatorio += "\n### 📋 Resultados Identificados\n"
        
        for resultado, count in resultados['estatisticas']['resultados_identificados'].most_common():
            relatorio += f"- **{resultado}**: {count} decisões\n"
        
        relatorio += "\n## 📄 DETALHAMENTO POR ARQUIVO\n"
        
        for arquivo_resultado in resultados['arquivos_processados']:
            relatorio += f"\n### {os.path.basename(arquivo_resultado['arquivo'])}\n"
            relatorio += f"- **Decisões**: {arquivo_resultado['total_decisoes']}\n"
            
            for decisao in arquivo_resultado['decisoes_processadas']:
                relatorio += f"\n#### Decisão {decisao['numero_decisao']}\n"
                relatorio += f"- **Relator**: {decisao['relator_completo']}\n"
                relatorio += f"- **Tribunal**: {decisao['tribunal_completo']}\n"
                relatorio += f"- **Patologias**: {', '.join(decisao['patologias_especificas']) if decisao['patologias_especificas'] else 'Não identificadas'}\n"
                relatorio += f"- **Idade**: {decisao['idade_requerente'] if decisao['idade_requerente'] else 'Não identificada'}\n"
                relatorio += f"- **Resultado**: {'Provido' if decisao['resultado_real']['provido'] else 'Negado' if decisao['resultado_real']['negado'] else 'Parcial' if decisao['resultado_real']['parcial'] else 'Não identificado'}\n"
        
        return relatorio

def main():
    """Função principal"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    print("🔍 Iniciando extração melhorada de fragmentos...")
    
    extrator = ExtratorFragmentosMelhorado(diretorio_fragmentos)
    resultados = extrator.processar_todos_fragmentos()
    
    # Gerar relatório
    relatorio = extrator.gerar_relatorio(resultados)
    
    # Salvar relatório
    with open("RELATORIO_EXTRACAO_MELHORADA_V1.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    # Salvar resultados em JSON
    with open("resultados_extracao_melhorada_v1.json", "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Processamento concluído!")
    print(f"📊 Total de arquivos: {resultados['total_arquivos']}")
    print(f"📋 Total de decisões: {resultados['estatisticas']['total_decisoes']}")
    print(f"📄 Relatório salvo em: RELATORIO_EXTRACAO_MELHORADA_V1.md")
    print(f"💾 Dados salvos em: resultados_extracao_melhorada_v1.json")

if __name__ == "__main__":
    main() 