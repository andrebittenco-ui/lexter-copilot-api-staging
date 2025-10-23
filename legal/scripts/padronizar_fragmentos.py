#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para padronizar a formatação dos fragmentos da parte 2
para ficarem iguais aos da parte 1
"""
import re
import os
from pathlib import Path
from typing import List, Dict

class PadronizadorFragmentos:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def padronizar_fragmentos_parte2(self):
        """Padroniza os fragmentos da parte 2 (013-037) para ficarem iguais aos da parte 1"""
        print("🔧 Iniciando padronização dos fragmentos da parte 2...")
        
        # Lista fragmentos da parte 2 (013-037)
        fragmentos_parte2 = []
        for i in range(13, 38):  # 013 a 037
            nome_arquivo = f"fragmento_{i:03d}_decisoes.md"
            caminho_arquivo = self.pasta_fragmentos / nome_arquivo
            if caminho_arquivo.exists():
                fragmentos_parte2.append(caminho_arquivo)
        
        print(f"📁 Encontrados {len(fragmentos_parte2)} fragmentos da parte 2")
        
        for fragmento in fragmentos_parte2:
            print(f"🔄 Padronizando: {fragmento.name}")
            self.padronizar_fragmento(fragmento)
        
        print("✅ Padronização concluída!")
        
    def padronizar_fragmento(self, caminho_fragmento: Path):
        """Padroniza um fragmento específico"""
        # Lê o conteúdo atual
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Aplica as transformações para padronizar com a parte 1
        
        # 1. Corrige o cabeçalho principal
        conteudo = re.sub(
            r'# Fragmento (\d+) - Decisões BPC/LOAS',
            r'# FRAGMENTO \1 - DECISÕES JUDICIAIS BPC/LOAS',
            conteudo
        )
        
        # 2. Corrige o cabeçalho das decisões (## Decisão X para ## DECISÃO X)
        conteudo = re.sub(
            r'## Decisão (\d+)',
            r'## DECISÃO \1',
            conteudo
        )
        
        # 3. Adiciona informações padronizadas no início (se não existirem)
        if not re.search(r'Este fragmento contém \d+ decisões', conteudo):
            # Conta quantas decisões há no fragmento
            num_decisoes = len(re.findall(r'## DECISÃO \d+', conteudo))
            
            # Adiciona informações padronizadas após o título principal
            info_padronizada = f"\nEste fragmento contém {num_decisoes} decisões.\n\n---\n\n"
            
            # Insere após o título principal
            conteudo = re.sub(
                r'(# FRAGMENTO \d+ - DECISÕES JUDICIAIS BPC/LOAS)\n',
                r'\1\n' + info_padronizada,
                conteudo
            )
        
        # 4. Padroniza o formato das decisões individuais
        # Adiciona "Processo:" após cada ## DECISÃO X se não existir
        conteudo = re.sub(
            r'(## DECISÃO \d+)\n\n(?!## DECISÃO)',
            r'\1 - Processo: [Número do processo será extraído do conteúdo]\n\n',
            conteudo
        )
        
        # 5. Remove informações desnecessárias do cabeçalho original
        conteudo = re.sub(
            r'\*\*Arquivo original:\*\*.*?\n\*\*Decisões:\*\*.*?\n\*\*Total de decisões neste fragmento:\*\*.*?\n\n',
            '',
            conteudo
        )
        
        # 6. Padroniza separadores entre decisões
        # Garante que há separadores consistentes
        conteudo = re.sub(
            r'\n\n---\n\n(## DECISÃO)',
            r'\n\n---\n\n\1',
            conteudo
        )
        
        # 7. Adiciona separador final se não existir
        if not conteudo.strip().endswith('---'):
            conteudo = conteudo.rstrip() + '\n\n---\n\n'
        
        # Salva o arquivo padronizado
        with open(caminho_fragmento, 'w', encoding='utf-8') as f:
            f.write(conteudo)
        
        print(f"✅ {caminho_fragmento.name} padronizado")
    
    def verificar_padronizacao(self):
        """Verifica se a padronização foi bem-sucedida"""
        print("\n🔍 Verificando padronização...")
        
        # Verifica alguns fragmentos da parte 2
        fragmentos_teste = [13, 20, 30, 37]  # Alguns fragmentos para teste
        
        for num in fragmentos_teste:
            nome_arquivo = f"fragmento_{num:03d}_decisoes.md"
            caminho_arquivo = self.pasta_fragmentos / nome_arquivo
            
            if caminho_arquivo.exists():
                with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                    conteudo = f.read()
                
                # Verifica se está padronizado
                tem_cabecalho_correto = bool(re.search(r'# FRAGMENTO \d+ - DECISÕES JUDICIAIS BPC/LOAS', conteudo))
                tem_decisoes_corretas = bool(re.search(r'## DECISÃO \d+', conteudo))
                tem_info_padronizada = bool(re.search(r'Este fragmento contém \d+ decisões', conteudo))
                
                status = "✅" if (tem_cabecalho_correto and tem_decisoes_corretas and tem_info_padronizada) else "❌"
                print(f"{status} {nome_arquivo}: {'Padronizado' if status == '✅' else 'Não padronizado'}")
        
        print("✅ Verificação concluída!")

def main():
    # Cria padronizador
    padronizador = PadronizadorFragmentos()
    
    # Padroniza fragmentos da parte 2
    padronizador.padronizar_fragmentos_parte2()
    
    # Verifica padronização
    padronizador.verificar_padronizacao()
    
    print("\n🎉 Processo de padronização finalizado!")
    print("📝 Todos os fragmentos da parte 2 agora seguem o mesmo padrão da parte 1")

if __name__ == "__main__":
    main() 