#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de Estatísticas - Análise de Decisões INSS
Script para gerar estatísticas e insights dos resultados da análise
"""

import json
from collections import Counter
from datetime import datetime

class GeradorEstatisticas:
    def __init__(self, arquivo_resultados):
        with open(arquivo_resultados, 'r', encoding='utf-8') as f:
            self.resultados = json.load(f)
    
    def gerar_estatisticas_gerais(self):
        """Gera estatísticas gerais dos resultados"""
        total_decisoes = len(self.resultados)
        
        # Contadores
        tribunais = Counter([r['tribunal'] for r in self.resultados])
        tipos_beneficio = Counter([r['tipo_beneficio'] for r in self.resultados])
        resultados_recurso = Counter([r['resultado_recurso'] for r in self.resultados])
        decisoes_finais = Counter([r['decisao_final'] for r in self.resultados])
        
        # Patologias
        todas_patologias = []
        for r in self.resultados:
            todas_patologias.extend(r['patologias_identificadas'])
        patologias_counter = Counter(todas_patologias)
        
        # Tempos de duração
        tempos_validos = []
        for r in self.resultados:
            if r['tempo_duracao'] != "Tempo não calculável" and "dias" in r['tempo_duracao']:
                try:
                    dias = int(r['tempo_duracao'].split()[0])
                    if dias >= 0:  # Filtrar valores negativos
                        tempos_validos.append(dias)
                except:
                    continue
        
        estatisticas = {
            "total_decisoes": total_decisoes,
            "tribunais": dict(tribunais),
            "tipos_beneficio": dict(tipos_beneficio),
            "resultados_recurso": dict(resultados_recurso),
            "decisoes_finais": dict(decisoes_finais),
            "patologias_mais_comuns": dict(patologias_counter.most_common(20)),
            "tempo_medio_duracao": sum(tempos_validos) / len(tempos_validos) if tempos_validos else 0,
            "tempo_min_duracao": min(tempos_validos) if tempos_validos else 0,
            "tempo_max_duracao": max(tempos_validos) if tempos_validos else 0,
            "decisoes_com_tempo_valido": len(tempos_validos)
        }
        
        return estatisticas
    
    def gerar_relatorio_estatisticas(self, arquivo_saida):
        """Gera relatório completo de estatísticas"""
        stats = self.gerar_estatisticas_gerais()
        
        with open(arquivo_saida, 'w', encoding='utf-8') as f:
            f.write("# Relatório de Estatísticas - Análise de Decisões INSS\n\n")
            
            f.write(f"## Resumo Geral\n")
            f.write(f"- **Total de Decisões Analisadas:** {stats['total_decisoes']}\n")
            f.write(f"- **Decisões com Tempo Válido:** {stats['decisoes_com_tempo_valido']}\n")
            f.write(f"- **Tempo Médio de Duração:** {stats['tempo_medio_duracao']:.1f} dias\n")
            f.write(f"- **Tempo Mínimo:** {stats['tempo_min_duracao']} dias\n")
            f.write(f"- **Tempo Máximo:** {stats['tempo_max_duracao']} dias\n\n")
            
            f.write(f"## Distribuição por Tribunal\n")
            for tribunal, count in stats['tribunais'].items():
                percentual = (count / stats['total_decisoes']) * 100
                f.write(f"- **{tribunal}:** {count} decisões ({percentual:.1f}%)\n")
            f.write("\n")
            
            f.write(f"## Distribuição por Tipo de Benefício\n")
            for tipo, count in stats['tipos_beneficio'].items():
                percentual = (count / stats['total_decisoes']) * 100
                f.write(f"- **{tipo}:** {count} decisões ({percentual:.1f}%)\n")
            f.write("\n")
            
            f.write(f"## Resultados dos Recursos\n")
            for resultado, count in stats['resultados_recurso'].items():
                percentual = (count / stats['total_decisoes']) * 100
                f.write(f"- **{resultado}:** {count} decisões ({percentual:.1f}%)\n")
            f.write("\n")
            
            f.write(f"## Decisões Finais\n")
            for decisao, count in stats['decisoes_finais'].items():
                percentual = (count / stats['total_decisoes']) * 100
                f.write(f"- **{decisao}:** {count} decisões ({percentual:.1f}%)\n")
            f.write("\n")
            
            f.write(f"## Patologias Mais Comuns\n")
            for patologia, count in stats['patologias_mais_comuns'].items():
                f.write(f"- **{patologia}:** {count} ocorrências\n")
            f.write("\n")
            
            f.write(f"## Análise Detalhada por Decisão\n")
            f.write(f"| Arquivo | Tribunal | Tipo | Resultado | Decisão | Tempo (dias) |\n")
            f.write(f"|---------|----------|------|-----------|---------|--------------|\n")
            
            for resultado in self.resultados:
                tempo = resultado['tempo_duracao']
                if tempo != "Tempo não calculável" and "dias" in tempo:
                    try:
                        dias = int(tempo.split()[0])
                        tempo_str = str(dias)
                    except:
                        tempo_str = "N/A"
                else:
                    tempo_str = "N/A"
                
                f.write(f"| {resultado['arquivo']} | {resultado['tribunal']} | {resultado['tipo_beneficio']} | {resultado['resultado_recurso']} | {resultado['decisao_final']} | {tempo_str} |\n")
    
    def gerar_analise_patologias(self, arquivo_saida):
        """Gera análise detalhada das patologias"""
        # Coletar todas as patologias
        patologias_por_decisao = {}
        for resultado in self.resultados:
            arquivo = resultado['arquivo']
            patologias = resultado['patologias_identificadas']
            if patologias != ["Patologia não especificada"]:
                patologias_por_decisao[arquivo] = patologias
        
        with open(arquivo_saida, 'w', encoding='utf-8') as f:
            f.write("# Análise Detalhada de Patologias\n\n")
            f.write(f"Total de decisões com patologias identificadas: {len(patologias_por_decisao)}\n\n")
            
            for arquivo, patologias in patologias_por_decisao.items():
                f.write(f"## {arquivo}\n")
                f.write(f"**Patologias:** {', '.join(patologias)}\n\n")
    
    def gerar_analise_tribunais(self, arquivo_saida):
        """Gera análise detalhada por tribunal"""
        tribunais = {}
        for resultado in self.resultados:
            tribunal = resultado['tribunal']
            if tribunal not in tribunais:
                tribunais[tribunal] = {
                    'total': 0,
                    'providos': 0,
                    'improvidos': 0,
                    'concedidos': 0,
                    'negados': 0,
                    'bpc_deficiente': 0,
                    'bpc_idoso': 0
                }
            
            tribunais[tribunal]['total'] += 1
            
            if resultado['resultado_recurso'] == 'Provido':
                tribunais[tribunal]['providos'] += 1
            elif resultado['resultado_recurso'] == 'Improvido':
                tribunais[tribunal]['improvidos'] += 1
            
            if resultado['decisao_final'] == 'Benefício Concedido':
                tribunais[tribunal]['concedidos'] += 1
            elif resultado['decisao_final'] == 'Benefício Negado':
                tribunais[tribunal]['negados'] += 1
            
            if resultado['tipo_beneficio'] == 'BPC Deficiente':
                tribunais[tribunal]['bpc_deficiente'] += 1
            elif resultado['tipo_beneficio'] == 'BPC Idoso':
                tribunais[tribunal]['bpc_idoso'] += 1
        
        with open(arquivo_saida, 'w', encoding='utf-8') as f:
            f.write("# Análise por Tribunal\n\n")
            
            for tribunal, stats in tribunais.items():
                f.write(f"## {tribunal}\n")
                f.write(f"- **Total de Decisões:** {stats['total']}\n")
                f.write(f"- **Recursos Providos:** {stats['providos']} ({stats['providos']/stats['total']*100:.1f}%)\n")
                f.write(f"- **Recursos Improvidos:** {stats['improvidos']} ({stats['improvidos']/stats['total']*100:.1f}%)\n")
                f.write(f"- **Benefícios Concedidos:** {stats['concedidos']} ({stats['concedidos']/stats['total']*100:.1f}%)\n")
                f.write(f"- **Benefícios Negados:** {stats['negados']} ({stats['negados']/stats['total']*100:.1f}%)\n")
                f.write(f"- **BPC Deficiente:** {stats['bpc_deficiente']} ({stats['bpc_deficiente']/stats['total']*100:.1f}%)\n")
                f.write(f"- **BPC Idoso:** {stats['bpc_idoso']} ({stats['bpc_idoso']/stats['total']*100:.1f}%)\n\n")

def main():
    # Configurar arquivos
    arquivo_resultados = "legal/Analises decisoes INSS/resultados_analise_v2.json"
    
    # Criar gerador de estatísticas
    gerador = GeradorEstatisticas(arquivo_resultados)
    
    # Gerar relatórios
    gerador.gerar_relatorio_estatisticas("legal/Analises decisoes INSS/estatisticas_gerais.md")
    gerador.gerar_analise_patologias("legal/Analises decisoes INSS/analise_patologias.md")
    gerador.gerar_analise_tribunais("legal/Analises decisoes INSS/analise_tribunais.md")
    
    print("Relatórios de estatísticas gerados:")
    print("- estatisticas_gerais.md")
    print("- analise_patologias.md")
    print("- analise_tribunais.md")

if __name__ == "__main__":
    main() 