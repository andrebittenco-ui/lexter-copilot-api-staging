#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Corretor de Estrutura de Fragmentos V3
VERSÃO 3.0 - Corrige estruturação e elimina duplicações
"""

import os
import re
import glob
from collections import defaultdict
from typing import List, Dict, Set, Tuple, Optional
import json

class CorretorEstruturaFragmentosV3:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
        # Padrões para extração limpa
        self.padroes_relator_limpos = [
            r'RELATOR[A]?\s*:\s*([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Juiz[ao]?\s+Federal\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Desembargador[ao]?\s+Federal\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Ministr[ao]?\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'Relator[ao]?\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)'
        ]
        
        self.padroes_tribunal_limpos = [
            r'TRIBUNAL\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'JUSTIÇA\s+([A-Z\s]+(?:\s+[A-Z\s]+)*)',
            r'TRF\s*(\d+)\s*ª?\s*REGIÃO',
            r'STJ|STF'
        ]
        
        # Patologias válidas para validação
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

    def limpar_relator(self, texto: str) -> str:
        """Extrai e limpa nome do relator"""
        
        for padrao in self.padroes_relator_limpos:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                for match in matches:
                    nome_limpo = match.strip()
                    # Remover padrões duplicados
                    nome_limpo = re.sub(r'\(a\):\*\*', '', nome_limpo)
                    nome_limpo = re.sub(r'\*\*', '', nome_limpo)
                    nome_limpo = re.sub(r'Ju$', '', nome_limpo)
                    nome_limpo = re.sub(r'Gab$', '', nome_limpo)
                    
                    if len(nome_limpo.strip()) >= 10:
                        return nome_limpo.strip()
        
        return "Não identificado"

    def limpar_tribunal(self, texto: str) -> str:
        """Extrai e limpa nome do tribunal"""
        
        for padrao in self.padroes_tribunal_limpos:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                for match in matches:
                    tribunal_limpo = match.strip()
                    # Remover padrões duplicados
                    tribunal_limpo = re.sub(r'\*\*', '', tribunal_limpo)
                    tribunal_limpo = re.sub(r'Justiça Federal$', 'Justiça Federal', tribunal_limpo)
                    
                    if len(tribunal_limpo.strip()) >= 15:
                        return tribunal_limpo.strip()
        
        return "Não identificado"

    def extrair_patologias_limpas(self, texto: str) -> List[str]:
        """Extrai patologias específicas e limpas"""
        
        patologias_encontradas = set()
        
        # Buscar por patologias válidas mencionadas
        for patologia, variacoes in self.patologias_validas.items():
            for variacao in variacoes:
                if re.search(rf'\b{variacao}\b', texto, re.IGNORECASE):
                    patologias_encontradas.add(patologia)
        
        # Buscar por CID
        cids = re.findall(r'CID[-\s]*(\d+[\.-]\d+)', texto, re.IGNORECASE)
        for cid in cids:
            patologias_encontradas.add(f"CID {cid}")
        
        return list(patologias_encontradas)

    def extrair_idade_limpa(self, texto: str) -> Optional[int]:
        """Extrai idade do requerente"""
        
        padroes_idade = [
            r'(\d+)\s+anos?\s+de\s+idade',
            r'idade\s+de\s+(\d+)\s+anos',
            r'nascido[ao]?\s+em\s+(\d{4})',
            r'(\d+)\s+anos'
        ]
        
        for padrao in padroes_idade:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                try:
                    idade = int(matches[0])
                    if 0 <= idade <= 120:  # Validação básica
                        return idade
                except ValueError:
                    continue
        
        return None

    def extrair_data_limpa(self, texto: str) -> Optional[str]:
        """Extrai data do pedido"""
        
        padroes_data = [
            r'(\d{2}/\d{2}/\d{4})',
            r'(\d{2}-\d{2}-\d{4})',
            r'(\d{2}\.\d{2}\.\d{4})'
        ]
        
        for padrao in padroes_data:
            matches = re.findall(padrao, texto)
            if matches:
                return matches[0]
        
        return None

    def extrair_resultado_limpo(self, texto: str) -> Dict:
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
        
        return resultado

    def remover_duplicacoes_tempo_duracao(self, texto: str) -> str:
        """Remove duplicações de 'Tempo de Duração'"""
        
        # Padrão para encontrar seções de tempo de duração
        padrao_tempo = r'---\s*\n- \*\*Tempo de Duração:\*\*.*?\n - Processo:.*?\n'
        
        # Encontrar todas as ocorrências
        matches = re.findall(padrao_tempo, texto, re.DOTALL)
        
        if len(matches) > 1:
            # Manter apenas a primeira ocorrência
            primeira_ocorrencia = matches[0]
            texto_limpo = re.sub(padrao_tempo, primeira_ocorrencia, texto, flags=re.DOTALL)
            return texto_limpo
        
        return texto

    def corrigir_estrutura_sumario(self, texto: str) -> str:
        """Corrige a estrutura do sumário executivo"""
        
        # Padrão para encontrar sumários executivos
        padrao_sumario = r'### 📋 SUMÁRIO EXECUTIVO - DECISÃO \d+\n\n(.*?)(?=### 📋 SUMÁRIO EXECUTIVO - DECISÃO|\Z)'
        
        def corrigir_sumario_individual(sumario_match):
            sumario = sumario_match.group(1)
            
            # Extrair informações limpas
            relator = self.limpar_relator(sumario)
            tribunal = self.limpar_tribunal(sumario)
            patologias = self.extrair_patologias_limpas(sumario)
            idade = self.extrair_idade_limpa(sumario)
            data = self.extrair_data_limpa(sumario)
            resultado = self.extrair_resultado_limpo(sumario)
            
            # Reconstruir sumário limpo
            sumario_corrigido = f"""### 📋 SUMÁRIO EXECUTIVO - DECISÃO

- **Relator(a):** {relator}
- **Tribunal:** {tribunal}
- **Recorrente:** Parte autora
- **Recorrido(a):** INSS
- **Tipo de Benefício:** Benefício Assistencial
- **Patologias Identificadas:** {', '.join(patologias) if patologias else 'Não identificadas'}
- **Idade do Requerente:** {idade if idade else 'Não identificada'}
- **Data do Pedido:** {data if data else 'Não identificada'}
- **Resultado do Recurso:** {'Provido' if resultado['provido'] else 'Negado' if resultado['negado'] else 'Parcial' if resultado['parcial'] else 'Não identificado'}
- **Decisão Final:** {'Benefício concedido' if resultado['provido'] else 'Benefício negado' if resultado['negado'] else 'Benefício parcial' if resultado['parcial'] else 'Não identificado'}

"""
            return sumario_corrigido
        
        # Aplicar correção em todos os sumários
        texto_corrigido = re.sub(padrao_sumario, corrigir_sumario_individual, texto, flags=re.DOTALL)
        
        return texto_corrigido

    def processar_fragmento(self, arquivo: str) -> str:
        """Processa um fragmento e retorna versão corrigida"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Aplicar correções
        conteudo_corrigido = self.remover_duplicacoes_tempo_duracao(conteudo)
        conteudo_corrigido = self.corrigir_estrutura_sumario(conteudo_corrigido)
        
        return conteudo_corrigido

    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos únicos"""
        
        arquivos_unicos = self.obter_arquivos_unicos()
        
        print(f"🔧 Processando {len(arquivos_unicos)} arquivos únicos...")
        
        for arquivo in arquivos_unicos:
            try:
                # Processar fragmento
                conteudo_corrigido = self.processar_fragmento(arquivo)
                
                # Criar nome do arquivo corrigido
                nome_base = os.path.splitext(arquivo)[0]
                arquivo_corrigido = f"{nome_base}_ESTRUTURADO_V3.md"
                
                # Salvar arquivo corrigido
                with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
                    f.write(conteudo_corrigido)
                
                print(f"✅ Corrigido: {os.path.basename(arquivo)} → {os.path.basename(arquivo_corrigido)}")
                
            except Exception as e:
                print(f"❌ Erro ao processar {arquivo}: {e}")
        
        print(f"🎉 Processamento concluído! Arquivos corrigidos salvos com sufixo '_ESTRUTURADO_V3.md'")

def main():
    """Função principal"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    print("🔧 Iniciando correção de estrutura de fragmentos V3...")
    
    corretor = CorretorEstruturaFragmentosV3(diretorio_fragmentos)
    corretor.processar_todos_fragmentos()

if __name__ == "__main__":
    main() 