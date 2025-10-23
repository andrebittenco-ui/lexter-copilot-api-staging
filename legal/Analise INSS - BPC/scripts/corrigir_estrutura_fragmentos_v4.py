#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Corretor de Estrutura de Fragmentos V4
VERSÃO 4.0 - Mantém inteiro teor, identifica tipo de benefício e patologias específicas
"""

import os
import re
import glob
from collections import defaultdict
from typing import List, Dict, Set, Tuple, Optional
import json

class CorretorEstruturaFragmentosV4:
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

    def dividir_em_decisoes(self, texto: str) -> List[Dict]:
        """Divide o texto em decisões individuais mantendo o inteiro teor"""
        
        # Padrão para encontrar decisões
        padrao_decisao = r'## DECISÃO (\d+)(.*?)(?=## DECISÃO|\Z)'
        
        decisoes = []
        matches = re.findall(padrao_decisao, texto, re.DOTALL)
        
        for numero, conteudo in matches:
            decisao = {
                'numero': int(numero),
                'conteudo_completo': conteudo.strip(),
                'sumario_executivo': '',
                'inteiro_teor': ''
            }
            
            # Separar sumário executivo do inteiro teor
            padrao_sumario = r'### 📋 SUMÁRIO EXECUTIVO.*?\n\n(.*?)(?=\n\n|\Z)'
            sumario_match = re.search(padrao_sumario, conteudo, re.DOTALL)
            
            if sumario_match:
                decisao['sumario_executivo'] = sumario_match.group(1).strip()
                # O inteiro teor é o resto do conteúdo após o sumário
                inteiro_teor = conteudo.replace(sumario_match.group(0), '').strip()
                decisao['inteiro_teor'] = inteiro_teor
            else:
                # Se não há sumário, todo o conteúdo é inteiro teor
                decisao['inteiro_teor'] = conteudo.strip()
            
            decisoes.append(decisao)
        
        return decisoes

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

    def identificar_tipo_beneficio(self, texto: str) -> str:
        """Identifica se é BPC Idoso ou BPC Deficiente"""
        
        # Buscar por indicadores de idade
        indicadores_idoso = [
            r'idos[ao]?\s+de\s+(\d+)\s+anos',
            r'idade\s+de\s+(\d+)\s+anos',
            r'(\d+)\s+anos?\s+de\s+idade',
            r'idos[ao]?\s+(\d+)\s+anos'
        ]
        
        # Buscar por indicadores de deficiência
        indicadores_deficiencia = [
            r'deficiência',
            r'deficiente',
            r'incapacidade',
            r'limitação',
            r'patologia',
            r'doença'
        ]
        
        # Verificar idade
        for padrao in indicadores_idoso:
            matches = re.findall(padrao, texto, re.IGNORECASE)
            if matches:
                try:
                    idade = int(matches[0])
                    if idade >= 65:
                        return "BPC Idoso"
                except ValueError:
                    continue
        
        # Verificar deficiência
        for padrao in indicadores_deficiencia:
            if re.search(padrao, texto, re.IGNORECASE):
                return "BPC Deficiente"
        
        return "BPC (Tipo não identificado)"

    def extrair_patologias_especificas_decisao(self, texto: str) -> List[str]:
        """Extrai patologias específicas para uma decisão individual"""
        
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

    def processar_decisao_individual(self, decisao: Dict) -> Dict:
        """Processa uma decisão individual e extrai informações específicas"""
        
        # Combinar sumário e inteiro teor para análise
        texto_completo = f"{decisao['sumario_executivo']}\n{decisao['inteiro_teor']}"
        
        # Extrair informações específicas desta decisão
        relator = self.limpar_relator(texto_completo)
        tribunal = self.limpar_tribunal(texto_completo)
        tipo_beneficio = self.identificar_tipo_beneficio(texto_completo)
        patologias = self.extrair_patologias_especificas_decisao(texto_completo)
        idade = self.extrair_idade_limpa(texto_completo)
        data = self.extrair_data_limpa(texto_completo)
        resultado = self.extrair_resultado_limpo(texto_completo)
        
        # Criar sumário executivo corrigido
        sumario_corrigido = f"""### 📋 SUMÁRIO EXECUTIVO - DECISÃO {decisao['numero']}

- **Relator(a):** {relator}
- **Tribunal:** {tribunal}
- **Recorrente:** Parte autora
- **Recorrido(a):** INSS
- **Tipo de Benefício:** {tipo_beneficio}
- **Patologias Identificadas:** {', '.join(patologias) if patologias else 'Não identificadas'}
- **Idade do Requerente:** {idade if idade else 'Não identificada'}
- **Data do Pedido:** {data if data else 'Não identificada'}
- **Resultado do Recurso:** {'Provido' if resultado['provido'] else 'Negado' if resultado['negado'] else 'Parcial' if resultado['parcial'] else 'Não identificado'}
- **Decisão Final:** {'Benefício concedido' if resultado['provido'] else 'Benefício negado' if resultado['negado'] else 'Benefício parcial' if resultado['parcial'] else 'Não identificado'}

"""
        
        return {
            'numero': decisao['numero'],
            'sumario_executivo': sumario_corrigido,
            'inteiro_teor': decisao['inteiro_teor'],
            'relator': relator,
            'tribunal': tribunal,
            'tipo_beneficio': tipo_beneficio,
            'patologias': patologias,
            'idade': idade,
            'data': data,
            'resultado': resultado
        }

    def processar_fragmento(self, arquivo: str) -> str:
        """Processa um fragmento e retorna versão corrigida"""
        
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Dividir em decisões individuais
        decisoes = self.dividir_em_decisoes(conteudo)
        
        # Processar cada decisão individualmente
        decisoes_processadas = []
        for decisao in decisoes:
            decisao_processada = self.processar_decisao_individual(decisao)
            decisoes_processadas.append(decisao_processada)
        
        # Reconstruir o fragmento com decisões processadas
        fragmento_corrigido = f"# FRAGMENTO {arquivo.split('fragmento_')[1].split('_')[0]} - DECISÕES JUDICIAIS BPC/LOAS\n\n"
        fragmento_corrigido += f"Este fragmento contém {len(decisoes_processadas)} decisões.\n\n"
        fragmento_corrigido += "---\n\n"
        
        for decisao in decisoes_processadas:
            fragmento_corrigido += f"## DECISÃO {decisao['numero']}\n"
            fragmento_corrigido += decisao['sumario_executivo']
            fragmento_corrigido += "\n"
            fragmento_corrigido += "### 📄 INTEIRO TEOR\n\n"
            fragmento_corrigido += decisao['inteiro_teor']
            fragmento_corrigido += "\n\n---\n\n"
        
        return fragmento_corrigido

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
                arquivo_corrigido = f"{nome_base}_ESTRUTURADO_V4.md"
                
                # Salvar arquivo corrigido
                with open(arquivo_corrigido, 'w', encoding='utf-8') as f:
                    f.write(conteudo_corrigido)
                
                print(f"✅ Corrigido: {os.path.basename(arquivo)} → {os.path.basename(arquivo_corrigido)}")
                
            except Exception as e:
                print(f"❌ Erro ao processar {arquivo}: {e}")
        
        print(f"🎉 Processamento concluído! Arquivos corrigidos salvos com sufixo '_ESTRUTURADO_V4.md'")

def main():
    """Função principal"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    print("🔧 Iniciando correção de estrutura de fragmentos V4...")
    
    corretor = CorretorEstruturaFragmentosV4(diretorio_fragmentos)
    corretor.processar_todos_fragmentos()

if __name__ == "__main__":
    main() 