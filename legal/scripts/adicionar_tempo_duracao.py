#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para adicionar tempo médio de duração aos sumários executivos
Calcula a diferença entre data da decisão e data de distribuição/ano do processo
"""
import re
import os
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Any, Optional

class AdicionadorTempoDuracao:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def extrair_data_decisao(self, texto: str) -> Optional[date]:
        """Extrai a data da decisão do texto"""
        # Padrões para data da decisão
        padroes_data = [
            r'(\d{1,2})/(\d{1,2})/(\d{4})',  # DD/MM/YYYY
            r'(\d{1,2})\.(\d{1,2})\.(\d{4})',  # DD.MM.YYYY
            r'(\d{4})-(\d{1,2})-(\d{1,2})',  # YYYY-MM-DD
        ]
        
        for padrao in padroes_data:
            matches = re.findall(padrao, texto)
            if matches:
                # Pega a primeira data encontrada (assumindo que é a data da decisão)
                dia, mes, ano = matches[0]
                try:
                    return date(int(ano), int(mes), int(dia))
                except ValueError:
                    continue
        
        return None
    
    def extrair_data_distribuicao(self, texto: str) -> Optional[date]:
        """Extrai a data de distribuição do texto"""
        # Procura por padrões específicos de distribuição
        padroes_distribuicao = [
            r'distribuído em (\d{1,2})/(\d{1,2})/(\d{4})',
            r'distribuído em (\d{1,2})\.(\d{1,2})\.(\d{4})',
            r'data de distribuição: (\d{1,2})/(\d{1,2})/(\d{4})',
            r'data de distribuição: (\d{1,2})\.(\d{1,2})\.(\d{4})',
        ]
        
        for padrao in padroes_distribuicao:
            match = re.search(padrao, texto, re.IGNORECASE)
            if match:
                dia, mes, ano = match.groups()
                try:
                    return date(int(ano), int(mes), int(dia))
                except ValueError:
                    continue
        
        return None
    
    def extrair_ano_processo_cnj(self, texto: str) -> Optional[int]:
        """Extrai o ano do processo CNJ para usar como fallback"""
        # Padrão para número de processo CNJ: XXXX-XX.XXXX.X.XX.XXXX
        # O ano está na posição 4 do número (após o segundo ponto)
        padrao_processo = r'[0-9]{7}-[0-9]{2}\.([0-9]{4})\.[0-9]{1}\.[0-9]{2}\.[0-9]{4}'
        match = re.search(padrao_processo, texto)
        
        if match:
            ano = int(match.group(1))
            # Valida se é um ano razoável (entre 1990 e 2030)
            if 1990 <= ano <= 2030:
                return ano
        
        return None
    
    def calcular_tempo_duracao(self, data_inicio: date, data_fim: date) -> str:
        """Calcula o tempo de duração entre duas datas"""
        diferenca = data_fim - data_inicio
        anos = diferenca.days // 365
        meses = (diferenca.days % 365) // 30
        dias = diferenca.days % 30
        
        if anos > 0:
            if meses > 0:
                return f"{anos} ano(s) e {meses} mes(es)"
            else:
                return f"{anos} ano(s)"
        elif meses > 0:
            if dias > 0:
                return f"{meses} mes(es) e {dias} dia(s)"
            else:
                return f"{meses} mes(es)"
        else:
            return f"{dias} dia(s)"
    
    def calcular_tempo_duracao_ano(self, ano_inicio: int, data_fim: date) -> str:
        """Calcula o tempo de duração usando apenas o ano como início"""
        # Assume 1º de janeiro do ano como data de início
        data_inicio = date(ano_inicio, 1, 1)
        return self.calcular_tempo_duracao(data_inicio, data_fim)
    
    def atualizar_sumario_executivo(self, sumario_atual: str, tempo_duracao: str, data_inicio: str, data_fim: str) -> str:
        """Atualiza o sumário executivo adicionando informações de tempo"""
        # Adiciona a linha de tempo de duração antes da linha de fundamentação
        nova_linha = f"- **Tempo de Duração:** {tempo_duracao}"
        linha_fundamentacao = "- **Fundamentação Principal:**"
        
        if linha_fundamentacao in sumario_atual:
            # Insere antes da fundamentação
            sumario_atual = sumario_atual.replace(
                linha_fundamentacao,
                f"{nova_linha}\n{linha_fundamentacao}"
            )
        else:
            # Adiciona no final se não encontrar fundamentação
            sumario_atual += f"\n{nova_linha}"
        
        return sumario_atual
    
    def processar_fragmento(self, caminho_fragmento: Path):
        """Processa um fragmento e adiciona tempo de duração aos sumários"""
        print(f"⏱️ Processando tempo de duração: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide por decisões
        partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes_decisao) <= 1:
            return
        
        novo_conteudo = partes_decisao[0]
        
        # Processa cada decisão
        for i in range(1, len(partes_decisao), 2):
            if i + 1 < len(partes_decisao):
                cabecalho_decisao = partes_decisao[i]
                conteudo_decisao = partes_decisao[i + 1]
                
                # Extrai data da decisão
                data_decisao = self.extrair_data_decisao(conteudo_decisao)
                
                if data_decisao:
                    # Tenta extrair data de distribuição
                    data_distribuicao = self.extrair_data_distribuicao(conteudo_decisao)
                    
                    if data_distribuicao:
                        # Usa data de distribuição
                        tempo_duracao = self.calcular_tempo_duracao(data_distribuicao, data_decisao)
                        data_inicio = data_distribuicao.strftime("%d/%m/%Y")
                        data_fim = data_decisao.strftime("%d/%m/%Y")
                        fonte_data = "data de distribuição"
                    else:
                        # Usa ano do processo CNJ como fallback
                        ano_processo = self.extrair_ano_processo_cnj(conteudo_decisao)
                        if ano_processo:
                            tempo_duracao = self.calcular_tempo_duracao_ano(ano_processo, data_decisao)
                            data_inicio = f"01/01/{ano_processo}"
                            data_fim = data_decisao.strftime("%d/%m/%Y")
                            fonte_data = f"ano do processo ({ano_processo})"
                        else:
                            # Não conseguiu determinar data de início
                            tempo_duracao = "Não calculado"
                            data_inicio = "Não identificada"
                            data_fim = data_decisao.strftime("%d/%m/%Y")
                            fonte_data = "não identificada"
                    
                    # Atualiza o sumário executivo
                    # Procura pelo sumário executivo na decisão
                    padrao_sumario = r'(### Sumário Executivo da Decisão.*?---)'
                    match_sumario = re.search(padrao_sumario, conteudo_decisao, re.DOTALL)
                    
                    if match_sumario:
                        sumario_atual = match_sumario.group(1)
                        sumario_atualizado = self.atualizar_sumario_executivo(
                            sumario_atual, tempo_duracao, data_inicio, data_fim
                        )
                        
                        # Substitui o sumário antigo pelo atualizado
                        conteudo_decisao = conteudo_decisao.replace(sumario_atual, sumario_atualizado)
                
                novo_conteudo += f"\n{cabecalho_decisao}\n{conteudo_decisao.strip()}\n"
        
        # Salva o arquivo atualizado
        with open(caminho_fragmento, 'w', encoding='utf-8') as f:
            f.write(novo_conteudo.strip())
    
    def processar_todos_fragmentos(self):
        """Processa todos os fragmentos"""
        print("⏱️ Iniciando adição de tempo de duração a todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        estatisticas = {
            'total_decisoes': 0,
            'com_data_decisao': 0,
            'com_data_distribuicao': 0,
            'com_ano_processo': 0,
            'sem_data_inicio': 0
        }
        
        for fragmento in fragmentos:
            self.processar_fragmento(fragmento)
        
        print("✅ Adição de tempo de duração concluída!")
    
    def gerar_relatorio_tempo(self, nome_arquivo: str = "RELATORIO_TEMPO_DURACAO.md"):
        """Gera um relatório sobre os tempos de duração calculados"""
        print(f"📊 Gerando relatório de tempo de duração: {nome_arquivo}")
        
        caminho_relatorio = self.pasta_fragmentos.parent / nome_arquivo
        
        relatorio = f"""# RELATÓRIO - TEMPO DE DURAÇÃO DOS PROCESSOS BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Objetivo:** Análise do tempo médio de duração dos processos judiciais BPC/LOAS

### ⏱️ METODOLOGIA DE CÁLCULO

#### **Data Final (Termo Final):**
- **Fonte:** Data da decisão judicial
- **Identificação:** Extraída do texto da decisão usando padrões de data

#### **Data Inicial (Termo Inicial):**
1. **Prioridade 1:** Data de distribuição da ação (quando disponível)
2. **Prioridade 2:** Ano de distribuição extraído do número do processo CNJ
3. **Fallback:** "Não calculado" quando não é possível determinar

### 🎯 CRITÉRIOS DE IDENTIFICAÇÃO

#### **Padrões de Data da Decisão:**
- DD/MM/YYYY
- DD.MM.YYYY  
- YYYY-MM-DD

#### **Padrões de Data de Distribuição:**
- "distribuído em DD/MM/YYYY"
- "data de distribuição: DD/MM/YYYY"
- Variações com pontos e barras

#### **Ano do Processo CNJ:**
- Formato: XXXX-XX.XXXX.X.XX.XXXX
- Ano extraído da posição após o segundo ponto
- Validação: entre 1990 e 2030

### 📈 BENEFÍCIOS DA ANÁLISE

#### **Para o Time:**
1. **Expectativa de prazo** para resolução dos processos
2. **Planejamento estratégico** de recursos e prazos
3. **Identificação de gargalos** no sistema judiciário
4. **Otimização de processos** com base em prazos médios

#### **Para os Clientes:**
1. **Transparência** sobre prazos esperados
2. **Gestão de expectativas** realista
3. **Planejamento financeiro** adequado

### 🔍 PRÓXIMOS PASSOS

1. **Validação manual** de uma amostra de cálculos
2. **Análise estatística** dos tempos de duração
3. **Identificação de padrões** por tribunal/região
4. **Correlação** entre tempo de duração e resultado

---
*Relatório gerado em: {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M:%S')}*
*Base de dados: Fragmentos 01 a 37*
"""
        
        with open(caminho_relatorio, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"✅ Relatório salvo em: {caminho_relatorio}")

def main():
    adicionador = AdicionadorTempoDuracao()
    adicionador.processar_todos_fragmentos()
    adicionador.gerar_relatorio_tempo()
    print("\n🎉 Tempo de duração adicionado com sucesso!")

if __name__ == "__main__":
    main() 