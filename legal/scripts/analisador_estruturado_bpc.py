#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script robusto para análise estruturada das decisões BPC/LOAS
Analisa corretamente a estrutura dos dados nos fragmentos
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

class AnalisadorEstruturadoBPC:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        self.decisoes = []
        self.estatisticas = {
            'total': 0,
            'procedentes': 0,
            'improcedentes': 0,
            'bpc_deficiencia': 0,
            'bpc_idoso': 0,
            'patologias_deficiencia': {},
            'fundamentacoes_deficiencia': [],
            'parte_1': {'total': 0, 'procedentes': 0, 'improcedentes': 0},
            'parte_2': {'total': 0, 'procedentes': 0, 'improcedentes': 0}
        }
    
    def analisar_todos_fragmentos(self):
        """Analisa todos os fragmentos disponíveis"""
        print("🔍 Iniciando análise estruturada de todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            print(f"📄 Analisando: {fragmento.name}")
            self.analisar_fragmento(fragmento)
        
        print(f"✅ Análise concluída! Total de decisões: {self.estatisticas['total']}")
    
    def analisar_fragmento(self, caminho_fragmento: Path):
        """Analisa um fragmento específico"""
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Identifica se é parte 1 ou parte 2 baseado no nome do arquivo
        numero_fragmento = int(caminho_fragmento.stem.split('_')[1])
        parte = "parte_1" if numero_fragmento <= 12 else "parte_2"
        
        # Extrai decisões do fragmento
        decisoes_fragmento = self.extrair_decisoes(conteudo, parte)
        self.decisoes.extend(decisoes_fragmento)
        
        # Atualiza estatísticas
        self.estatisticas['total'] += len(decisoes_fragmento)
        self.estatisticas[parte]['total'] += len(decisoes_fragmento)
        
        for decisao in decisoes_fragmento:
            if decisao['resultado'] == 'procedente':
                self.estatisticas['procedentes'] += 1
                self.estatisticas[parte]['procedentes'] += 1
                
                if decisao['tipo'] == 'deficiencia':
                    self.estatisticas['bpc_deficiencia'] += 1
                    
                    # Registra patologia
                    if decisao['patologia']:
                        patologia = decisao['patologia'].lower()
                        self.estatisticas['patologias_deficiencia'][patologia] = self.estatisticas['patologias_deficiencia'].get(patologia, 0) + 1
                    
                    # Registra fundamentação
                    if decisao['fundamentacao']:
                        self.estatisticas['fundamentacoes_deficiencia'].append({
                            'processo': decisao['processo'],
                            'patologia': decisao['patologia'],
                            'fundamentacao': decisao['fundamentacao'],
                            'parte': parte
                        })
                elif decisao['tipo'] == 'idoso':
                    self.estatisticas['bpc_idoso'] += 1
            else:
                self.estatisticas['improcedentes'] += 1
                self.estatisticas[parte]['improcedentes'] += 1
    
    def extrair_decisoes(self, conteudo: str, parte: str) -> List[Dict]:
        """Extrai decisões individuais do conteúdo"""
        decisoes = []
        
        # Padrões diferentes para parte 1 e parte 2
        if parte == "parte_1":
            # Parte 1 usa ## DECISÃO (maiúsculo)
            partes_decisao = re.split(r'## DECISÃO \d+', conteudo)
        else:
            # Parte 2 usa ## Decisão (com D maiúsculo)
            partes_decisao = re.split(r'## Decisão \d+', conteudo)
        
        for i, parte_decisao in enumerate(partes_decisao[1:], 1):  # Pula primeira parte (cabeçalho)
            decisao = self.analisar_decisao_individual(parte_decisao, i, parte)
            decisoes.append(decisao)
        
        return decisoes
    
    def analisar_decisao_individual(self, conteudo_decisao: str, numero: int, parte: str) -> Dict:
        """Analisa uma decisão individual"""
        decisao = {
            'numero': numero,
            'parte': parte,
            'processo': None,
            'resultado': 'improcedente',
            'tipo': 'deficiencia',
            'patologia': None,
            'fundamentacao': None
        }
        
        # Extrai número do processo
        processo_match = re.search(r'[0-9]{7}-[0-9]{2}\.[0-9]{4}\.[0-9]{1}\.[0-9]{2}\.[0-9]{4}', conteudo_decisao)
        if processo_match:
            decisao['processo'] = processo_match.group()
        
        # Identifica resultado - padrões mais abrangentes
        padroes_procedente = [
            r'PROVIDO|PROCEDENTE|FAVORÁVEL|CONCEDIDO|DEFERIDO|PROVIDO AO RECURSO|PROVIDO À APELAÇÃO',
            r'DAR PROVIMENTO|CONCEDER O BENEFÍCIO|FAZ JUS AO BENEFÍCIO',
            r'APELAÇÃO PROVIDA|RECURSO PROVIDO'
        ]
        
        padroes_improcedente = [
            r'IMPROVIDO|IMPROCEDENTE|DESFAVORÁVEL|INDEFERIDO|NEGAR PROVIMENTO',
            r'NEGAR PROVIMENTO AO RECURSO|NEGAR PROVIMENTO À APELAÇÃO',
            r'APELAÇÃO IMPROVIDA|RECURSO IMPROVIDO'
        ]
        
        # Verifica se é procedente
        for padrao in padroes_procedente:
            if re.search(padrao, conteudo_decisao, re.IGNORECASE):
                decisao['resultado'] = 'procedente'
                break
        
        # Se não encontrou padrão de procedente, verifica improcedente
        if decisao['resultado'] == 'improcedente':
            for padrao in padroes_improcedente:
                if re.search(padrao, conteudo_decisao, re.IGNORECASE):
                    break
        
        # Identifica tipo (deficiência ou idoso)
        if re.search(r'65 anos|idoso|idade avançada|pessoa idosa|idoso com|idoso de', conteudo_decisao, re.IGNORECASE):
            decisao['tipo'] = 'idoso'
        elif re.search(r'deficiência|deficiente|portador de deficiência|pessoa com deficiência|CID', conteudo_decisao, re.IGNORECASE):
            decisao['tipo'] = 'deficiencia'
        
        # Extrai patologia - lista expandida
        patologias = [
            'epilepsia', 'diabetes', 'depressão', 'TDAH', 'autismo', 'TEA', 
            'Transtorno do Espectro Autista', 'esclerose', 'paralisia', 
            'amputação', 'cegueira', 'surdez', 'síndrome de Down', 'neoplasia',
            'câncer', 'CID F', 'CID C', 'CID G', 'tea', 'esquizofrenia',
            'transtorno bipolar', 'ansiedade', 'hipertensão', 'cardiopatia',
            'nefropatia', 'hepatopatia', 'parkinson', 'alzheimer'
        ]
        
        for patologia in patologias:
            if re.search(patologia, conteudo_decisao, re.IGNORECASE):
                decisao['patologia'] = patologia
                break
        
        # Extrai fundamentação (se procedente e deficiência)
        if decisao['resultado'] == 'procedente' and decisao['tipo'] == 'deficiencia':
            # Busca por frases típicas de fundamentação
            fundamentacoes = [
                r'deficiência.*?comprovada',
                r'incapacidade.*?total.*?permanente',
                r'miserabilidade.*?comprovada',
                r'requisito.*?deficiência.*?incontroverso',
                r'laudo.*?pericial.*?atestou',
                r'impedimento.*?longo.*?prazo',
                r'barreiras.*?obstruir.*?participação',
                r'deficiência.*?não.*?disponibilizados.*?SUS',
                r'incapacidade.*?trabalho',
                r'impedimento.*?natureza.*?física.*?mental',
                r'participação.*?plena.*?efetiva.*?sociedade'
            ]
            
            for padrao in fundamentacoes:
                match = re.search(padrao, conteudo_decisao, re.IGNORECASE)
                if match:
                    decisao['fundamentacao'] = match.group()
                    break
        
        return decisao
    
    def gerar_relatorio_estruturado(self) -> str:
        """Gera relatório estruturado e detalhado"""
        print("📊 Gerando relatório estruturado...")
        
        # Calcula percentuais com proteção contra divisão por zero
        taxa_procedentes = (self.estatisticas['procedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        taxa_improcedentes = (self.estatisticas['improcedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        
        relatorio = f"""# RELATÓRIO ESTRUTURADO - ANÁLISE DAS DECISÕES BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Total de Decisões Analisadas:** {self.estatisticas['total']} decisões

### 🎯 DISTRIBUIÇÃO POR RESULTADO
- **Decisões Procedentes:** {self.estatisticas['procedentes']} decisões ({taxa_procedentes:.1f}%)
- **Decisões Improcedentes:** {self.estatisticas['improcedentes']} decisões ({taxa_improcedentes:.1f}%)

### 📈 ANÁLISE POR PARTE DOS DADOS
- **Parte 1:** {self.estatisticas['parte_1']['total']} decisões ({self.estatisticas['parte_1']['procedentes']} procedentes, {self.estatisticas['parte_1']['improcedentes']} improcedentes)
- **Parte 2:** {self.estatisticas['parte_2']['total']} decisões ({self.estatisticas['parte_2']['procedentes']} procedentes, {self.estatisticas['parte_2']['improcedentes']} improcedentes)

### 👥 DISTRIBUIÇÃO DOS CASOS PROCEDENTES
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} casos ({(self.estatisticas['bpc_deficiencia']/self.estatisticas['procedentes']*100) if self.estatisticas['procedentes'] > 0 else 0:.1f}% dos procedentes)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} casos ({(self.estatisticas['bpc_idoso']/self.estatisticas['procedentes']*100) if self.estatisticas['procedentes'] > 0 else 0:.1f}% dos procedentes)

## 🏥 PATOLOGIAS IDENTIFICADAS (CASOS DE DEFICIÊNCIA PROCEDENTES)

### **Patologias com Maior Incidência:**
"""
        
        # Ordena patologias por frequência
        patologias_ordenadas = sorted(self.estatisticas['patologias_deficiencia'].items(), key=lambda x: x[1], reverse=True)
        
        for patologia, quantidade in patologias_ordenadas:
            relatorio += f"- **{patologia.title()}:** {quantidade} caso(s)\n"
        
        relatorio += f"""
## 📝 FUNDAMENTAÇÕES DOS MAGISTRADOS (CASOS DE DEFICIÊNCIA PROCEDENTES)

### **Como os Magistrados Reconhecem o Direito da Pessoa com Deficiência:**

"""
        
        # Agrupa fundamentações por tipo
        tipos_fundamentacao = {
            'deficiência comprovada': [],
            'incapacidade total e permanente': [],
            'miserabilidade comprovada': [],
            'requisito incontroverso': [],
            'laudo pericial': [],
            'impedimento longo prazo': [],
            'barreiras e participação': [],
            'serviços não disponibilizados': [],
            'incapacidade para trabalho': [],
            'impedimento natureza física/mental': [],
            'participação plena sociedade': []
        }
        
        for fund in self.estatisticas['fundamentacoes_deficiencia']:
            fundamentacao = fund['fundamentacao'].lower()
            
            if 'deficiência' in fundamentacao and 'comprovada' in fundamentacao:
                tipos_fundamentacao['deficiência comprovada'].append(fund)
            elif 'incapacidade' in fundamentacao and ('total' in fundamentacao or 'permanente' in fundamentacao):
                tipos_fundamentacao['incapacidade total e permanente'].append(fund)
            elif 'miserabilidade' in fundamentacao and 'comprovada' in fundamentacao:
                tipos_fundamentacao['miserabilidade comprovada'].append(fund)
            elif 'incontroverso' in fundamentacao:
                tipos_fundamentacao['requisito incontroverso'].append(fund)
            elif 'laudo' in fundamentacao and 'pericial' in fundamentacao:
                tipos_fundamentacao['laudo pericial'].append(fund)
            elif 'impedimento' in fundamentacao and 'longo' in fundamentacao:
                tipos_fundamentacao['impedimento longo prazo'].append(fund)
            elif 'barreiras' in fundamentacao and 'participação' in fundamentacao:
                tipos_fundamentacao['barreiras e participação'].append(fund)
            elif 'não disponibilizados' in fundamentacao or 'sus' in fundamentacao:
                tipos_fundamentacao['serviços não disponibilizados'].append(fund)
            elif 'incapacidade' in fundamentacao and 'trabalho' in fundamentacao:
                tipos_fundamentacao['incapacidade para trabalho'].append(fund)
            elif 'impedimento' in fundamentacao and ('natureza' in fundamentacao or 'física' in fundamentacao or 'mental' in fundamentacao):
                tipos_fundamentacao['impedimento natureza física/mental'].append(fund)
            elif 'participação' in fundamentacao and ('plena' in fundamentacao or 'sociedade' in fundamentacao):
                tipos_fundamentacao['participação plena sociedade'].append(fund)
        
        # Adiciona fundamentações por tipo
        for tipo, casos in tipos_fundamentacao.items():
            if casos:
                relatorio += f"### **{tipo.title()}** ({len(casos)} casos)\n"
                for caso in casos[:3]:  # Mostra apenas os primeiros 3 exemplos
                    relatorio += f"- **Processo:** {caso['processo'] or 'Não identificado'}\n"
                    relatorio += f"  **Patologia:** {caso['patologia'] or 'Não especificada'}\n"
                    relatorio += f"  **Parte:** {caso['parte']}\n"
                    relatorio += f"  **Fundamentação:** \"{caso['fundamentacao']}\"\n\n"
        
        relatorio += f"""
## 📈 ANÁLISE ESTATÍSTICA DETALHADA

### Taxa de Sucesso por Categoria
- **Deficiência:** {self.estatisticas['bpc_deficiencia']} de {sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')} casos ({(self.estatisticas['bpc_deficiencia']/sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')*100) if sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia') > 0 else 0:.1f}% de sucesso)
- **Idoso:** {self.estatisticas['bpc_idoso']} de {sum(1 for d in self.decisoes if d['tipo'] == 'idoso')} casos ({(self.estatisticas['bpc_idoso']/sum(1 for d in self.decisoes if d['tipo'] == 'idoso')*100) if sum(1 for d in self.decisoes if d['tipo'] == 'idoso') > 0 else 0:.1f}% de sucesso)

### Análise por Parte dos Dados
- **Parte 1:** Taxa de procedência de {(self.estatisticas['parte_1']['procedentes']/self.estatisticas['parte_1']['total']*100) if self.estatisticas['parte_1']['total'] > 0 else 0:.1f}%
- **Parte 2:** Taxa de procedência de {(self.estatisticas['parte_2']['procedentes']/self.estatisticas['parte_2']['total']*100) if self.estatisticas['parte_2']['total'] > 0 else 0:.1f}%

### Principais Observações
1. **Documentação médica robusta** é fundamental para casos de deficiência
2. **Laudos periciais detalhados** aumentam significativamente as chances de aprovação
3. **CIDs específicos** são essenciais para o reconhecimento da deficiência
4. **Miserabilidade** continua sendo o critério mais discutido nos casos
5. **Análise caso a caso** prevalece sobre critérios objetivos rígidos
6. **Diferentes estruturas de dados** foram identificadas entre as partes

---
*Relatório gerado automaticamente em {datetime.now().strftime('%d/%m/%Y às %H:%M:%S')}*
*Local: {Path.cwd()}*
"""
        
        return relatorio
    
    def salvar_relatorio(self, relatorio: str, caminho_saida: str = None):
        """Salva o relatório em arquivo"""
        if not caminho_saida:
            caminho_saida = "legal/Analise INSS - BPC/RELATORIO_ESTRUTURADO_BPC.md"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"✅ Relatório salvo em: {caminho_saida}")

def main():
    # Cria analisador
    analisador = AnalisadorEstruturadoBPC()
    
    # Analisa fragmentos
    analisador.analisar_todos_fragmentos()
    
    # Gera relatório
    relatorio = analisador.gerar_relatorio_estruturado()
    
    # Salva relatório
    analisador.salvar_relatorio(relatorio)
    
    print("=" * 80)
    print(relatorio)

if __name__ == "__main__":
    main() 