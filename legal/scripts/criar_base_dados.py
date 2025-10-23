#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para criação manual de base de dados para análise jurídica
Facilita o processo de copy/paste e estruturação de dados
"""

import json
import csv
import os
import datetime
from pathlib import Path
from typing import Dict, List, Any

class CriadorBaseDados:
    def __init__(self, base_path: str = "legal/base_dados"):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
    def criar_estrutura_pastas(self):
        """Cria a estrutura de pastas recomendada"""
        pastas = [
            "peticoes/casos_bpc",
            "peticoes/casos_aposentadoria", 
            "peticoes/casos_outros",
            "claims/claims_analisadas",
            "claims/extracoes_brutas",
            "analises/relatorios",
            "analises/estatisticas", 
            "analises/insights",
            "templates"
        ]
        
        for pasta in pastas:
            (self.base_path / pasta).mkdir(parents=True, exist_ok=True)
            print(f"✓ Pasta criada: {pasta}")
    
    def criar_template_peticao(self, id_caso: str) -> Dict[str, Any]:
        """Cria template JSON para uma petição"""
        return {
            "id_caso": id_caso,
            "tipo_beneficio": "",
            "data_criacao": datetime.date.today().isoformat(),
            "status": "em_analise",
            "requerente": {
                "nome": "",
                "idade": None,
                "cpf": "",
                "deficiencia": {
                    "tipo": "",
                    "cids": [],
                    "tempo_duracao": ""
                }
            },
            "situacao_socioeconomica": {
                "renda_per_capita": None,
                "composicao_familiar": None,
                "gastos_medicos": None
            },
            "secoes": {
                "dos_fatos": "",
                "do_direito": "",
                "dos_pedidos": ""
            },
            "documentos": [],
            "tags": []
        }
    
    def criar_template_claim(self, claim_id: str) -> Dict[str, Any]:
        """Cria template JSON para uma claim"""
        return {
            "claim_id": claim_id,
            "tipo_caso": "",
            "estagio": "",
            "status": "em_andamento",
            "dados_gerais": {
                "data_criacao": datetime.datetime.now().isoformat(),
                "ultima_atividade": "",
                "total_mensagens": 0
            },
            "comportamento": {
                "severity_score": None,
                "mensagens_consecutivas": 0,
                "padroes_problematicos": []
            },
            "conversa": {
                "mensagens": []
            },
            "analise": {
                "nivel_inconveniencia": "",
                "tempo_resposta_medio": "",
                "satisfacao_cliente": None
            }
        }
    
    def salvar_peticao(self, dados: Dict[str, Any], pasta_caso: str = None):
        """Salva dados de petição em JSON e cria arquivos de texto"""
        id_caso = dados["id_caso"]
        
        if pasta_caso is None:
            pasta_caso = f"caso_{id_caso}"
        
        pasta = self.base_path / "peticoes" / "casos_bpc" / pasta_caso
        pasta.mkdir(parents=True, exist_ok=True)
        
        # Salvar JSON principal
        json_file = pasta / "dados_gerais.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)
        
        # Salvar seções em arquivos separados
        for secao, texto in dados["secoes"].items():
            if texto:
                txt_file = pasta / f"{secao}.txt"
                with open(txt_file, 'w', encoding='utf-8') as f:
                    f.write(texto)
        
        # Criar pasta para documentos
        docs_pasta = pasta / "documentos"
        docs_pasta.mkdir(exist_ok=True)
        
        print(f"✓ Petição salva: {pasta}")
        return pasta
    
    def salvar_claim(self, dados: Dict[str, Any]):
        """Salva dados de claim em JSON"""
        claim_id = dados["claim_id"]
        
        pasta = self.base_path / "claims" / "claims_analisadas"
        pasta.mkdir(parents=True, exist_ok=True)
        
        json_file = pasta / f"claim_{claim_id}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Claim salva: {json_file}")
        return json_file
    
    def criar_csv_analise(self, dados_list: List[Dict[str, Any]], nome_arquivo: str):
        """Cria arquivo CSV para análise estatística"""
        if not dados_list:
            print("⚠️ Lista de dados vazia")
            return
        
        pasta = self.base_path / "analises" / "estatisticas"
        pasta.mkdir(parents=True, exist_ok=True)
        
        csv_file = pasta / f"{nome_arquivo}.csv"
        
        # Extrair headers do primeiro item
        headers = list(dados_list[0].keys())
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            writer.writerows(dados_list)
        
        print(f"✓ CSV criado: {csv_file}")
        return csv_file
    
    def adicionar_mensagem_claim(self, claim_id: str, timestamp: str, tipo: str, conteudo: str):
        """Adiciona uma mensagem à conversa de uma claim"""
        json_file = self.base_path / "claims" / "claims_analisadas" / f"claim_{claim_id}.json"
        
        if not json_file.exists():
            print(f"❌ Claim {claim_id} não encontrada")
            return
        
        with open(json_file, 'r', encoding='utf-8') as f:
            dados = json.load(f)
        
        mensagem = {
            "timestamp": timestamp,
            "tipo": tipo,
            "conteudo": conteudo
        }
        
        dados["conversa"]["mensagens"].append(mensagem)
        dados["dados_gerais"]["total_mensagens"] = len(dados["conversa"]["mensagens"])
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(dados, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Mensagem adicionada à claim {claim_id}")
    
    def validar_dados(self, dados: Dict[str, Any], tipo: str) -> bool:
        """Valida estrutura dos dados"""
        try:
            if tipo == "peticao":
                campos_obrigatorios = ["id_caso", "tipo_beneficio", "requerente"]
            elif tipo == "claim":
                campos_obrigatorios = ["claim_id", "tipo_caso", "estagio"]
            else:
                print(f"❌ Tipo desconhecido: {tipo}")
                return False
            
            for campo in campos_obrigatorios:
                if campo not in dados:
                    print(f"❌ Campo obrigatório ausente: {campo}")
                    return False
            
            print(f"✓ Dados válidos para {tipo}")
            return True
            
        except Exception as e:
            print(f"❌ Erro na validação: {e}")
            return False
    
    def gerar_relatorio_estatistico(self):
        """Gera relatório estatístico da base de dados"""
        pasta = self.base_path / "analises" / "relatorios"
        pasta.mkdir(parents=True, exist_ok=True)
        
        # Contar petições
        peticoes_pasta = self.base_path / "peticoes" / "casos_bpc"
        num_peticoes = len([f for f in peticoes_pasta.iterdir() if f.is_dir()]) if peticoes_pasta.exists() else 0
        
        # Contar claims
        claims_pasta = self.base_path / "claims" / "claims_analisadas"
        num_claims = len([f for f in claims_pasta.glob("*.json")]) if claims_pasta.exists() else 0
        
        relatorio = {
            "data_geracao": datetime.datetime.now().isoformat(),
            "estatisticas": {
                "total_peticoes": num_peticoes,
                "total_claims": num_claims,
                "peticoes_por_tipo": {},
                "claims_por_estagio": {}
            }
        }
        
        # Analisar tipos de petições
        if peticoes_pasta.exists():
            for caso_pasta in peticoes_pasta.iterdir():
                if caso_pasta.is_dir():
                    json_file = caso_pasta / "dados_gerais.json"
                    if json_file.exists():
                        with open(json_file, 'r', encoding='utf-8') as f:
                            dados = json.load(f)
                            tipo = dados.get("tipo_beneficio", "não_informado")
                            relatorio["estatisticas"]["peticoes_por_tipo"][tipo] = \
                                relatorio["estatisticas"]["peticoes_por_tipo"].get(tipo, 0) + 1
        
        # Analisar estágios das claims
        if claims_pasta.exists():
            for json_file in claims_pasta.glob("*.json"):
                with open(json_file, 'r', encoding='utf-8') as f:
                    dados = json.load(f)
                    estagio = dados.get("estagio", "não_informado")
                    relatorio["estatisticas"]["claims_por_estagio"][estagio] = \
                        relatorio["estatisticas"]["claims_por_estagio"].get(estagio, 0) + 1
        
        # Salvar relatório
        relatorio_file = pasta / f"relatorio_{datetime.date.today().isoformat()}.json"
        with open(relatorio_file, 'w', encoding='utf-8') as f:
            json.dump(relatorio, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Relatório gerado: {relatorio_file}")
        return relatorio

def main():
    """Função principal com exemplos de uso"""
    print("🔧 CRIADOR DE BASE DE DADOS JURÍDICA")
    print("=" * 50)
    
    # Inicializar criador
    criador = CriadorBaseDados()
    
    # Criar estrutura de pastas
    print("\n📁 Criando estrutura de pastas...")
    criador.criar_estrutura_pastas()
    
    # Exemplo: Criar petição
    print("\n📄 Exemplo: Criando petição...")
    template_peticao = criador.criar_template_peticao("CASE_001")
    
    # Preencher dados (simulação de copy/paste)
    template_peticao["tipo_beneficio"] = "BPC"
    template_peticao["requerente"]["nome"] = "João Silva"
    template_peticao["requerente"]["idade"] = 45
    template_peticao["requerente"]["deficiencia"]["tipo"] = "psicossocial"
    template_peticao["requerente"]["deficiencia"]["cids"] = ["F19.2", "F19.3"]
    template_peticao["secoes"]["dos_fatos"] = "O AUTOR, João Silva, hoje com 45 anos..."
    
    if criador.validar_dados(template_peticao, "peticao"):
        criador.salvar_peticao(template_peticao)
    
    # Exemplo: Criar claim
    print("\n💬 Exemplo: Criando claim...")
    template_claim = criador.criar_template_claim("683702297ba30efd6c450039")
    
    template_claim["tipo_caso"] = "BPC"
    template_claim["estagio"] = "analise_documentos"
    template_claim["comportamento"]["severity_score"] = 7.5
    
    if criador.validar_dados(template_claim, "claim"):
        criador.salvar_claim(template_claim)
    
    # Exemplo: Adicionar mensagem à claim
    print("\n💬 Exemplo: Adicionando mensagem...")
    criador.adicionar_mensagem_claim(
        "683702297ba30efd6c450039",
        "2024-01-15T10:30:00Z",
        "cliente",
        "Preciso de ajuda com meu benefício"
    )
    
    # Gerar relatório
    print("\n📊 Gerando relatório estatístico...")
    criador.gerar_relatorio_estatistico()
    
    print("\n✅ Base de dados criada com sucesso!")
    print("\n📋 PRÓXIMOS PASSOS:")
    print("1. Use os templates gerados como base")
    print("2. Copie e cole dados reais nos arquivos JSON")
    print("3. Execute este script para validar e salvar")
    print("4. Use os CSVs gerados para análises estatísticas")

if __name__ == "__main__":
    main() 