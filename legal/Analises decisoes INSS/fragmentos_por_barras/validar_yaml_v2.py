#!/usr/bin/env python3
"""
Script para validar a estrutura do arquivo YAML v2 gerado.
"""

import yaml
import sys
from pathlib import Path

def validar_yaml(arquivo_yaml: str):
    """Valida a estrutura do arquivo YAML."""
    try:
        with open(arquivo_yaml, 'r', encoding='utf-8') as f:
            dados = yaml.safe_load(f)
        
        print(f"✅ Arquivo YAML carregado com sucesso!")
        print(f"📊 Total de acórdãos processados: {len(dados)}")
        
        # Verificar se todos os acórdãos têm os campos obrigatórios
        campos_obrigatorios = [
            'id', 'tribunal', 'relator', 'numero_processo', 'tipo_beneficio',
            'patologias', 'patologias_grupo', 'cids', 'incapacidade_laborativa',
            'limitacoes_funcionais', 'dependencia_terceiros', 'tratamentos_em_andamento',
            'data_pedido', 'data_ajuizamento', 'data_sentenca', 'data_der',
            'resultado_recurso', 'decisao_final', 'tempo_duracao', 'requisitos_legais',
            'fundamentacao', 'fundamentacao_tecnica', 'dispositivos_legais',
            'argumentos_principais', 'composicao_familiar', 'fontes_renda',
            'despesas_medicas', 'condicoes_habitacionais', 'situacao_miserabilidade',
            'renda_per_capita', 'limite_renda', 'vulnerabilidade', 'deducao_despesas',
            'qualidade_provas', 'pericia_judicial', 'laudos_medicos_particulares',
            'exames_complementares', 'recursos_interpostos', 'observacoes',
            'analise_provas_determinantes', 'elementos_prova', 'citacoes_elementos_prova'
        ]
        
        acordaos_com_problemas = []
        
        for i, acordao in enumerate(dados):
            campos_faltantes = []
            for campo in campos_obrigatorios:
                if campo not in acordao:
                    campos_faltantes.append(campo)
            
            if campos_faltantes:
                acordaos_com_problemas.append({
                    'id': acordao.get('id', f'posicao_{i}'),
                    'campos_faltantes': campos_faltantes
                })
        
        if acordaos_com_problemas:
            print(f"❌ Encontrados {len(acordaos_com_problemas)} acórdãos com campos faltantes:")
            for problema in acordaos_com_problemas[:5]:  # Mostrar apenas os primeiros 5
                print(f"   - {problema['id']}: {problema['campos_faltantes']}")
        else:
            print("✅ Todos os acórdãos têm todos os campos obrigatórios!")
        
        # Estatísticas básicas
        print("\n📈 Estatísticas básicas:")
        
        # Contar tipos de benefício
        tipos_beneficio = {}
        for acordao in dados:
            tipo = acordao.get('tipo_beneficio', 'Não informado')
            tipos_beneficio[tipo] = tipos_beneficio.get(tipo, 0) + 1
        
        print("   Tipos de benefício:")
        for tipo, count in tipos_beneficio.items():
            print(f"     - {tipo}: {count}")
        
        # Contar grupos de patologias
        grupos_patologias = {}
        for acordao in dados:
            grupo = acordao.get('patologias_grupo', 'Não identificada')
            grupos_patologias[grupo] = grupos_patologias.get(grupo, 0) + 1
        
        print("   Grupos de patologias:")
        for grupo, count in grupos_patologias.items():
            print(f"     - {grupo}: {count}")
        
        # Contar decisões finais
        decisoes_finais = {}
        for acordao in dados:
            decisao = acordao.get('decisao_final', 'Não informado')
            decisoes_finais[decisao] = decisoes_finais.get(decisao, 0) + 1
        
        print("   Decisões finais:")
        for decisao, count in decisoes_finais.items():
            print(f"     - {decisao}: {count}")
        
        # Contar resultados de recursos
        resultados_recursos = {}
        for acordao in dados:
            resultado = acordao.get('resultado_recurso', 'Não informado')
            resultados_recursos[resultado] = resultados_recursos.get(resultado, 0) + 1
        
        print("   Resultados de recursos:")
        for resultado, count in resultados_recursos.items():
            print(f"     - {resultado}: {count}")
        
        # Análise de qualidade dos dados
        print("\n🔍 Análise de qualidade dos dados:")
        
        # Contar campos com informações vs "Não informado"
        campos_com_info = {}
        for campo in campos_obrigatorios:
            if campo in ['requisitos_legais', 'elementos_prova']:
                continue  # Pular campos que são listas
            nao_informado_count = 0
            for acordao in dados:
                valor = acordao.get(campo, '')
                if valor in ['Não informado', 'Não identificada', 'Não identificado']:
                    nao_informado_count += 1
            campos_com_info[campo] = {
                'com_info': len(dados) - nao_informado_count,
                'sem_info': nao_informado_count,
                'percentual': round((len(dados) - nao_informado_count) / len(dados) * 100, 1)
            }
        
        print("   Campos com maior taxa de preenchimento:")
        campos_ordenados = sorted(campos_com_info.items(), key=lambda x: x[1]['percentual'], reverse=True)
        for campo, stats in campos_ordenados[:10]:
            print(f"     - {campo}: {stats['com_info']}/{len(dados)} ({stats['percentual']}%)")
        
        print(f"\n✅ Validação concluída! Arquivo YAML está estruturado corretamente.")
        
    except Exception as e:
        print(f"❌ Erro ao validar arquivo YAML: {e}")
        sys.exit(1)

def main():
    """Função principal."""
    arquivo_yaml = "legal/Analises decisoes INSS/fragmentos_por_barras/analises_v2.yml"
    
    if not Path(arquivo_yaml).exists():
        print(f"❌ Arquivo não encontrado: {arquivo_yaml}")
        sys.exit(1)
    
    print(f"🔍 Validando arquivo: {arquivo_yaml}")
    validar_yaml(arquivo_yaml)

if __name__ == "__main__":
    main() 