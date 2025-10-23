#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para extrair todos os números de processo dos fragmentos e gerar um arquivo CSV
"""
import re
import os
import csv
from pathlib import Path
from typing import List, Dict, Any

class ExtratorProcessosCSV:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        self.processos = []
        
    def extrair_processo_de_texto(self, texto: str) -> str:
        """Extrai número de processo do texto usando regex"""
        # Padrão para números de processo: XXXX-XX.XXXX.X.XX.XXXX
        padrao_processo = r'[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]{1}\.[0-9]{2}\.[0-9]{4}'
        match = re.search(padrao_processo, texto)
        return match.group() if match else "Não identificado"
    
    def extrair_informacoes_decisao(self, conteudo_decisao: str, numero_decisao: int, fragmento: str) -> Dict[str, str]:
        """Extrai informações da decisão"""
        info = {
            'fragmento': fragmento,
            'decisao': numero_decisao,
            'processo': 'Não identificado',
            'relator': 'Não identificado',
            'tribunal': 'Não identificado',
            'resultado': 'Não identificado',
            'tipo_beneficio': 'Não identificado'
        }
        
        # Extrai número do processo
        info['processo'] = self.extrair_processo_de_texto(conteudo_decisao)
        
        # Extrai relator
        relator_match = re.search(r'RELATOR[A]?:?\s*([^,\n]+)', conteudo_decisao, re.IGNORECASE)
        if relator_match:
            info['relator'] = relator_match.group(1).strip()
        
        # Extrai tribunal
        if re.search(r'JUSTIÇA FEDERAL', conteudo_decisao, re.IGNORECASE):
            info['tribunal'] = 'Justiça Federal'
        elif re.search(r'TRF', conteudo_decisao, re.IGNORECASE):
            info['tribunal'] = 'TRF'
        
        # Determina tipo de benefício
        if re.search(r'deficiência|deficiente|incapacidade|laudo|médico|exames|CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'BPC Deficiência'
        elif re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'BPC Idoso'
        
        # Classifica resultado
        if re.search(r'NEGAR PROVIMENTO|IMPROVIDO AO RECURSO|IMPROVIDO À APELAÇÃO', conteudo_decisao, re.IGNORECASE):
            info['resultado'] = 'Improvido'
        elif re.search(r'PROVIDO AO RECURSO|APELAÇÃO PROVIDA|PROCEDENTE|FAVORÁVEL', conteudo_decisao, re.IGNORECASE):
            info['resultado'] = 'Provido'
        
        return info
    
    def processar_fragmento(self, caminho_fragmento: Path):
        """Processa um fragmento e extrai informações das decisões"""
        print(f"📄 Processando: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide por decisões
        partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes_decisao) <= 1:
            print(f"⚠️  Nenhuma decisão encontrada em {caminho_fragmento.name}")
            return
        
        # Processa cada decisão
        for i in range(1, len(partes_decisao), 2):
            if i + 1 < len(partes_decisao):
                cabecalho_decisao = partes_decisao[i]  # "## DECISÃO X"
                conteudo_decisao = partes_decisao[i + 1]  # Conteúdo da decisão
                
                # Extrai número da decisão
                numero_match = re.search(r'DECISÃO (\d+)', cabecalho_decisao)
                if numero_match:
                    numero_decisao = int(numero_match.group(1))
                    
                    # Extrai informações da decisão
                    info = self.extrair_informacoes_decisao(conteudo_decisao, numero_decisao, caminho_fragmento.name)
                    self.processos.append(info)
    
    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos"""
        print("🔍 Iniciando extração de processos de todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            self.processar_fragmento(fragmento)
        
        print(f"✅ Extração concluída! {len(self.processos)} processos encontrados")
    
    def gerar_csv(self, nome_arquivo: str = "processos_bpc.csv"):
        """Gera arquivo CSV com todos os processos"""
        print(f"📊 Gerando arquivo CSV: {nome_arquivo}")
        
        caminho_csv = self.pasta_fragmentos / nome_arquivo
        
        with open(caminho_csv, 'w', newline='', encoding='utf-8') as csvfile:
            # Define as colunas
            fieldnames = [
                'fragmento', 
                'decisao', 
                'processo', 
                'relator', 
                'tribunal', 
                'resultado', 
                'tipo_beneficio'
            ]
            
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            # Escreve o cabeçalho
            writer.writeheader()
            
            # Escreve os dados
            for processo in self.processos:
                writer.writerow(processo)
        
        print(f"✅ Arquivo CSV salvo em: {caminho_csv}")
        
        # Gera estatísticas
        self.gerar_estatisticas()
    
    def gerar_estatisticas(self):
        """Gera estatísticas dos processos extraídos"""
        print("📈 Gerando estatísticas...")
        
        total_processos = len(self.processos)
        processos_unicos = len(set(p['processo'] for p in self.processos if p['processo'] != 'Não identificado'))
        
        # Conta por resultado
        providos = len([p for p in self.processos if p['resultado'] == 'Provido'])
        improvidos = len([p for p in self.processos if p['resultado'] == 'Improvido'])
        nao_identificados = len([p for p in self.processos if p['resultado'] == 'Não identificado'])
        
        # Conta por tipo de benefício
        bpc_deficiencia = len([p for p in self.processos if p['tipo_beneficio'] == 'BPC Deficiência'])
        bpc_idoso = len([p for p in self.processos if p['tipo_beneficio'] == 'BPC Idoso'])
        nao_identificado_tipo = len([p for p in self.processos if p['tipo_beneficio'] == 'Não identificado'])
        
        # Salva estatísticas
        estatisticas = f"""# 📊 ESTATÍSTICAS DOS PROCESSOS EXTRAÍDOS

## 🎯 RESUMO GERAL

**Data da extração:** {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M:%S')}

### 📈 NÚMEROS GERAIS

- **Total de decisões processadas:** {total_processos}
- **Processos únicos identificados:** {processos_unicos}
- **Decisões sem processo identificado:** {total_processos - processos_unicos}

### 📊 DISTRIBUIÇÃO POR RESULTADO

- **Decisões Providas:** {providos} ({(providos/total_processos*100) if total_processos > 0 else 0:.1f}%)
- **Decisões Improvidas:** {improvidos} ({(improvidos/total_processos*100) if total_processos > 0 else 0:.1f}%)
- **Não identificadas:** {nao_identificados} ({(nao_identificados/total_processos*100) if total_processos > 0 else 0:.1f}%)

### 📋 DISTRIBUIÇÃO POR TIPO DE BENEFÍCIO

- **BPC Deficiência:** {bpc_deficiencia} ({(bpc_deficiencia/total_processos*100) if total_processos > 0 else 0:.1f}%)
- **BPC Idoso:** {bpc_idoso} ({(bpc_idoso/total_processos*100) if total_processos > 0 else 0:.1f}%)
- **Não identificado:** {nao_identificado_tipo} ({(nao_identificado_tipo/total_processos*100) if total_processos > 0 else 0:.1f}%)

## 📝 OBSERVAÇÕES

- ✅ Extração automatizada de {total_processos} decisões
- ✅ Identificação de {processos_unicos} processos únicos
- ✅ Classificação por resultado e tipo de benefício
- ✅ Arquivo CSV gerado com sucesso
"""
        
        with open(self.pasta_fragmentos / "ESTATISTICAS_PROCESSOS.md", 'w', encoding='utf-8') as f:
            f.write(estatisticas)
        
        print("✅ Estatísticas salvas em: ESTATISTICAS_PROCESSOS.md")
        
        # Mostra resumo no terminal
        print(f"\n📊 RESUMO DA EXTRAÇÃO:")
        print(f"   • Total de decisões: {total_processos}")
        print(f"   • Processos únicos: {processos_unicos}")
        print(f"   • Providos: {providos}")
        print(f"   • Improvidos: {improvidos}")
        print(f"   • BPC Deficiência: {bpc_deficiencia}")
        print(f"   • BPC Idoso: {bpc_idoso}")

def main():
    extrator = ExtratorProcessosCSV()
    extrator.processar_todos_fragmentos()
    extrator.gerar_csv()
    print("\n🎉 Extração de processos finalizada!")

if __name__ == "__main__":
    main() 