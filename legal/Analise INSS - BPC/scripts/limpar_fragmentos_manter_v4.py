#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Limpeza de Fragmentos - Manter Apenas V4
VERSÃO FINAL - Remove versões antigas e mantém apenas V4
"""

import os
import glob
import shutil
from typing import List, Dict

class LimpezaFragmentosV4:
    def __init__(self, diretorio_fragmentos):
        self.diretorio_fragmentos = diretorio_fragmentos
        
    def obter_arquivos_por_base(self) -> Dict[str, List[str]]:
        """Agrupa arquivos por nome base"""
        
        arquivos = glob.glob(os.path.join(self.diretorio_fragmentos, "*.md"))
        arquivos_por_base = {}
        
        for arquivo in arquivos:
            nome_arquivo = os.path.basename(arquivo)
            
            # Extrair nome base (sem versões)
            if '_CORRIGIDO_' in nome_arquivo:
                nome_base = nome_arquivo.split('_CORRIGIDO_')[0]
            elif '_ESTRUTURADO_' in nome_arquivo:
                nome_base = nome_arquivo.split('_ESTRUTURADO_')[0]
            else:
                nome_base = nome_arquivo.replace('.md', '')
            
            if nome_base not in arquivos_por_base:
                arquivos_por_base[nome_base] = []
            arquivos_por_base[nome_base].append(arquivo)
        
        return arquivos_por_base
    
    def identificar_versao_final(self, arquivos: List[str]) -> str:
        """Identifica a versão final (V4) entre os arquivos"""
        
        # Prioridade: V4 > V3 > V7 > outros
        versao_v4 = None
        versao_v3 = None
        versao_v7 = None
        outras_versoes = []
        
        for arquivo in arquivos:
            nome_arquivo = os.path.basename(arquivo)
            
            if '_ESTRUTURADO_V4.md' in nome_arquivo:
                versao_v4 = arquivo
            elif '_ESTRUTURADO_V3.md' in nome_arquivo:
                versao_v3 = arquivo
            elif '_CORRIGIDO_V7.md' in nome_arquivo and '_CORRIGIDO_V8' not in nome_arquivo:
                versao_v7 = arquivo
            else:
                outras_versoes.append(arquivo)
        
        # Retornar a versão mais atualizada
        if versao_v4:
            return versao_v4
        elif versao_v3:
            return versao_v3
        elif versao_v7:
            return versao_v7
        elif outras_versoes:
            return outras_versoes[0]  # Primeira versão encontrada
        else:
            return None
    
    def limpar_fragmentos(self):
        """Remove versões antigas e mantém apenas a versão final"""
        
        print("🧹 Iniciando limpeza de fragmentos...")
        
        # Obter arquivos agrupados por base
        arquivos_por_base = self.obter_arquivos_por_base()
        
        print(f"📁 Encontrados {len(arquivos_por_base)} grupos de arquivos")
        
        arquivos_mantidos = []
        arquivos_removidos = []
        
        for nome_base, arquivos in arquivos_por_base.items():
            print(f"\n🔍 Processando: {nome_base}")
            print(f"   Arquivos encontrados: {len(arquivos)}")
            
            # Identificar versão final
            versao_final = self.identificar_versao_final(arquivos)
            
            if versao_final:
                print(f"   ✅ Versão final: {os.path.basename(versao_final)}")
                arquivos_mantidos.append(versao_final)
                
                # Remover outras versões
                for arquivo in arquivos:
                    if arquivo != versao_final:
                        try:
                            os.remove(arquivo)
                            print(f"   🗑️  Removido: {os.path.basename(arquivo)}")
                            arquivos_removidos.append(arquivo)
                        except Exception as e:
                            print(f"   ❌ Erro ao remover {os.path.basename(arquivo)}: {e}")
            else:
                print(f"   ⚠️  Nenhuma versão válida encontrada para {nome_base}")
        
        # Criar backup das versões removidas
        if arquivos_removidos:
            self.criar_backup_versoes_removidas(arquivos_removidos)
        
        # Relatório final
        self.gerar_relatorio_limpeza(arquivos_mantidos, arquivos_removidos)
    
    def criar_backup_versoes_removidas(self, arquivos_removidos: List[str]):
        """Cria backup das versões removidas"""
        
        diretorio_backup = os.path.join(self.diretorio_fragmentos, "backup_versoes_antigas")
        
        if not os.path.exists(diretorio_backup):
            os.makedirs(diretorio_backup)
        
        print(f"\n💾 Criando backup em: {diretorio_backup}")
        
        for arquivo in arquivos_removidos:
            try:
                nome_arquivo = os.path.basename(arquivo)
                arquivo_backup = os.path.join(diretorio_backup, nome_arquivo)
                shutil.copy2(arquivo, arquivo_backup)
                print(f"   💾 Backup: {nome_arquivo}")
            except Exception as e:
                print(f"   ❌ Erro no backup de {nome_arquivo}: {e}")
    
    def gerar_relatorio_limpeza(self, arquivos_mantidos: List[str], arquivos_removidos: List[str]):
        """Gera relatório da limpeza"""
        
        print(f"\n📊 RELATÓRIO DE LIMPEZA")
        print(f"=" * 50)
        print(f"📁 Arquivos mantidos: {len(arquivos_mantidos)}")
        print(f"🗑️  Arquivos removidos: {len(arquivos_removidos)}")
        print(f"💾 Backup criado: {'Sim' if arquivos_removidos else 'Não'}")
        
        print(f"\n✅ ARQUIVOS MANTIDOS:")
        for arquivo in arquivos_mantidos:
            print(f"   - {os.path.basename(arquivo)}")
        
        if arquivos_removidos:
            print(f"\n🗑️  ARQUIVOS REMOVIDOS:")
            for arquivo in arquivos_removidos:
                print(f"   - {os.path.basename(arquivo)}")
        
        print(f"\n🎉 Limpeza concluída com sucesso!")
        print(f"📁 Pasta limpa: {self.diretorio_fragmentos}")

def main():
    """Função principal"""
    
    diretorio_fragmentos = "legal/Analise INSS - BPC/fragmentos"
    
    if not os.path.exists(diretorio_fragmentos):
        print(f"Diretório não encontrado: {diretorio_fragmentos}")
        return
    
    print("🧹 Iniciando limpeza de fragmentos - Manter apenas V4...")
    
    limpeza = LimpezaFragmentosV4(diretorio_fragmentos)
    limpeza.limpar_fragmentos()

if __name__ == "__main__":
    main() 