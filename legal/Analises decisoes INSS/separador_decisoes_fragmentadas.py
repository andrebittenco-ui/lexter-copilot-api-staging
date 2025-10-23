#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Separador de Decisões Fragmentadas
Script para identificar, separar e adicionar sumários executivos às decisões
"""

import re
import os
from pathlib import Path
from datetime import datetime

class SeparadorDecisoesFragmentadas:
    def __init__(self, diretorio_decisoes):
        self.diretorio_decisoes = Path(diretorio_decisoes)
        self.decisoes_separadas = []
        
    def extrair_tribunal(self, texto):
        """Extrai o tribunal de julgamento"""
        padroes_tribunal = [
            r'Tribunal Regional Federal da (\d+ª?) Região',
            r'TRF-(\d+)',
            r'Justiça Federal.*?(\d+ª?) Região',
            r'Seção Judiciária de ([^/\n]+)',
        ]
        
        for padrao in padroes_tribunal:
            try:
                match = re.search(padrao, texto, re.IGNORECASE)
                if match:
                    if 'TRF' in padrao:
                        return f"TRF-{match.group(1)}"
                    elif 'Seção Judiciária' in padrao:
                        return f"Justiça Federal - {match.group(1)}"
                    else:
                        return f"TRF-{match.group(1)}"
            except:
                continue
        
        return "Tribunal não identificado"
    
    def extrair_recorrente(self, texto):
        """Extrai o nome do recorrente"""
        padroes_recorrente = [
            r'PARTE AUTORA:\s*([^,\n/]+)',
            r'RECORRENTE:\s*([^,\n/]+)',
            r'APELANTE:\s*([^,\n/]+)',
            r'REPRESENTANTE:\s*([^,\n/]+)',
        ]
        
        for padrao in padroes_recorrente:
            try:
                match = re.search(padrao, texto, re.IGNORECASE)
                if match:
                    return match.group(1).strip()
            except:
                continue
        
        return "Recorrente não identificado"
    
    def extrair_recorrido(self, texto):
        """Extrai o nome do recorrido"""
        padroes_recorrido = [
            r'PARTE RE:\s*([^,\n/]+)',
            r'RECORRIDO:\s*([^,\n/]+)',
            r'APELADO:\s*([^,\n/]+)',
        ]
        
        for padrao in padroes_recorrido:
            try:
                match = re.search(padrao, texto, re.IGNORECASE)
                if match:
                    return match.group(1).strip()
            except:
                continue
        
        # Verificar se há menção ao INSS
        if 'INSS' in texto.upper() or 'INSTITUTO NACIONAL DO SEGURO SOCIAL' in texto.upper():
            return "INSS"
        
        return "INSS"
    
    def identificar_tipo_beneficio(self, texto):
        """Identifica se é BPC Deficiente ou BPC Idoso"""
        texto_lower = texto.lower()
        
        if any(termo in texto_lower for termo in ['deficiente', 'deficiência', 'portador de deficiência', 'pessoa com deficiência', 'síndrome de down']):
            return "BPC Deficiente"
        elif any(termo in texto_lower for termo in ['idoso', 'maior de 65 anos', 'idade igual ou superior a 65 anos']):
            return "BPC Idoso"
        else:
            return "Tipo não identificado"
    
    def extrair_patologias(self, texto):
        """Extrai as patologias identificadas"""
        patologias_comuns = [
            'diabetes', 'hipertensão', 'cardiopatia', 'problemas cardíacos',
            'artrite', 'artrose', 'problemas articulares', 'osteoporose',
            'depressão', 'ansiedade', 'transtornos mentais', 'esquizofrenia',
            'paralisia', 'hemiplegia', 'tetraplegia', 'paraplegia',
            'cegueira', 'surdez', 'problemas visuais', 'problemas auditivos',
            'câncer', 'tumor', 'neoplasia', 'maligno',
            'acidente vascular cerebral', 'avc', 'derrame',
            'infarto', 'problemas respiratórios', 'dpoc',
            'alzheimer', 'demência', 'parkinson',
            'amputação', 'membro amputado',
            'esclerose múltipla', 'esclerose lateral amiotrófica',
            'síndrome de down', 'síndrome de asperger',
            'autismo', 'transtorno do espectro autista',
            'epilepsia', 'convulsões',
            'hérnia de disco', 'problemas na coluna', 'lombalgia',
            'fibromialgia', 'lúpus', 'artrite reumatoide'
        ]
        
        patologias_encontradas = []
        texto_lower = texto.lower()
        
        for patologia in patologias_comuns:
            if patologia in texto_lower:
                patologias_encontradas.append(patologia.title())
        
        return patologias_encontradas if patologias_encontradas else ["Patologia não especificada"]
    
    def extrair_data_pedido(self, texto):
        """Extrai a data do pedido ou ano do processo"""
        # Padrões para encontrar datas
        padroes_data = [
            r'(\d{4})\.(\d{2})\.(\d{2})',  # YYYY.MM.DD
            r'(\d{2})/(\d{2})/(\d{4})',    # DD/MM/YYYY
            r'(\d{2})\.(\d{2})\.(\d{4})',  # DD.MM.YYYY
        ]
        
        for padrao in padroes_data:
            try:
                matches = re.findall(padrao, texto)
                if matches:
                    if len(matches[0]) == 3:  # Data completa
                        return f"{matches[0][2]}-{matches[0][1]}-{matches[0][0]}"
            except:
                continue
        
        # Se não encontrar data específica, tenta extrair ano do número do processo
        padroes_ano = [
            r'(\d{4})\.(\d{2})\.(\d{2})',
            r'ano.*?(\d{4})',
            r'processo.*?(\d{4})',
        ]
        
        for padrao in padroes_ano:
            try:
                match = re.search(padrao, texto)
                if match:
                    if len(match.groups()) == 3:
                        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
                    else:
                        return f"{match.group(1)}-01-01"
            except:
                continue
        
        return "Data não identificada"
    
    def identificar_resultado_recurso(self, texto):
        """Identifica se o recurso foi provido ou improvido"""
        texto_lower = texto.lower()
        
        if any(termo in texto_lower for termo in ['prover', 'provido', 'dar provimento', 'acolher', 'dar parcial provimento']):
            return "Provido"
        elif any(termo in texto_lower for termo in ['negar provimento', 'improvido', 'não provimento', 'desprovido']):
            return "Improvido"
        else:
            return "Resultado não identificado"
    
    def identificar_decisao_final(self, texto):
        """Identifica se o benefício foi concedido ou negado"""
        texto_lower = texto.lower()
        
        if any(termo in texto_lower for termo in ['conceder', 'concedido', 'procedente', 'benefício concedido']):
            return "Benefício Concedido"
        elif any(termo in texto_lower for termo in ['negar', 'negado', 'improcedente', 'benefício negado']):
            return "Benefício Negado"
        else:
            return "Decisão não identificada"
    
    def extrair_data_publicacao(self, texto):
        """Extrai a data de publicação da decisão"""
        padroes_data = [
            r'Data de Publicação:\s*(\d{2})/(\d{2})/(\d{4})',
            r'julgado em\s*(\d{2})/(\d{2})/(\d{4})',
            r'(\d{2})/(\d{2})/(\d{4})',
        ]
        
        for padrao in padroes_data:
            try:
                match = re.search(padrao, texto)
                if match:
                    return f"{match.group(3)}-{match.group(2)}-{match.group(1)}"
            except:
                continue
        
        return "Data não identificada"
    
    def calcular_tempo_duracao(self, data_pedido, data_publicacao):
        """Calcula o tempo de duração entre distribuição e publicação"""
        try:
            if data_pedido == "Data não identificada" or data_publicacao == "Data não identificada":
                return "Tempo não calculável"
            
            # Converter strings para datetime
            if isinstance(data_pedido, str) and data_pedido != "Data não identificada":
                data_pedido = datetime.strptime(data_pedido, "%Y-%m-%d")
            if isinstance(data_publicacao, str) and data_publicacao != "Data não identificada":
                data_publicacao = datetime.strptime(data_publicacao, "%Y-%m-%d")
            
            diferenca = data_publicacao - data_pedido
            return f"{diferenca.days} dias"
        except:
            return "Tempo não calculável"
    
    def extrair_numero_processo(self, texto):
        """Extrai o número do processo"""
        padroes = [
            r'RECURSO CÍVEL Nº ([\d\.\-]+)',
            r'APELAÇÃO CÍVEL Nº ([\d\.\-]+)',
            r'REMESSA NECESSÁRIA CÍVEL Nº ([\d\.\-]+)',
        ]
        
        for padrao in padroes:
            try:
                match = re.search(padrao, texto, re.IGNORECASE)
                if match:
                    return match.group(1)
            except:
                continue
        
        return "Número não identificado"
    
    def analisar_decisao(self, texto):
        """Analisa uma decisão e extrai informações"""
        tribunal = self.extrair_tribunal(texto)
        recorrente = self.extrair_recorrente(texto)
        recorrido = self.extrair_recorrido(texto)
        tipo_beneficio = self.identificar_tipo_beneficio(texto)
        patologias = self.extrair_patologias(texto)
        data_pedido = self.extrair_data_pedido(texto)
        resultado_recurso = self.identificar_resultado_recurso(texto)
        decisao_final = self.identificar_decisao_final(texto)
        data_publicacao = self.extrair_data_publicacao(texto)
        tempo_duracao = self.calcular_tempo_duracao(data_pedido, data_publicacao)
        numero_processo = self.extrair_numero_processo(texto)
        
        return {
            "tribunal": tribunal,
            "recorrente": recorrente,
            "recorrido": recorrido,
            "tipo_beneficio": tipo_beneficio,
            "patologias_identificadas": patologias,
            "data_pedido": data_pedido,
            "resultado_recurso": resultado_recurso,
            "decisao_final": decisao_final,
            "data_publicacao": data_publicacao,
            "tempo_duracao": tempo_duracao,
            "numero_processo": numero_processo
        }
    
    def gerar_sumario_executivo(self, resultado):
        """Gera o sumário executivo no formato solicitado"""
        sumario = f"""## SUMÁRIO EXECUTIVO

- **Tribunal:** {resultado['tribunal']}
- **Recorrente:** {resultado['recorrente']}
- **Recorrido(a):** {resultado['recorrido']}
- **Tipo de Benefício:** {resultado['tipo_beneficio']}
- **Patologias Identificadas:** {', '.join(resultado['patologias_identificadas'])}
- **Data do Pedido:** {resultado['data_pedido']}
- **Resultado do Recurso:** {resultado['resultado_recurso']}
- **Decisão Final:** {resultado['decisao_final']}
- **Tempo de duração:** {resultado['tempo_duracao']}

---
"""
        return sumario
    
    def separar_decisoes_fragmentadas(self, arquivo):
        """Separa decisões fragmentadas em um arquivo"""
        try:
            with open(arquivo, 'r', encoding='utf-8') as f:
                texto = f.read()
            
            # Dividir o texto em partes baseado em padrões de decisão
            partes = re.split(r'(?=RECURSO CÍVEL Nº|APELAÇÃO CÍVEL Nº|REMESSA NECESSÁRIA CÍVEL Nº)', texto)
            
            decisoes_separadas = []
            
            for i, parte in enumerate(partes):
                if parte.strip():
                    # Analisar a decisão
                    resultado = self.analisar_decisao(parte)
                    
                    # Gerar sumário executivo
                    sumario = self.gerar_sumario_executivo(resultado)
                    
                    # Criar decisão completa com sumário
                    decisao_completa = sumario + parte
                    
                    decisoes_separadas.append({
                        'numero_processo': resultado['numero_processo'],
                        'conteudo': decisao_completa,
                        'resultado': resultado
                    })
            
            return decisoes_separadas
            
        except Exception as e:
            print(f"Erro ao processar {arquivo}: {e}")
            return []
    
    def processar_todas_decisoes(self):
        """Processa todas as decisões no diretório"""
        arquivos_decisoes = list(self.diretorio_decisoes.glob("decisao_*.md"))
        
        print(f"Processando {len(arquivos_decisoes)} arquivos de decisões...")
        
        for arquivo in arquivos_decisoes:
            print(f"Processando {arquivo.name}...")
            decisoes_separadas = self.separar_decisoes_fragmentadas(arquivo)
            
            if len(decisoes_separadas) > 1:
                print(f"  ⚠️  {arquivo.name} contém {len(decisoes_separadas)} decisões fragmentadas")
                
                # Criar arquivos separados para cada decisão
                for j, decisao in enumerate(decisoes_separadas):
                    numero_processo = decisao['numero_processo'].replace('/', '_').replace('.', '_')
                    nome_arquivo = f"{arquivo.stem}_decisao_{j+1}_{numero_processo}.md"
                    
                    with open(self.diretorio_decisoes / nome_arquivo, 'w', encoding='utf-8') as f:
                        f.write(decisao['conteudo'])
                    
                    print(f"    ✅ Criado: {nome_arquivo}")
            
            # Também atualizar o arquivo original com sumário
            decisoes_separadas = self.separar_decisoes_fragmentadas(arquivo)
            if decisoes_separadas:
                # Se há múltiplas decisões, usar a primeira (ou a mais completa)
                decisao_principal = decisoes_separadas[0]['conteudo']
                
                with open(arquivo, 'w', encoding='utf-8') as f:
                    f.write(decisao_principal)
                
                print(f"  ✅ {arquivo.name} atualizado com sumário executivo")
        
        print("Processamento concluído!")

def main():
    # Configurar caminhos
    diretorio_decisoes = "legal/Analises decisoes INSS/decisoes_consolidadas"
    
    # Criar separador
    separador = SeparadorDecisoesFragmentadas(diretorio_decisoes)
    
    # Processar todas as decisões
    print("Iniciando separação de decisões fragmentadas...")
    separador.processar_todas_decisoes()
    
    print("Separação concluída!")

if __name__ == "__main__":
    main() 