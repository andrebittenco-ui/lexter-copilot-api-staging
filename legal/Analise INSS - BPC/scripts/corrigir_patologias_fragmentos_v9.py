#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a classificação das patologias nos fragmentos
Garantindo que apenas as patologias do requerente sejam consideradas
VERSÃO 9.0 - Corrigindo problemas da V8 e melhorando precisão
"""

import os
import re
import glob
from collections import defaultdict, Counter
from typing import List, Dict, Set, Tuple

class CorretorPatologiasFragmentosV9:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Patologias comuns refinadas - baseada na V7 que funcionou melhor
        self.patologias_comuns = {
            'depressão': ['depressão', 'depressivo', 'depressiva', 'deprimido'],
            'autismo': ['autismo', 'tea', 'transtorno do espectro autista', 'asperger'],
            'epilepsia': ['epilepsia', 'epiléptico', 'convulsão', 'crise convulsiva'],
            'artrite': ['artrite', 'artrítico', 'artrítica'],
            'deficiência mental': ['deficiência mental', 'retardo mental', 'oligofrenia'],
            'transtorno ansioso': ['transtorno ansioso', 'ansiedade', 'ansioso'],
            'diabetes': ['diabetes', 'diabético', 'diabética'],
            'paralisia cerebral': ['paralisia cerebral', 'pc'],
            'tdah': ['tdah', 'transtorno de déficit de atenção', 'déficit de atenção'],
            'neoplasia': ['neoplasia', 'câncer', 'tumor'],
            'espondilose': ['espondilose', 'espondilite'],
            'esclerose': ['esclerose', 'esclerose múltipla'],
            'transtorno obsessivo': ['transtorno obsessivo', 'toc'],
            'hérnia': ['hérnia', 'herniário'],
            'cegueira': ['cegueira', 'cego', 'cega'],
            'esquizofrenia': ['esquizofrenia', 'esquizofrênico'],
            'deficiência física': ['deficiência física', 'deficiente físico'],
            'deficiência auditiva': ['deficiência auditiva', 'surdez', 'surdo'],
            'deficiência visual': ['deficiência visual', 'baixa visão']
        }
        
        # Palavras-chave para identificar contexto do requerente
        self.palavras_requerente = [
            'requerente', 'autor', 'autora', 'parte autora', 'demandante',
            'paciente', 'examinado', 'examinada', 'periciado', 'periciada',
            'beneficiário', 'beneficiária', 'solicitante'
        ]
        
        # Palavras-chave para excluir (outras pessoas)
        self.palavras_exclusao = [
            'genitor', 'genitora', 'pai', 'mãe', 'filho', 'filha',
            'cônjuge', 'esposo', 'esposa', 'marido', 'mulher',
            'irmão', 'irmã', 'familiar', 'familiares'
        ]

    def _dividir_em_chunks_otimizados(self, texto: str, tamanho_chunk: int = 2000) -> List[str]:
        """Divide o texto em chunks otimizados, preservando contexto"""
        chunks = []
        palavras = texto.split()
        
        for i in range(0, len(palavras), tamanho_chunk):
            chunk = ' '.join(palavras[i:i + tamanho_chunk])
            # Adiciona contexto do chunk anterior se disponível
            if i > 0 and len(chunks) > 0:
                contexto_anterior = ' '.join(palavras[max(0, i-100):i])
                chunk = contexto_anterior + " " + chunk
            chunks.append(chunk)
        
        return chunks

    def _identificar_patologias_no_chunk(self, chunk: str) -> Set[str]:
        """Identifica patologias em um chunk específico"""
        patologias_encontradas = set()
        chunk_lower = chunk.lower()
        
        for patologia, variacoes in self.patologias_comuns.items():
            for variacao in variacoes:
                if variacao in chunk_lower:
                    # Verifica se está no contexto do requerente
                    if self._verificar_contexto_requerente(chunk, variacao):
                        patologias_encontradas.add(patologia)
                        break
        
        return patologias_encontradas

    def _verificar_contexto_requerente(self, texto: str, patologia: str) -> bool:
        """Verifica se a patologia está no contexto do requerente"""
        texto_lower = texto.lower()
        
        # Encontra a posição da patologia
        pos_patologia = texto_lower.find(patologia)
        if pos_patologia == -1:
            return False
        
        # Define o contexto (100 caracteres antes e depois)
        inicio_contexto = max(0, pos_patologia - 100)
        fim_contexto = min(len(texto), pos_patologia + len(patologia) + 100)
        contexto = texto_lower[inicio_contexto:fim_contexto]
        
        # Verifica se há palavras do requerente no contexto
        for palavra in self.palavras_requerente:
            if palavra in contexto:
                return True
        
        # Verifica se NÃO há palavras de exclusão no contexto
        for palavra in self.palavras_exclusao:
            if palavra in contexto:
                return False
        
        # Se não encontrou palavras específicas, assume que é do requerente
        # (comportamento mais conservador que V8)
        return True

    def _extrair_informacoes_completas(self, texto: str) -> Dict:
        """Extrai informações completas do sumário executivo"""
        info = {
            'relator': '',
            'tribunal': '',
            'recorrente': '',
            'recorrido': '',
            'tipo_beneficio': '',
            'patologias': set(),
            'data_pedido': '',
            'resultado': '',
            'decisao_final': '',
            'palavras_chave': []
        }
        
        # Padrões para extração
        padroes = {
            'relator': r'Relator\(a\):\s*([^\n]+)',
            'tribunal': r'Tribunal:\s*([^\n]+)',
            'recorrente': r'Recorrente:\s*([^\n]+)',
            'recorrido': r'Recorrido\(a\):\s*([^\n]+)',
            'tipo_beneficio': r'Tipo de Benefício:\s*([^\n]+)',
            'data_pedido': r'Data do Pedido Administrativo:\s*([^\n]+)',
            'resultado': r'Resultado do Recurso:\s*([^\n]+)',
            'decisao_final': r'Decisão Final:\s*([^\n]+)',
            'palavras_chave': r'Palavras-chave:\s*([^\n]+)'
        }
        
        for campo, padrao in padroes.items():
            match = re.search(padrao, texto)
            if match:
                valor = match.group(1).strip()
                if campo == 'palavras_chave':
                    info[campo] = [p.strip() for p in valor.split(',')]
                else:
                    info[campo] = valor
        
        return info

    def _processar_fragmento(self, arquivo: str) -> Dict:
        """Processa um fragmento específico"""
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide em decisões
        decisoes = re.split(r'## DECISÃO \d+', conteudo)
        
        resultados = {
            'arquivo': os.path.basename(arquivo),
            'decisoes_processadas': len(decisoes) - 1,  # -1 porque o primeiro é o cabeçalho
            'patologias_identificadas': set(),
            'detalhes_por_decisao': {}
        }
        
        for i, decisao in enumerate(decisoes[1:], 1):  # Pula o primeiro (cabeçalho)
            # Divide em chunks otimizados
            chunks = self._dividir_em_chunks_otimizados(decisao)
            
            patologias_decisao = set()
            for chunk in chunks:
                patologias_chunk = self._identificar_patologias_no_chunk(chunk)
                patologias_decisao.update(patologias_chunk)
            
            if patologias_decisao:
                resultados['detalhes_por_decisao'][f'DECISÃO {i}'] = list(patologias_decisao)
                resultados['patologias_identificadas'].update(patologias_decisao)
        
        return resultados

    def _validar_fragmentos_especificos(self, fragmentos_especificos: List[str]) -> Dict:
        """Valida especificamente os fragmentos mencionados"""
        
        resultados_validacao = {}
        
        for fragmento in fragmentos_especificos:
            # Tenta diferentes padrões de nome de arquivo
            possiveis_arquivos = [
                os.path.join(self.diretorio_fragmentos, f"fragmento_{fragmento.zfill(3)}_decisoes_CORRIGIDO_V5_CORRIGIDO_V7.md"),
                os.path.join(self.diretorio_fragmentos, f"fragmento_{fragmento.zfill(3)}_decisoes_CORRIGIDO_V5.md"),
                os.path.join(self.diretorio_fragmentos, f"fragmento_{fragmento.zfill(3)}_decisoes.md")
            ]
            
            arquivo_encontrado = None
            for arquivo in possiveis_arquivos:
                if os.path.exists(arquivo):
                    arquivo_encontrado = arquivo
                    break
            
            if arquivo_encontrado:
                resultado = self._processar_fragmento(arquivo_encontrado)
                resultados_validacao[fragmento] = resultado
            else:
                resultados_validacao[fragmento] = {
                    'erro': f'Arquivo não encontrado para fragmento {fragmento}',
                    'decisoes_processadas': 0,
                    'patologias_identificadas': set(),
                    'detalhes_por_decisao': {}
                }
        
        return resultados_validacao

    def processar_todos_fragmentos(self) -> Dict:
        """Processa todos os fragmentos"""
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, "fragmento_*_decisoes_CORRIGIDO_V5_CORRIGIDO_V7.md"))
        
        resultados_gerais = {
            'total_fragmentos': len(arquivos),
            'fragmentos_com_patologias': 0,
            'fragmentos_sem_patologias': 0,
            'patologias_frequentes': Counter(),
            'detalhes_por_fragmento': {}
        }
        
        for arquivo in sorted(arquivos):
            resultado = self._processar_fragmento(arquivo)
            
            if resultado['patologias_identificadas']:
                resultados_gerais['fragmentos_com_patologias'] += 1
                for patologia in resultado['patologias_identificadas']:
                    resultados_gerais['patologias_frequentes'][patologia] += 1
            else:
                resultados_gerais['fragmentos_sem_patologias'] += 1
            
            resultados_gerais['detalhes_por_fragmento'][resultado['arquivo']] = resultado
        
        return resultados_gerais

    def gerar_relatorio(self, resultados_gerais: Dict, validacao_especifica: Dict = None) -> str:
        """Gera relatório completo"""
        relatorio = f"""# RELATÓRIO DE CORREÇÃO DE PATOLOGIAS - VERSÃO 9.0 CORRIGIDA

## 📊 RESUMO GERAL

- **Total de Fragmentos Processados:** {resultados_gerais['total_fragmentos']}
- **Fragmentos com Patologias:** {resultados_gerais['fragmentos_com_patologias']}
- **Fragmentos sem Patologias:** {resultados_gerais['fragmentos_sem_patologias']}
- **Taxa de Identificação:** {(resultados_gerais['fragmentos_com_patologias'] / resultados_gerais['total_fragmentos'] * 100):.1f}%
- **Patologias Identificadas:** {len(resultados_gerais['patologias_frequentes'])}

## 🏥 PATOLOGIAS MAIS FREQUENTES

"""
        
        for patologia, frequencia in resultados_gerais['patologias_frequentes'].most_common():
            relatorio += f"- **{patologia}:** {frequencia} ocorrências\n"
        
        if validacao_especifica:
            relatorio += "\n## 🔍 VALIDAÇÃO DOS FRAGMENTOS ESPECÍFICOS\n\n"
            
            for fragmento, resultado in validacao_especifica.items():
                if 'erro' in resultado:
                    relatorio += f"### fragmento_{fragmento.zfill(3)}\n"
                    relatorio += f"- **Erro:** {resultado['erro']}\n\n"
                else:
                    relatorio += f"### fragmento_{fragmento.zfill(3)}\n"
                    relatorio += f"- **Total de Decisões:** {resultado['decisoes_processadas']}\n"
                    relatorio += f"- **Decisões com Patologias:** {len(resultado['detalhes_por_decisao'])}\n"
                    relatorio += f"- **Patologias Identificadas:** {', '.join(resultado['patologias_identificadas']) if resultado['patologias_identificadas'] else 'Nenhuma'}\n"
                    relatorio += f"- **Detalhes por Decisão:**\n"
                    for decisao, patologias in resultado['detalhes_por_decisao'].items():
                        relatorio += f"  - {decisao}: {', '.join(patologias)}\n"
                    relatorio += "\n"
        
        relatorio += "\n## 📄 DETALHES POR FRAGMENTO\n\n"
        
        for arquivo, resultado in resultados_gerais['detalhes_por_fragmento'].items():
            relatorio += f"### {arquivo}\n"
            relatorio += f"- **Decisões Processadas:** {resultado['decisoes_processadas']}\n"
            relatorio += f"- **Patologias Identificadas:** {', '.join(resultado['patologias_identificadas']) if resultado['patologias_identificadas'] else 'Nenhuma'}\n"
            relatorio += f"- **Detalhes por Decisão:**\n"
            for decisao, patologias in resultado['detalhes_por_decisao'].items():
                relatorio += f"  - {decisao}: {', '.join(patologias)}\n"
            relatorio += "\n"
        
        return relatorio

def main():
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    corretor = CorretorPatologiasFragmentosV9(diretorio_fragmentos)
    
    # Processa todos os fragmentos
    resultados_gerais = corretor.processar_todos_fragmentos()
    
    # Valida fragmentos específicos
    fragmentos_especificos = ['009', '019', '022', '031', '035', '037', '038', '040', '047']
    validacao_especifica = corretor._validar_fragmentos_especificos(fragmentos_especificos)
    
    # Gera relatório
    relatorio = corretor.gerar_relatorio(resultados_gerais, validacao_especifica)
    
    # Salva relatório
    with open("RELATORIO_CORRECAO_PATOLOGIAS_V9.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    print("✅ Processamento concluído!")
    print(f"📊 Fragmentos com patologias: {resultados_gerais['fragmentos_com_patologias']}")
    print(f"📊 Fragmentos sem patologias: {resultados_gerais['fragmentos_sem_patologias']}")
    print(f"📊 Taxa de identificação: {(resultados_gerais['fragmentos_com_patologias'] / resultados_gerais['total_fragmentos'] * 100):.1f}%")

if __name__ == "__main__":
    main() 