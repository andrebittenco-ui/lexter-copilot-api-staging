#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Renomeador de Fragmentos - Estrutura Final
VERSÃO FINAL - Renomeia para estrutura limpa
"""

import os
import re
import glob
from typing import List, Dict

class RenomeadorFragmentosFinal:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
    def obter_arquivos_v4(self) -> List[str]:
        """Obtém todos os arquivos V4 para renomeação"""
        
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, "*_ESTRUTURADO_V4.md"))
        return sorted(arquivos)
    
    def extrair_numero_fragmento(self, nome_arquivo: str) -> str:
        """Extrai o número do fragmento do nome do arquivo"""
        
        nome_base = os.path.basename(nome_arquivo)
        
        # Padrão: fragmento_XXX_decisoes_...
        match = re.search(r'fragmento_(\d+)_decisoes', nome_base)
        if match:
            return match.group(1)
        else:
            return "000"  # Fallback
    
    def gerar_nome_final(self, numero_fragmento: str) -> str:
        """Gera o nome final do arquivo"""
        
        return f"fragmento_{numero_fragmento}_decisoes.md"
    
    def renomear_arquivos(self):
        """Renomeia todos os arquivos V4 para estrutura final"""
        
        print("🔄 Iniciando renomeação de fragmentos...")
        
        arquivos_v4 = self.obter_arquivos_v4()
        
        print(f"📁 Encontrados {len(arquivos_v4)} arquivos V4 para renomear")
        
        renomeacoes_realizadas = []
        erros = []
        
        for arquivo in arquivos_v4:
            try:
                # Extrair número do fragmento
                numero_fragmento = self.extrair_numero_fragmento(arquivo)
                
                # Gerar nome final
                nome_final = self.gerar_nome_final(numero_fragmento)
                caminho_final = os.path.join(self.diretorio_fragmentos, nome_final)
                
                # Verificar se arquivo final já existe
                if os.path.exists(caminho_final):
                    print(f"   ⚠️  Arquivo já existe: {nome_final}")
                    continue
                
                # Renomear arquivo
                os.rename(arquivo, caminho_final)
                
                nome_original = os.path.basename(arquivo)
                renomeacoes_realizadas.append({
                    'original': nome_original,
                    'final': nome_final,
                    'numero': numero_fragmento
                })
                
                print(f"   ✅ Renomeado: {nome_original} → {nome_final}")
                
            except Exception as e:
                erros.append({
                    'arquivo': arquivo,
                    'erro': str(e)
                })
                print(f"   ❌ Erro ao renomear {os.path.basename(arquivo)}: {e}")
        
        # Relatório final
        self.gerar_relatorio_renomeacao(renomeacoes_realizadas, erros)
    
    def gerar_relatorio_renomeacao(self, renomeacoes: List[Dict], erros: List[Dict]):
        """Gera relatório da renomeação"""
        
        print(f"\n📊 RELATÓRIO DE RENOMEAÇÃO")
        print(f"=" * 50)
        print(f"✅ Arquivos renomeados: {len(renomeacoes)}")
        print(f"❌ Erros: {len(erros)}")
        
        if renomeacoes:
            print(f"\n✅ ARQUIVOS RENOMEADOS:")
            for renomeacao in renomeacoes:
                print(f"   - {renomeacao['original']} → {renomeacao['final']}")
        
        if erros:
            print(f"\n❌ ERROS:")
            for erro in erros:
                print(f"   - {os.path.basename(erro['arquivo'])}: {erro['erro']}")
        
        print(f"\n🎉 Renomeação concluída!")
        print(f"📁 Estrutura final: fragmento_NUMERO_decisoes.md")
    
    def verificar_estrutura_final(self):
        """Verifica a estrutura final dos arquivos"""
        
        print(f"\n🔍 VERIFICANDO ESTRUTURA FINAL...")
        
        arquivos_finais = glob.glob(os.path.join(self.diretorio_fragmentos, "fragmento_*_decisoes.md"))
        arquivos_finais = sorted(arquivos_finais)
        
        print(f"📁 Arquivos finais encontrados: {len(arquivos_finais)}")
        
        numeros_encontrados = []
        for arquivo in arquivos_finais:
            nome_arquivo = os.path.basename(arquivo)
            numero = self.extrair_numero_fragmento(arquivo)
            numeros_encontrados.append(numero)
            print(f"   - {nome_arquivo}")
        
        # Verificar sequência
        numeros_encontrados = [int(n) for n in numeros_encontrados if n.isdigit()]
        if numeros_encontrados:
            print(f"\n📊 SEQUÊNCIA DE FRAGMENTOS:")
            print(f"   Menor número: {min(numeros_encontrados)}")
            print(f"   Maior número: {max(numeros_encontrados)}")
            print(f"   Total: {len(numeros_encontrados)} fragmentos")
        
        print(f"\n✅ Estrutura final verificada com sucesso!")

def main():
    """Função principal"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    print("🔄 Iniciando renomeação de fragmentos para estrutura final...")
    
    renomeador = RenomeadorFragmentosFinal(diretorio_fragmentos)
    renomeador.renomear_arquivos()
    renomeador.verificar_estrutura_final()

if __name__ == "__main__":
    main() 