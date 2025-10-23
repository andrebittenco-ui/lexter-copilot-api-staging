#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para adicionar sumário executivo em arquivos de acórdãos.
Analisa cada arquivo e insere um sumário antes do inteiro teor.
Remove sumários existentes para evitar duplicatas.
"""

import os
import re
from datetime import datetime
from pathlib import Path

def extrair_tribunal(texto):
    """Extrai o tribunal de julgamento"""
    # Padrões melhorados para identificar tribunais
    padroes = [
        r'TRIBUNAL REGIONAL FEDERAL DA (\d+)ª REGIÃO',
        r'JUSTIÇA FEDERAL.*?SEÇÃO JUDICIÁRIA DE ([A-Z\s]+)',
        r'TRIBUNAL DE JUSTIÇA DO ESTADO DE ([A-Z\s]+)',
        r'TRIBUNAL FEDERAL DA (\d+)ª REGIÃO'
    ]
    
    for padrao in padroes:
        match = re.search(padrao, texto, re.IGNORECASE)
        if match:
            if 'FEDERAL' in padrao and 'SEÇÃO JUDICIÁRIA' in padrao:
                return "TRF4"  # Justiça Federal é TRF4
            elif 'FEDERAL' in padrao:
                return f"TRF{match.group(1)}"
            else:
                return f"TJ{match.group(1).strip()}"
    
    return "TRF4"  # Padrão para Justiça Federal

def extrair_tipo_beneficio(texto):
    """Extrai o tipo de benefício - prioriza BPC Deficiência"""
    texto_lower = texto.lower()
    
    # Priorizar BPC Deficiência (conforme solicitado)
    if any(palavra in texto_lower for palavra in ['deficiência', 'deficiente', 'incapacidade', 'impedimento', 'cid', 'autismo', 'síndrome']):
        return "BPC Deficiência"
    elif any(palavra in texto_lower for palavra in ['idoso', 'idade avançada', '65 anos', 'sessenta e cinco']):
        return "BPC Idoso"
    else:
        return "BPC Deficiência"  # Padrão para BPC Deficiência

def extrair_patologias(texto):
    """Extrai patologias identificadas no requerente de forma limpa"""
    patologias = []
    
    # Padrões específicos para doenças (evitar textos longos)
    padroes_patologias = [
        r'CID\s+([A-Z]\d{2}\.\d+)',
        r'(?:diagnóstico|diagnosticada)\s+([^,\.]+?)(?:,|\.|;)',
        r'(?:portador de)\s+([^,\.]+?)(?:,|\.|;)',
        r'(?:apresenta)\s+([^,\.]+?)(?:,|\.|;)',
        r'(?:retardo mental|hipercinesia|movimentos estereotipados)',
        r'(?:esclerose múltipla|paralisia cerebral|síndrome de down)',
        r'(?:diabetes|hipertensão|cardiopatia|insuficiência renal)',
        r'(?:depressão|ansiedade|transtorno bipolar|esquizofrenia)',
        r'(?:amputação|paraplegia|tetraplegia|hemiplegia)',
        r'(?:cegueira|surdez|deficiência visual|deficiência auditiva)',
        r'(?:autismo|asperger|transtorno do espectro autista)',
        r'(?:alzheimer|demência|parkinson)',
        r'(?:câncer|tumor|neoplasia)',
        r'(?:artrite|artrose|osteoporose)',
        r'(?:asma|bronquite|enfisema)',
        r'(?:epilepsia|convulsão)',
        r'(?:esclerose lateral amiotrófica|ELA)',
        r'(?:fibromialgia|lúpus|esclerose sistêmica)'
    ]
    
    for padrao in padroes_patologias:
        matches = re.findall(padrao, texto, re.IGNORECASE)
        for match in matches:
            if match and len(match.strip()) > 2:
                patologia = match.strip()
                # Limpar e simplificar a patologia
                patologia = re.sub(r'\s+', ' ', patologia)  # Remove espaços extras
                patologia = patologia.strip()
                
                # Filtrar textos muito longos (mais de 50 caracteres)
                if patologia not in patologias and len(patologia) > 2 and len(patologia) < 50:
                    # Verificar se não é texto genérico ou pronome
                    palavras_proibidas = ['requisitos', 'reconhecimento', 'exercício', 'mandamus', 'todos os', 'ela', 'ele', 'eles', 'elas', 'dele', 'dela', 'deles', 'delas']
                    if not any(palavra in patologia.lower() for palavra in palavras_proibidas):
                        # Normalizar para evitar duplicatas (ex: ELA e ela)
                        patologia_normalizada = patologia.lower()
                        if not any(patologia_normalizada in p.lower() for p in patologias):
                            # Verificar se não é apenas um pronome ou palavra muito comum
                            if patologia.lower() not in ['ela', 'ele', 'eles', 'elas', 'dele', 'dela', 'deles', 'delas', 'seu', 'sua', 'seus', 'suas']:
                                patologias.append(patologia)
    
    return patologias if patologias else ["Não identificada"]

def extrair_data_pedido(texto):
    """Extrai a data do pedido inicial"""
    # Padrões para data de distribuição
    padroes_data = [
        r'DER\s*\((\d{2}/\d{2}/\d{4})\)',
        r'data\s+de\s+distribuição[:\s]*(\d{2}/\d{2}/\d{4})',
        r'requerimento\s+administrativo[:\s]*(\d{2}/\d{2}/\d{4})',
        r'pedido\s+inicial[:\s]*(\d{2}/\d{2}/\d{4})'
    ]
    
    for padrao in padroes_data:
        match = re.search(padrao, texto, re.IGNORECASE)
        if match:
            return match.group(1)
    
    # Se não encontrar data específica, extrair ano do processo
    match_ano = re.search(r'(\d{4})\.\d+\.\d+\.\d+', texto)
    if match_ano:
        return f"Ano {match_ano.group(1)}"
    
    return "Não identificada"

def extrair_resultado_recurso(texto):
    """Extrai o resultado do recurso"""
    texto_lower = texto.lower()
    
    if any(palavra in texto_lower for palavra in ['provido', 'dar provimento', 'acolher']):
        return "Provido"
    elif any(palavra in texto_lower for palavra in ['improvido', 'negar provimento', 'desprovido']):
        return "Improvido"
    else:
        return "Não identificado"

def extrair_decisao_final(texto):
    """Extrai a decisão final sobre o benefício baseado no resultado do recurso"""
    resultado_recurso = extrair_resultado_recurso(texto)
    
    # Lógica corrigida:
    # Se o recurso foi PROVIDO (acolhido), significa que o tribunal mudou a decisão
    # Se o recurso foi IMPROVIDO (não acolhido), significa que o tribunal manteve a decisão original
    
    # Precisamos verificar se o recurso foi interposto pelo autor ou pelo INSS
    texto_lower = texto.lower()
    
    # Verificar quem interpôs o recurso
    if any(palavra in texto_lower for palavra in ['recurso interposto pela parte autora', 'recurso da parte autora', 'recurso do autor']):
        # Recurso do autor
        if resultado_recurso == "Provido":
            return "Concedido"  # Tribunal acolheu o recurso do autor
        elif resultado_recurso == "Improvido":
            return "Negado"  # Tribunal não acolheu o recurso do autor
    elif any(palavra in texto_lower for palavra in ['recurso interposto pelo inss', 'recurso do inss', 'recurso da autarquia']):
        # Recurso do INSS
        if resultado_recurso == "Provido":
            return "Negado"  # Tribunal acolheu o recurso do INSS
        elif resultado_recurso == "Improvido":
            return "Concedido"  # Tribunal não acolheu o recurso do INSS
    else:
        # Se não conseguir identificar quem interpôs, usar lógica padrão
        if resultado_recurso == "Provido":
            return "Concedido"
        elif resultado_recurso == "Improvido":
            return "Negado"
    
    return "Não identificado"

def calcular_tempo_duracao(data_pedido, data_decisao):
    """Calcula o tempo de duração entre pedido e decisão"""
    try:
        if "Ano" in data_pedido:
            ano_pedido = int(data_pedido.split()[1])
            ano_decisao = datetime.now().year
            return f"{ano_decisao - ano_pedido} anos"
        
        # Tentar converter datas
        formato_data = "%d/%m/%Y"
        data_pedido_obj = datetime.strptime(data_pedido, formato_data)
        data_decisao_obj = datetime.strptime(data_decisao, formato_data)
        
        diferenca = data_decisao_obj - data_pedido_obj
        dias = diferenca.days
        
        if dias < 30:
            return f"{dias} dias"
        elif dias < 365:
            meses = dias // 30
            return f"{meses} meses"
        else:
            anos = dias // 365
            return f"{anos} anos"
            
    except:
        return "Não calculado"

def extrair_data_decisao(texto):
    """Extrai a data da decisão"""
    # Padrões para data da decisão
    padroes_data = [
        r'(\d{2}/\d{2}/\d{4})[^/]*Documento eletrônico',
        r'Data e Hora: (\d{1,2}/\d{1,2}/\d{4})',
        r'julgado em (\d{1,2}/\d{1,2}/\d{4})'
    ]
    
    for padrao in padroes_data:
        match = re.search(padrao, texto)
        if match:
            return match.group(1)
    
    return "Não identificada"

def criar_sumario_executivo(texto):
    """Cria o sumário executivo baseado no conteúdo do texto"""
    
    tribunal = extrair_tribunal(texto)
    tipo_beneficio = extrair_tipo_beneficio(texto)
    patologias = extrair_patologias(texto)
    data_pedido = extrair_data_pedido(texto)
    resultado_recurso = extrair_resultado_recurso(texto)
    decisao_final = extrair_decisao_final(texto)
    data_decisao = extrair_data_decisao(texto)
    tempo_duracao = calcular_tempo_duracao(data_pedido, data_decisao)
    
    # Criar o sumário
    sumario = f"""# SUMÁRIO EXECUTIVO

- **Tribunal:** {tribunal}
- **Tipo de Benefício:** {tipo_beneficio}
- **Patologias Identificadas:** {', '.join(patologias)}
- **Data do Pedido:** {data_pedido}
- **Resultado do Recurso:** {resultado_recurso}
- **Decisão Final:** {decisao_final}
- **Tempo de Duração:** {tempo_duracao}

---

"""
    
    return sumario

def remover_sumarios_existentes(conteudo):
    """Remove sumários executivos existentes do conteúdo"""
    # Padrão para remover sumários executivos existentes
    padrao_sumario = r'# SUMÁRIO EXECUTIVO\s*\n\s*\n(?:- \*\*[^*]+\*\*: [^\n]*\n)*\s*\n---\s*\n\s*'
    
    # Remover todos os sumários encontrados
    conteudo_limpo = re.sub(padrao_sumario, '', conteudo, flags=re.MULTILINE)
    
    # Se ainda houver sumários, usar um método mais agressivo
    if '# SUMÁRIO EXECUTIVO' in conteudo_limpo:
        # Encontrar onde começa o conteúdo real (após todos os sumários)
        linhas = conteudo_limpo.split('\n')
        inicio_conteudo = 0
        
        for i, linha in enumerate(linhas):
            if linha.strip().startswith('## ') and 'Poder Judiciário' in linha:
                inicio_conteudo = i
                break
        
        # Pegar apenas o conteúdo real
        conteudo_limpo = '\n'.join(linhas[inicio_conteudo:])
    
    return conteudo_limpo

def processar_arquivo(caminho_arquivo):
    """Processa um arquivo individual adicionando o sumário"""
    
    # Ler o arquivo
    with open(caminho_arquivo, 'r', encoding='utf-8') as f:
        conteudo = f.read()
    
    # Remover sumários existentes
    conteudo_limpo = remover_sumarios_existentes(conteudo)
    
    # Criar sumário executivo
    sumario = criar_sumario_executivo(conteudo_limpo)
    
    # Adicionar sumário no início do arquivo
    novo_conteudo = sumario + conteudo_limpo
    
    # Salvar arquivo atualizado
    with open(caminho_arquivo, 'w', encoding='utf-8') as f:
        f.write(novo_conteudo)
    
    return True

def main():
    """Função principal"""
    
    pasta_fragmentos = "fragmentos_por_barras"
    
    if not os.path.exists(pasta_fragmentos):
        print(f"❌ Pasta '{pasta_fragmentos}' não encontrada!")
        return
    
    # Listar todos os arquivos .md na pasta
    arquivos = [f for f in os.listdir(pasta_fragmentos) if f.endswith('.md')]
    arquivos.sort()  # Ordenar para processar em ordem
    
    if not arquivos:
        print(f"❌ Nenhum arquivo .md encontrado em '{pasta_fragmentos}'!")
        return
    
    print(f"🔧 Corrigindo Sumários Executivos")
    print("=" * 50)
    print(f"📁 Pasta: {pasta_fragmentos}")
    print(f"📄 Arquivos a processar: {len(arquivos)}")
    print("-" * 50)
    
    # Processar cada arquivo
    for i, arquivo in enumerate(arquivos, 1):
        caminho_completo = os.path.join(pasta_fragmentos, arquivo)
        
        try:
            processar_arquivo(caminho_completo)
            print(f"✅ {arquivo}")
        except Exception as e:
            print(f"❌ {arquivo} - Erro: {str(e)}")
    
    print(f"\n✅ Processamento concluído!")
    print(f"📊 Total de arquivos processados: {len(arquivos)}")

if __name__ == "__main__":
    main() 