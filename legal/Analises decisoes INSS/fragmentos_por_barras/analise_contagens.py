#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para analisar o arquivo analises.yml e gerar contagens por categorias
"""

import yaml
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
import os

def carregar_analises(arquivo_yml):
    """Carrega o arquivo YAML com as análises"""
    try:
        with open(arquivo_yml, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)
            if data is None:
                print(f"Arquivo {arquivo_yml} está vazio ou não contém dados válidos")
                print("Por favor, adicione dados ao arquivo analises.yml para gerar o relatório")
                return None
            return data
    except FileNotFoundError:
        print(f"Arquivo {arquivo_yml} não encontrado")
        print("Por favor, crie o arquivo analises.yml com os dados das análises")
        return None
    except yaml.YAMLError as e:
        print(f"Erro ao parsear arquivo YAML: {e}")
        print("Verifique se o arquivo analises.yml está no formato YAML correto")
        return None
    except Exception as e:
        print(f"Erro ao carregar arquivo YAML: {e}")
        return None

def verificar_arquivo_yml(arquivo_yml):
    """Verifica se o arquivo YAML existe e tem conteúdo"""
    if not os.path.exists(arquivo_yml):
        print(f"❌ Arquivo {arquivo_yml} não encontrado")
        print("📝 Crie o arquivo analises.yml com os dados das análises no formato YAML")
        print("💡 Consulte o arquivo exemplo_analises.yml para ver o formato esperado")
        return False
    
    # Verifica se o arquivo está vazio
    if os.path.getsize(arquivo_yml) == 0:
        print(f"⚠️  Arquivo {arquivo_yml} está vazio")
        print("📝 Adicione dados ao arquivo analises.yml para gerar o relatório")
        print("💡 Consulte o arquivo exemplo_analises.yml para ver o formato esperado")
        return False
    
    return True

def limpar_texto(texto):
    """Limpa e normaliza texto para análise"""
    if not texto or not isinstance(texto, str):
        return ""
    return texto.strip()

def processar_lista_string(texto, separador=','):
    """Processa texto que pode ser lista ou string separada por vírgulas"""
    if not texto:
        return []
    
    if isinstance(texto, list):
        return [item.strip() for item in texto if item and item.strip()]
    
    if isinstance(texto, str):
        # Remove parênteses e outros caracteres especiais que podem interferir
        texto_limpo = re.sub(r'[()]', '', texto)
        return [item.strip() for item in texto_limpo.split(separador) if item.strip()]
    
    return []

def analisar_categorias(analises):
    """Analisa as categorias e gera contagens"""
    if not analises:
        print("Nenhuma análise encontrada para processar")
        return {}
    
    resultados = {}
    
    # Contagem por tribunal
    tribunais = [item.get('tribunal', 'Não informado') for item in analises]
    resultados['tribunais'] = dict(Counter(tribunais))
    
    # Contagem por relator
    relatores = [item.get('relator', 'Não informado') for item in analises]
    resultados['relatores'] = dict(Counter(relatores))
    
    # Contagem por tipo de benefício
    tipos_beneficio = [item.get('tipo_beneficio', 'Não informado') for item in analises]
    resultados['tipos_beneficio'] = dict(Counter(tipos_beneficio))
    
    # Contagem por resultado do recurso
    resultados_recurso = [item.get('resultado_recurso', 'Não informado') for item in analises]
    resultados['resultados_recurso'] = dict(Counter(resultados_recurso))
    
    # Contagem por decisão final
    decisoes_finais = [item.get('decisao_final', 'Não informado') for item in analises]
    resultados['decisoes_finais'] = dict(Counter(decisoes_finais))
    
    # Contagem por vulnerabilidade
    vulnerabilidades = [item.get('vulnerabilidade', 'Não informado') for item in analises]
    resultados['vulnerabilidades'] = dict(Counter(vulnerabilidades))
    
    # Contagem por dedução de despesas
    deducoes = [item.get('deducao_despesas', 'Não informado') for item in analises]
    resultados['deducoes_despesas'] = dict(Counter(deducoes))
    
    # Contagem por tempo de duração
    tempos_duracao = [item.get('tempo_duracao', 'Não informado') for item in analises]
    resultados['tempos_duracao'] = dict(Counter(tempos_duracao))
    
    # Análise de requisitos legais
    requisitos_contador = Counter()
    for item in analises:
        requisitos = item.get('requisitos_legais', [])
        if isinstance(requisitos, list):
            for requisito in requisitos:
                if requisito and requisito.strip():
                    requisitos_contador[requisito.strip()] += 1
    resultados['requisitos_legais'] = dict(requisitos_contador)
    
    # Análise de elementos de prova
    elementos_contador = Counter()
    for item in analises:
        elementos = item.get('elementos_prova', [])
        if isinstance(elementos, list):
            for elemento in elementos:
                if elemento and elemento.strip():
                    elementos_contador[elemento.strip()] += 1
    resultados['elementos_prova'] = dict(elementos_contador)
    
    # Contagem por renda per capita
    rendas = [item.get('renda_per_capita', 'Não informado') for item in analises]
    resultados['rendas_per_capita'] = dict(Counter(rendas))
    
    # Contagem por limite de renda
    limites_renda = [item.get('limite_renda', 'Não informado') for item in analises]
    resultados['limites_renda'] = dict(Counter(limites_renda))
    
    # Contagem por grupo de patologias
    patologias_grupo = [item.get('patologias_grupo', 'Não informado') for item in analises]
    resultados['patologias_grupo'] = dict(Counter(patologias_grupo))
    
    # Análise de patologias específicas - MELHORADO
    patologias_contador = Counter()
    for item in analises:
        patologias = item.get('patologias', '')
        if patologias and patologias != 'Não identificada':
            patologias_lista = processar_lista_string(patologias)
            for patologia in patologias_lista:
                if patologia and patologia != 'Não identificada':
                    patologias_contador[patologia] += 1
    resultados['patologias_especificas'] = dict(patologias_contador)
    
    # Análise de CIDs - MELHORADO
    cids_contador = Counter()
    for item in analises:
        cids = item.get('cids', '')
        if cids and cids != 'Não informado':
            cids_lista = processar_lista_string(cids)
            for cid in cids_lista:
                if cid and cid != 'Não informado':
                    cids_contador[cid] += 1
    resultados['cids'] = dict(cids_contador)
    
    # Contagem por incapacidade laborativa
    incapacidades = [item.get('incapacidade_laborativa', 'Não informado') for item in analises]
    resultados['incapacidades_laborativas'] = dict(Counter(incapacidades))
    
    # Contagem por dependência de terceiros
    dependencias = [item.get('dependencia_terceiros', 'Não informado') for item in analises]
    resultados['dependencias_terceiros'] = dict(Counter(dependencias))
    
    # Contagem por qualidade das provas
    qualidades_provas = [item.get('qualidade_provas', 'Não informado') for item in analises]
    resultados['qualidades_provas'] = dict(Counter(qualidades_provas))
    
    # Contagem por pericia judicial
    pericias = [item.get('pericia_judicial', 'Não informado') for item in analises]
    resultados['pericias_judiciais'] = dict(Counter(pericias))
    
    # Contagem por laudos médicos particulares
    laudos_particulares = [item.get('laudos_medicos_particulares', 'Não informado') for item in analises]
    resultados['laudos_medicos_particulares'] = dict(Counter(laudos_particulares))
    
    # Contagem por dispositivos legais - MELHORADO
    dispositivos_contador = Counter()
    for item in analises:
        dispositivos = item.get('dispositivos_legais', '')
        if dispositivos and dispositivos != 'Não informado':
            dispositivos_lista = processar_lista_string(dispositivos)
            for dispositivo in dispositivos_lista:
                if dispositivo and dispositivo != 'Não informado':
                    dispositivos_contador[dispositivo] += 1
    resultados['dispositivos_legais'] = dict(dispositivos_contador)
    
    # Contagem por composição familiar
    composicoes = [item.get('composicao_familiar', 'Não informado') for item in analises]
    resultados['composicoes_familiares'] = dict(Counter(composicoes))
    
    # Contagem por fontes de renda
    fontes_renda = [item.get('fontes_renda', 'Não informado') for item in analises]
    resultados['fontes_renda'] = dict(Counter(fontes_renda))
    
    # Contagem por condições habitacionais
    condicoes_habitacionais = [item.get('condicoes_habitacionais', 'Não informado') for item in analises]
    resultados['condicoes_habitacionais'] = dict(Counter(condicoes_habitacionais))
    
    # Contagem por situação de miserabilidade
    situacoes_miserabilidade = [item.get('situacao_miserabilidade', 'Não informado') for item in analises]
    resultados['situacoes_miserabilidade'] = dict(Counter(situacoes_miserabilidade))
    
    # Contagem por recursos interpostos
    recursos = [item.get('recursos_interpostos', 'Não informado') for item in analises]
    resultados['recursos_interpostos'] = dict(Counter(recursos))
    
    # Análise de provas determinantes - MELHORADO
    provas_determinantes_contador = Counter()
    for item in analises:
        analise_provas = item.get('analise_provas_determinantes', '')
        if analise_provas and analise_provas != 'Não informado':
            analise_provas_lower = analise_provas.lower()
            # Tipos específicos de provas mencionados no texto
            tipos_provas = [
                'perícia médica judicial', 'perícia médica', 'laudo social', 'laudo socioeconômico', 
                'estudo social', 'documentação médica', 'atestados médicos', 'tomografia', 
                'exame clínico', 'laudos médicos', 'perícia socioeconômica', 'registro fotográfico', 
                'documentos de identidade', 'CadÚnico', 'exames médicos', 'documentos de renda',
                'comprovantes de renda', 'notas fiscais', 'constatação em moradia'
            ]
            for tipo_prova in tipos_provas:
                # Busca mais precisa usando word boundaries
                if re.search(r'\b' + re.escape(tipo_prova.lower()) + r'\b', analise_provas_lower):
                    provas_determinantes_contador[tipo_prova] += 1
    
    resultados['provas_determinantes'] = dict(provas_determinantes_contador)
    
    # Análise de fundamentação técnica - MELHORADO
    fundamentacoes_contador = Counter()
    for item in analises:
        fundamentacao = item.get('fundamentacao_tecnica', '')
        if fundamentacao and fundamentacao != 'Não informado':
            fundamentacao_lower = fundamentacao.lower()
            # Palavras-chave relacionadas à fundamentação técnica
            palavras_chave = [
                'incapacidade', 'permanente', 'temporária', 'total', 'parcial',
                'limitações', 'funcionais', 'déficit', 'comprometimento',
                'autonomia', 'dependência', 'terceiros', 'atividades', 'cotidianas'
            ]
            for palavra in palavras_chave:
                # Busca mais precisa usando word boundaries
                if re.search(r'\b' + re.escape(palavra.lower()) + r'\b', fundamentacao_lower):
                    fundamentacoes_contador[palavra] += 1
    
    resultados['fundamentacoes_tecnicas'] = dict(fundamentacoes_contador)
    
    return resultados

def gerar_relatorio(resultados, arquivo_saida):
    """Gera um relatório formatado e salva em arquivo"""
    relatorio = []
    relatorio.append("=" * 60)
    relatorio.append("RELATÓRIO DE ANÁLISE DE DECISÕES INSS")
    relatorio.append("=" * 60)
    relatorio.append(f"Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    relatorio.append("")
    
    for categoria, contagens in resultados.items():
        relatorio.append(f"\n{categoria.upper().replace('_', ' ')}:")
        relatorio.append("-" * len(categoria))
        
        # Ordena por quantidade (decrescente)
        itens_ordenados = sorted(contagens.items(), key=lambda x: x[1], reverse=True)
        
        for item, quantidade in itens_ordenados:
            relatorio.append(f"  {item}: {quantidade}")
    
    # Salva o relatório
    with open(arquivo_saida, 'w', encoding='utf-8') as file:
        file.write('\n'.join(relatorio))
    
    return '\n'.join(relatorio)

def salvar_json(resultados, arquivo_json):
    """Salva os resultados em formato JSON"""
    with open(arquivo_json, 'w', encoding='utf-8') as file:
        json.dump(resultados, file, ensure_ascii=False, indent=2)

def main():
    """Função principal"""
    # Caminhos dos arquivos
    arquivo_yml = 'analises.yml'
    arquivo_relatorio = 'resultados_contagens.txt'
    arquivo_json = 'resultados_contagens.json'
    
    print("🔍 Iniciando análise do arquivo YAML...")
    print(f"📁 Arquivo de entrada: {arquivo_yml}")
    
    # Verifica se o arquivo existe e tem conteúdo
    if not verificar_arquivo_yml(arquivo_yml):
        return
    
    # Carrega as análises
    analises = carregar_analises(arquivo_yml)
    if not analises:
        print("❌ Erro: Não foi possível carregar o arquivo YAML")
        return
    
    print(f"✅ Carregados {len(analises)} registros de análises")
    
    # Analisa as categorias
    resultados = analisar_categorias(analises)
    
    # Gera e salva o relatório
    relatorio = gerar_relatorio(resultados, arquivo_relatorio)
    print(f"📄 Relatório salvo em: {arquivo_relatorio}")
    
    # Salva também em JSON
    salvar_json(resultados, arquivo_json)
    print(f"📊 Resultados JSON salvos em: {arquivo_json}")
    
    # Exibe o relatório no console
    print("\n" + "=" * 60)
    print("RESUMO DA ANÁLISE:")
    print("=" * 60)
    print(f"Total de análises processadas: {len(analises)}")
    print(f"Tribunais encontrados: {len(resultados['tribunais'])}")
    print(f"Relatores encontrados: {len(resultados['relatores'])}")
    print(f"Tipos de benefício: {len(resultados['tipos_beneficio'])}")
    print(f"Resultados de recurso: {len(resultados['resultados_recurso'])}")
    print(f"Decisões finais: {len(resultados['decisoes_finais'])}")
    print(f"Patologias específicas únicas: {len(resultados['patologias_especificas'])}")
    print(f"CIDs únicos: {len(resultados['cids'])}")
    print(f"Requisitos legais únicos: {len(resultados['requisitos_legais'])}")
    print(f"Elementos de prova únicos: {len(resultados['elementos_prova'])}")
    print(f"Dispositivos legais únicos: {len(resultados['dispositivos_legais'])}")

if __name__ == "__main__":
    main() 