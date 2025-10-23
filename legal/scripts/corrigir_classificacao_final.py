#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script FINAL para corrigir a classificação de "provido" vs "improvido" 
com prioridade para padrões mais específicos
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class CorretorClassificacaoFinal:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def classificar_resultado_final(self, conteudo_decisao: str) -> Dict[str, str]:
        """Classifica o resultado com prioridade para padrões mais específicos"""
        
        # PRIORIDADE 1: Padrões mais específicos para IMPROVIDO (maior prioridade)
        padroes_improcedente_prioridade = [
            r'NEGAR PROVIMENTO',
            r'IMPROVIDO AO RECURSO',
            r'IMPROVIDO À APELAÇÃO',
            r'APELAÇÃO IMPROVIDA',
            r'RECURSO IMPROVIDO',
            r'NEGAR PROVIMENTO AOS EMBARGOS'
        ]
        
        # PRIORIDADE 2: Padrões mais específicos para PROVIDO
        padroes_provido_prioridade = [
            r'PROVIDO AO RECURSO',
            r'PROVIDO À APELAÇÃO', 
            r'APELAÇÃO PROVIDA',
            r'RECURSO PROVIDO',
            r'PROVIDO AOS EMBARGOS'
        ]
        
        # PRIORIDADE 3: Padrões gerais para PROVIDO
        padroes_provido_geral = [
            r'PROCEDENTE',
            r'FAVORÁVEL',
            r'CONCEDIDO',
            r'DEFERIDO',
            r'ACOLHIDO'
        ]
        
        # PRIORIDADE 4: Padrões gerais para IMPROVIDO
        padroes_improcedente_geral = [
            r'IMPROCEDENTE',
            r'DESFAVORÁVEL',
            r'NEGADO',
            r'INDEFERIDO',
            r'REJEITADO'
        ]
        
        resultado = 'Não identificado'
        decisao_final = 'Não identificada'
        
        # Verifica PRIORIDADE 1: Padrões específicos de IMPROVIDO
        for padrao in padroes_improcedente_prioridade:
            if re.search(padrao, conteudo_decisao, re.IGNORECASE):
                resultado = 'Improvido'
                decisao_final = 'Benefício negado'
                return {
                    'resultado_recurso': resultado,
                    'decisao_final': decisao_final
                }
        
        # Verifica PRIORIDADE 2: Padrões específicos de PROVIDO
        for padrao in padroes_provido_prioridade:
            if re.search(padrao, conteudo_decisao, re.IGNORECASE):
                resultado = 'Provido'
                decisao_final = 'Benefício concedido'
                return {
                    'resultado_recurso': resultado,
                    'decisao_final': decisao_final
                }
        
        # Verifica PRIORIDADE 3: Padrões gerais de PROVIDO
        for padrao in padroes_provido_geral:
            if re.search(padrao, conteudo_decisao, re.IGNORECASE):
                resultado = 'Provido'
                decisao_final = 'Benefício concedido'
                return {
                    'resultado_recurso': resultado,
                    'decisao_final': decisao_final
                }
        
        # Verifica PRIORIDADE 4: Padrões gerais de IMPROVIDO
        for padrao in padroes_improcedente_geral:
            if re.search(padrao, conteudo_decisao, re.IGNORECASE):
                resultado = 'Improvido'
                decisao_final = 'Benefício negado'
                return {
                    'resultado_recurso': resultado,
                    'decisao_final': decisao_final
                }
        
        return {
            'resultado_recurso': resultado,
            'decisao_final': decisao_final
        }
    
    def extrair_informacoes_decisao_final(self, conteudo_decisao: str) -> Dict[str, str]:
        """Extrai informações da decisão com classificação final corrigida"""
        info = {
            'relator': 'Não identificado',
            'tribunal': 'Não identificado',
            'recorrente': 'Parte autora',
            'recorrido': 'INSS',
            'tipo_beneficio': 'Não identificado',
            'data_pedido': 'Não identificada',
            'resultado_recurso': 'Não identificado',
            'decisao_final': 'Não identificada',
            'palavras_chave': []
        }
        
        # Extrai relator
        relator_match = re.search(r'RELATOR[A]?:?\s*([^,\n]+)', conteudo_decisao, re.IGNORECASE)
        if relator_match:
            info['relator'] = relator_match.group(1).strip()
        
        # Extrai tribunal
        if re.search(r'JUSTIÇA FEDERAL', conteudo_decisao, re.IGNORECASE):
            info['tribunal'] = 'Justiça Federal'
        elif re.search(r'TRF', conteudo_decisao, re.IGNORECASE):
            info['tribunal'] = 'TRF'
        
        # Determina tipo de benefício com prioridade para deficiência
        if re.search(r'deficiência|deficiente|incapacidade|laudo|médico|exames|CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa com Deficiência)'
        elif re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa Idosa)'
        
        # Classifica resultado usando critério final
        classificacao = self.classificar_resultado_final(conteudo_decisao)
        info['resultado_recurso'] = classificacao['resultado_recurso']
        info['decisao_final'] = classificacao['decisao_final']
        
        # Extrai data do pedido administrativo
        data_match = re.search(r'(\d{2}/\d{2}/\d{4})', conteudo_decisao)
        if data_match:
            info['data_pedido'] = data_match.group(1)
        
        # Gera palavras-chave
        palavras_chave = []
        
        # Palavras-chave para BPC Deficiência (prioridade)
        if re.search(r'deficiência|deficiente|incapacidade', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Deficiência')
        if re.search(r'laudo|médico|exames|pericial', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Laudo médico')
        if re.search(r'CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Diagnóstico médico')
        
        # Palavras-chave para BPC Idoso (sem prioridade)
        if re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Idoso')
        
        # Palavras-chave gerais
        if re.search(r'renda|per capita|1/4|salário mínimo', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Renda familiar')
        if re.search(r'miserabilidade|vulnerabilidade|hipossuficiência', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Miserabilidade')
        if re.search(r'depressão|epilepsia|diabetes|autismo|TEA', conteudo_decisao, re.IGNORECASE):
            encontradas = re.findall(r'depressão|epilepsia|diabetes|autismo|TEA', conteudo_decisao, re.IGNORECASE)
            palavras_chave.extend([p.capitalize() for p in encontradas])
        
        info['palavras_chave'] = list(set(palavras_chave))  # Remove duplicatas
        
        return info
    
    def gerar_sumario_executivo_final(self, info: Dict[str, str], numero_decisao: int) -> str:
        """Gera o sumário executivo final"""
        sumario = f"""### 📋 SUMÁRIO EXECUTIVO - DECISÃO {numero_decisao}

- **Relator(a):** {info['relator']}
- **Tribunal:** {info['tribunal']}
- **Recorrente:** {info['recorrente']}
- **Recorrido(a):** {info['recorrido']}
- **Tipo de Benefício:** {info['tipo_beneficio']}
- **Data do Pedido Administrativo:** {info['data_pedido']}
- **Resultado do Recurso:** {info['resultado_recurso']}
- **Decisão Final:** {info['decisao_final']}
- **Palavras-chave:** {', '.join(info['palavras_chave']) if info['palavras_chave'] else 'Não identificadas'}

---
"""
        return sumario
    
    def corrigir_fragmento_final(self, caminho_fragmento: Path) -> bool:
        """Corrige a classificação de um fragmento com critério final"""
        print(f"🔧 Corrigindo classificação FINAL: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide por decisões
        partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes_decisao) <= 1:
            print(f"⚠️  Nenhuma decisão encontrada em {caminho_fragmento.name}")
            return False
        
        novo_conteudo = []
        novo_conteudo.append(partes_decisao[0])  # Cabeçalho do fragmento
        
        # Processa cada decisão
        for i in range(1, len(partes_decisao), 2):
            if i + 1 < len(partes_decisao):
                cabecalho_decisao = partes_decisao[i]  # "## DECISÃO X"
                conteudo_decisao = partes_decisao[i + 1]  # Conteúdo da decisão
                
                # Extrai informações da decisão com classificação final
                info = self.extrair_informacoes_decisao_final(conteudo_decisao)
                
                # Gera sumário executivo final
                numero_decisao = re.search(r'DECISÃO (\d+)', cabecalho_decisao).group(1)
                sumario = self.gerar_sumario_executivo_final(info, numero_decisao)
                
                # Adiciona ao novo conteúdo
                novo_conteudo.append(cabecalho_decisao)
                novo_conteudo.append(sumario)
                novo_conteudo.append(conteudo_decisao)
        
        # Salva o fragmento corrigido
        with open(caminho_fragmento, 'w', encoding='utf-8') as f:
            f.write(''.join(novo_conteudo))
        
        print(f"✅ {caminho_fragmento.name} corrigido com sucesso")
        return True
    
    def corrigir_todos_fragmentos_final(self):
        """Corrige a classificação de todos os fragmentos com critério final"""
        print("🔧 Iniciando correção FINAL da classificação em todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        fragmentos_corrigidos = 0
        for fragmento in fragmentos:
            if self.corrigir_fragmento_final(fragmento):
                fragmentos_corrigidos += 1
        
        print(f"✅ Correção FINAL concluída! {fragmentos_corrigidos} fragmentos corrigidos")
        
        # Gera relatório de correção final
        self.gerar_relatorio_correcao_final()
    
    def gerar_relatorio_correcao_final(self):
        """Gera um relatório da correção final realizada"""
        print("📊 Gerando relatório de correção FINAL...")
        
        estatisticas = {
            'total': 0,
            'providos': 0,
            'improvidos': 0,
            'nao_identificados': 0
        }
        
        # Lista todos os fragmentos
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        for fragmento in fragmentos:
            with open(fragmento, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Conta decisões por resultado
            resultados = re.findall(r'Resultado do Recurso:\*\* (.*?)\n', conteudo)
            
            for resultado in resultados:
                estatisticas['total'] += 1
                if resultado == 'Provido':
                    estatisticas['providos'] += 1
                elif resultado == 'Improvido':
                    estatisticas['improvidos'] += 1
                else:
                    estatisticas['nao_identificados'] += 1
        
        # Salva relatório
        relatorio = f"""# 📊 RELATÓRIO DE CORREÇÃO FINAL DA CLASSIFICAÇÃO

## 🎯 RESUMO DA CORREÇÃO FINAL

**Data da correção:** {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M:%S')}

### 📈 ESTATÍSTICAS APÓS CORREÇÃO FINAL

- **Total de decisões:** {estatisticas['total']}
- **Decisões Providas:** {estatisticas['providos']} ({(estatisticas['providos']/estatisticas['total']*100) if estatisticas['total'] > 0 else 0:.1f}%)
- **Decisões Improvidas:** {estatisticas['improvidos']} ({(estatisticas['improvidos']/estatisticas['total']*100) if estatisticas['total'] > 0 else 0:.1f}%)
- **Não identificadas:** {estatisticas['nao_identificados']} ({(estatisticas['nao_identificados']/estatisticas['total']*100) if estatisticas['total'] > 0 else 0:.1f}%)

## 🔧 MELHORIAS FINAIS IMPLEMENTADAS

### 🎯 SISTEMA DE PRIORIDADES:

**PRIORIDADE 1 (MÁXIMA): Padrões específicos de IMPROVIDO**
- `NEGAR PROVIMENTO`
- `IMPROVIDO AO RECURSO`
- `IMPROVIDO À APELAÇÃO`
- `APELAÇÃO IMPROVIDA`
- `RECURSO IMPROVIDO`
- `NEGAR PROVIMENTO AOS EMBARGOS`

**PRIORIDADE 2: Padrões específicos de PROVIDO**
- `PROVIDO AO RECURSO`
- `PROVIDO À APELAÇÃO`
- `APELAÇÃO PROVIDA`
- `RECURSO PROVIDO`
- `PROVIDO AOS EMBARGOS`

**PRIORIDADE 3: Padrões gerais de PROVIDO**
- `PROCEDENTE`
- `FAVORÁVEL`
- `CONCEDIDO`
- `DEFERIDO`
- `ACOLHIDO`

**PRIORIDADE 4: Padrões gerais de IMPROVIDO**
- `IMPROCEDENTE`
- `DESFAVORÁVEL`
- `NEGADO`
- `INDEFERIDO`
- `REJEITADO`

## 📝 OBSERVAÇÕES FINAIS

- ✅ Sistema de prioridades implementado para evitar conflitos
- ✅ "NEGAR PROVIMENTO" tem prioridade máxima sobre qualquer "PROVIDO"
- ✅ Padrões específicos têm prioridade sobre padrões gerais
- ✅ Melhor precisão na identificação do resultado final das decisões
- ✅ Correção de falsos positivos identificados anteriormente
"""
        
        with open(self.pasta_fragmentos / "RELATORIO_CORRECAO_FINAL.md", 'w', encoding='utf-8') as f:
            f.write(relatorio)
        
        print("✅ Relatório de correção FINAL salvo em: RELATORIO_CORRECAO_FINAL.md")

def main():
    corretor = CorretorClassificacaoFinal()
    corretor.corrigir_todos_fragmentos_final()
    print("\n🎉 Correção FINAL da classificação finalizada!")

if __name__ == "__main__":
    main() 