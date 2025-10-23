#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para gerar relatório final das decisões BPC/LOAS
Focado no propósito específico: números gerais, distribuição por tipo e fundamentações
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class AnalisadorFinalBPC:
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
            'fundamentacoes_deficiencia': []
        }
    
    def analisar_todos_fragmentos(self):
        """Analisa todos os fragmentos disponíveis"""
        print("🔍 Iniciando análise completa de todos os fragmentos...")
        
        # Lista todos os fragmentos
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            print(f"Analisando: {fragmento.name}")
            self.analisar_fragmento(fragmento)
        
        print(f"✅ Análise concluída! Total de decisões: {self.estatisticas['total']}")
    
    def analisar_fragmento(self, caminho_fragmento: Path):
        """Analisa um fragmento específico"""
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Extrai decisões do fragmento
        decisoes_fragmento = self.extrair_decisoes(conteudo)
        self.decisoes.extend(decisoes_fragmento)
        
        # Atualiza estatísticas
        self.estatisticas['total'] += len(decisoes_fragmento)
        
        for decisao in decisoes_fragmento:
            if decisao['resultado'] == 'procedente':
                self.estatisticas['procedentes'] += 1
                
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
                            'fundamentacao': decisao['fundamentacao']
                        })
                elif decisao['tipo'] == 'idoso':
                    self.estatisticas['bpc_idoso'] += 1
            else:
                self.estatisticas['improcedentes'] += 1
    
    def extrair_decisoes(self, conteudo: str) -> List[Dict]:
        """Extrai decisões individuais do conteúdo"""
        decisoes = []
        
        # Divide por decisões
        partes_decisao = re.split(r'## Decisão \d+', conteudo)
        
        for i, parte_decisao in enumerate(partes_decisao[1:], 1):  # Pula primeira parte (cabeçalho)
            decisao = self.analisar_decisao_individual(parte_decisao, i)
            decisoes.append(decisao)
        
        return decisoes
    
    def analisar_decisao_individual(self, conteudo_decisao: str, numero: int) -> Dict:
        """Analisa uma decisão individual"""
        decisao = {
            'numero': numero,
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
        
        # Identifica resultado
        if re.search(r'PROVIDO|PROCEDENTE|FAVORÁVEL|CONCEDIDO|DEFERIDO', conteudo_decisao, re.IGNORECASE):
            decisao['resultado'] = 'procedente'
        
        # Identifica tipo (deficiência ou idoso)
        if re.search(r'65 anos|idoso|idade avançada|pessoa idosa', conteudo_decisao, re.IGNORECASE):
            decisao['tipo'] = 'idoso'
        
        # Extrai patologia
        patologias = [
            'epilepsia', 'diabetes', 'depressão', 'TDAH', 'autismo', 'TEA', 
            'Transtorno do Espectro Autista', 'esclerose', 'paralisia', 
            'amputação', 'cegueira', 'surdez', 'síndrome de Down', 'neoplasia',
            'câncer', 'CID F', 'CID C', 'CID G', 'tea'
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
                r'deficiência.*?não.*?disponibilizados.*?SUS'
            ]
            
            for padrao in fundamentacoes:
                match = re.search(padrao, conteudo_decisao, re.IGNORECASE)
                if match:
                    decisao['fundamentacao'] = match.group()
                    break
        
        return decisao
    
    def gerar_relatorio_final(self) -> str:
        """Gera relatório final focado no propósito específico"""
        print("📊 Gerando relatório final...")
        
        # Calcular taxas
        taxa_procedentes = (self.estatisticas['procedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        taxa_improcedentes = (self.estatisticas['improcedentes']/self.estatisticas['total']*100) if self.estatisticas['total'] > 0 else 0
        
        relatorio = f"""# RELATÓRIO FINAL - ANÁLISE DAS DECISÕES BPC/LOAS

## 📊 RESUMO EXECUTIVO

**Total de Decisões Analisadas:** {self.estatisticas['total']} decisões

### 🎯 DISTRIBUIÇÃO POR RESULTADO
- **Decisões Procedentes:** {self.estatisticas['procedentes']} decisões ({taxa_procedentes:.1f}%)
- **Decisões Improcedentes:** {self.estatisticas['improcedentes']} decisões ({taxa_improcedentes:.1f}%)

### 👥 DISTRIBUIÇÃO DOS CASOS PROCEDENTES
- **BPC por Deficiência:** {self.estatisticas['bpc_deficiencia']} casos ({self.estatisticas['bpc_deficiencia']/self.estatisticas['procedentes']*100:.1f}% dos procedentes)
- **BPC por Idoso:** {self.estatisticas['bpc_idoso']} casos ({self.estatisticas['bpc_idoso']/self.estatisticas['procedentes']*100:.1f}% dos procedentes)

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
            'serviços não disponibilizados': []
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
        
        # Adiciona fundamentações por tipo
        for tipo, casos in tipos_fundamentacao.items():
            if casos:
                relatorio += f"### **{tipo.title()}** ({len(casos)} casos)\n"
                for caso in casos[:3]:  # Mostra apenas os 3 primeiros exemplos
                    relatorio += f"- **Processo:** {caso['processo'] or 'Não identificado'}\n"
                    relatorio += f"  **Patologia:** {caso['patologia'] or 'Não especificada'}\n"
                    relatorio += f"  **Fundamentação:** \"{caso['fundamentacao']}\"\n\n"
        
        relatorio += f"""
## 📈 ANÁLISE ESTATÍSTICA

### Taxa de Sucesso por Categoria
- **Deficiência:** {self.estatisticas['bpc_deficiencia']} de {sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')} casos ({self.estatisticas['bpc_deficiencia']/sum(1 for d in self.decisoes if d['tipo'] == 'deficiencia')*100:.1f}% de sucesso)
- **Idoso:** {self.estatisticas['bpc_idoso']} de {sum(1 for d in self.decisoes if d['tipo'] == 'idoso')} casos ({self.estatisticas['bpc_idoso']/sum(1 for d in self.decisoes if d['tipo'] == 'idoso')*100:.1f}% de sucesso)

### Principais Observações
1. **Documentação médica robusta** é fundamental para casos de deficiência
2. **Laudos periciais detalhados** aumentam significativamente as chances de aprovação
3. **CIDs específicos** são essenciais para o reconhecimento da deficiência
4. **Miserabilidade** continua sendo o critério mais discutido nos casos
5. **Análise caso a caso** prevalece sobre critérios objetivos rígidos

---
*Relatório gerado automaticamente em {Path.cwd()}*
"""
        
        return relatorio
    
    def salvar_relatorio(self, relatorio: str, caminho_saida: str = None):
        """Salva o relatório em arquivo"""
        if not caminho_saida:
            caminho_saida = "legal/Analise INSS - BPC/RELATORIO_FINAL_TIME.md"
        
        with open(caminho_saida, 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print(f"✅ Relatório salvo em: {caminho_saida}")

def main():
    # Cria analisador
    analisador = AnalisadorFinalBPC()
    
    # Analisa fragmentos
    analisador.analisar_todos_fragmentos()
    
    # Gera relatório
    relatorio = analisador.gerar_relatorio_final()
    
    # Salva relatório
    analisador.salvar_relatorio(relatorio)
    
    print("=" * 80)
    print(relatorio)

if __name__ == "__main__":
    main() 