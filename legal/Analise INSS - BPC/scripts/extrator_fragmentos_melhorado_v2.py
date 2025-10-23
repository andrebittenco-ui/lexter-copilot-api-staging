#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extrator Melhorado de Fragmentos BPC/LOAS
VERSÃO 2.0 - Com correções para truncamentos e filtros inteligentes
Processa apenas arquivos únicos (47 arquivos, 224 decisões)
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple, Optional
from datetime import datetime
import json

class ExtratorFragmentosMelhoradoV2:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Padrões melhorados para extração de relatores (com contexto)
        self.padroes_relator_melhorados = [
            r'RELATOR[A]?\s*:\s*([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Juiz[ao]?\s+Federal\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Desembargador[ao]?\s+Federal\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Ministr[ao]?\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'VOTO\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'RELATÓRIO\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Relator[ao]?\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)'
        ]
        
        # Padrões melhorados para tribunais (completos)
        self.padroes_tribunal_melhorados = [
            r'TRIBUNAL\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'JUSTIÇA\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'PODER\s+JUDICIÁRIO\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'TRF\s*(\d+)\s*ª?\s*REGIÃO',
            r'TJ\s*([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'STJ|STF'
        ]
        
        # Padrões específicos para patologias (filtrados)
        self.padroes_patologia_especificos = [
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
        
        # Patologias específicas para validação
        self.patologias_validas = {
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
            'tdah': ['tdah', 'transtorno do déficit de atenção'],
            'ansiedade': ['ansiedade', 'ansioso'],
            'bipolar': ['bipolar', 'transtorno bipolar'],
            'alzheimer': ['alzheimer', 'demência'],
            'parkinson': ['parkinson'],
            'esclerose múltipla': ['esclerose múltipla'],
            'síndrome de down': ['síndrome de down', 'down'],
            'paraplegia': ['paraplegia', 'paraplégico'],
            'tetraplegia': ['tetraplegia', 'tetraplégico']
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
        
        # Filtros de qualidade
        self.filtros_qualidade = {
            'max_patologia_length': 50,
            'min_relator_length': 10,
            'min_tribunal_length': 15,
            'max_texto_generico': 100
        }

    def obter_arquivos_unicos(self) -> List[str]:
        """Obtém apenas arquivos únicos, removendo duplicatas"""
        
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, "*.md"))
        
        # Agrupar arquivos por base (sem versões)
        arquivos_por_base = {}
        for arquivo in arquivos:
            nome_base = arquivo.split('_CORRIGIDO_')[0] if '_CORRIGIDO_' in arquivo else arquivo
            if nome_base not in arquivos_por_base:
                arquivos_por_base[nome_base] = []
            arquivos_por_base[nome_base].append(arquivo)
        
        # Selecionar apenas um arquivo por base (preferir V7)
        arquivos_unicos = []
        for nome_base, versoes in arquivos_por_base.items():
            # Preferir versão V7 se disponível
            versao_v7 = None
            versao_outra = None
            
            for versao in versoes:
                if '_CORRIGIDO_V7' in versao and '_CORRIGIDO_V8' not in versao:
                    versao_v7 = versao
                else:
                    versao_outra = versao
            
            # Usar V7 se disponível, senão usar a primeira disponível
            arquivo_selecionado = versao_v7 if versao_v7 else versao_outra
            arquivos_unicos.append(arquivo_selecionado)
        
        return arquivos_unicos

    def extrair_relator_completo(self, texto: str) -> str:
        """Extrai nome completo do relator com busca contextual"""
        
        for padrao in self.padroes_relator_melhorados:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                for match in matches:
                    # Validar se o nome tem comprimento mínimo
                    if len(match.strip()) >= self.filtros_qualidade['min_relator_length']:
                        return match.strip()
        
        return "Não identificado"

    def extrair_tribunal_completo(self, texto: str) -> str:
        """Extrai nome completo do tribunal"""
        
        for padrao in self.padroes_tribunal_melhorados:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                for match in matches:
                    # Validar se o tribunal tem comprimento mínimo
                    if len(match.strip()) >= self.filtros_qualidade['min_tribunal_length']:
                        return match.strip()
        
        return "Não identificado"

    def filtrar_patologias_relevantes(self, patologias_encontradas: List[str]) -> List[str]:
        """Filtra patologias para manter apenas as relevantes"""
        
        patologias_filtradas = []
        
        for patologia in patologias_encontradas:
            # Remover textos muito longos
            if len(patologia) > self.filtros_qualidade['max_patologia_length']:
                continue
            
            # Remover textos muito genéricos
            if len(patologia) > self.filtros_qualidade['max_texto_generico']:
                continue
            
            # Verificar se é uma patologia válida
            patologia_lower = patologia.lower()
            
            # Buscar por patologias específicas
            for patologia_valida, variacoes in self.patologias_validas.items():
                for variacao in variacoes:
                    if variacao in patologia_lower:
                        patologias_filtradas.append(patologia_valida)
                        break
                else:
                    continue
                break
            
            # Se não encontrou nas patologias válidas, verificar se é CID
            if not any(patologia_valida in patologia_lower for patologia_valida in self.patologias_validas.keys()):
                if re.match(r'CID\s+\d+[\.-]\d+', patologia, re.IGNORECASE):
                    patologias_filtradas.append(patologia)
        
        return list(set(patologias_filtradas))  # Remover duplicatas

    def extrair_patologias_especificas(self, texto: str) -> List[str]:
        """Extrai patologias específicas com filtros"""
        
        patologias_encontradas = set()
        
        # Buscar por padrões específicos
        for padrao in self.padroes_patologia_especificos:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            for match in matches:
                if match and len(match.strip()) > 3:
                    patologias_encontradas.add(match.strip().lower())
        
        # Buscar por patologias válidas mencionadas
        for patologia, variacoes in self.patologias_validas.items():
            for variacao in variacoes:
                if re.search(rf'\b{variacao}\b', texto, re.IGNORECASE):
                    patologias_encontradas.add(patologia)
        
        # Buscar por CID
        cids = re.findall(r'CID[-\s]*(\d+[\.-]\d+)', texto, re.IGNORECASE)
        for cid in cids:
            patologias_encontradas.add(f"CID {cid}")
        
        # Filtrar patologias relevantes
        return self.filtrar_patologias_relevantes(list(patologias_encontradas))

    def extrair_idade_requerente(self, texto: str) -> Optional[int]:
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

    def extrair_renda_familiar(self, texto: str) -> Dict:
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

    def extrair_data_pedido(self, texto: str) -> Optional[str]:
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

    def extrair_resultado_real(self, texto: str) -> Dict:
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

    def extrair_fundamentacao_principal(self, texto: str) -> str:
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

    def extrair_condicoes_especificas(self, texto: str) -> List[str]:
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

    def extrair_informacoes_completas(self, texto: str) -> Dict:
        """Extrai informações completas do texto da decisão"""
        
        resultado = {
            'relator_completo': self.extrair_relator_completo(texto),
            'tribunal_completo': self.extrair_tribunal_completo(texto),
            'patologias_especificas': self.extrair_patologias_especificas(texto),
            'idade_requerente': self.extrair_idade_requerente(texto),
            'renda_familiar': self.extrair_renda_familiar(texto),
            'data_pedido': self.extrair_data_pedido(texto),
            'resultado_real': self.extrair_resultado_real(texto),
            'fundamentacao_principal': self.extrair_fundamentacao_principal(texto),
            'condicoes_especificas': self.extrair_condicoes_especificas(texto)
        }
        
        return resultado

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
        
        # Dividir por marcadores de decisão
        partes = re.split(r'## DECISÃO \d+', texto)
        
        if len(partes) > 1:
            return [parte.strip() for parte in partes[1:] if parte.strip()]
        
        # Se não encontrar divisão clara, dividir por separadores
        partes = re.split(r'---\s*\n', texto)
        return [parte.strip() for parte in partes if parte.strip()]

    def processar_todos_fragmentos(self) -> Dict:
        """Processa todos os fragmentos únicos no diretório"""
        
        arquivos_unicos = self.obter_arquivos_unicos()
        
        resultados = {
            'total_arquivos': len(arquivos_unicos),
            'arquivos_processados': [],
            'estatisticas': {
                'total_decisoes': 0,
                'patologias_identificadas': Counter(),
                'tribunais_identificados': Counter(),
                'resultados_identificados': Counter()
            }
        }
        
        for arquivo in arquivos_unicos:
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
# RELATÓRIO DE EXTRAÇÃO MELHORADA V2 - FRAGMENTOS BPC/LOAS

## 📊 RESUMO GERAL

- **Total de Arquivos Únicos Processados**: {resultados['total_arquivos']}
- **Total de Decisões Identificadas**: {resultados['estatisticas']['total_decisoes']}

## 📈 ESTATÍSTICAS DETALHADAS

### 🏛️ Tribunais Identificados
"""
        
        for tribunal, count in resultados['estatisticas']['tribunais_identificados'].most_common(10):
            relatorio += f"- **{tribunal}**: {count} decisões\n"
        
        relatorio += "\n### 🏥 Patologias Identificadas (Filtradas)\n"
        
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
    
    print("🔍 Iniciando extração melhorada V2 de fragmentos...")
    
    extrator = ExtratorFragmentosMelhoradoV2(diretorio_fragmentos)
    resultados = extrator.processar_todos_fragmentos()
    
    # Gerar relatório
    relatorio = extrator.gerar_relatorio(resultados)
    
    # Salvar relatório
    with open("RELATORIO_EXTRACAO_MELHORADA_V2.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    # Salvar resultados em JSON
    with open("resultados_extracao_melhorada_v2.json", "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Processamento V2 concluído!")
    print(f"📊 Total de arquivos únicos: {resultados['total_arquivos']}")
    print(f"📋 Total de decisões: {resultados['estatisticas']['total_decisoes']}")
    print(f"📄 Relatório salvo em: RELATORIO_EXTRACAO_MELHORADA_V2.md")
    print(f"💾 Dados salvos em: resultados_extracao_melhorada_v2.json")

if __name__ == "__main__":
    main() 