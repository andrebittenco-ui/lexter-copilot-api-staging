#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir os fragmentos da parte 3
Remove decisões vazias e reorganiza a numeração
"""
import re
import os
from pathlib import Path
from typing import List, Dict

class CorretorFragmentosParte3:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def corrigir_fragmento(self, caminho_fragmento: Path) -> bool:
        """Corrige um fragmento específico"""
        print(f"🔧 Corrigindo: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide o conteúdo em decisões
        partes = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes) <= 1:
            print(f"❌ Fragmento sem decisões válidas: {caminho_fragmento.name}")
            return False
        
        # Remove o cabeçalho e mantém apenas as decisões válidas
        novo_conteudo = partes[0]  # Cabeçalho do fragmento
        
        decisao_numero = 1
        for i in range(1, len(partes), 2):
            if i + 1 < len(partes):
                cabecalho_decisao = partes[i]
                conteudo_decisao = partes[i + 1]
                
                # Verifica se a decisão tem conteúdo válido (não apenas cabeçalho do arquivo)
                if self.decisao_tem_conteudo_valido(conteudo_decisao):
                    novo_conteudo += f"## DECISÃO {decisao_numero}\n\n"
                    novo_conteudo += conteudo_decisao.strip() + "\n\n---\n\n"
                    decisao_numero += 1
                else:
                    print(f"⚠️ Removendo decisão vazia em {caminho_fragmento.name}")
        
        # Atualiza o cabeçalho com o número correto de decisões
        novo_conteudo = re.sub(
            r'Este fragmento contém \d+ decisões\.',
            f'Este fragmento contém {decisao_numero - 1} decisões.',
            novo_conteudo
        )
        
        # Salva o fragmento corrigido
        with open(caminho_fragmento, 'w', encoding='utf-8') as f:
            f.write(novo_conteudo.strip())
        
        print(f"✅ {caminho_fragmento.name} corrigido ({decisao_numero - 1} decisões)")
        return True
    
    def decisao_tem_conteudo_valido(self, conteudo: str) -> bool:
        """Verifica se a decisão tem conteúdo válido"""
        # Remove espaços em branco
        conteudo_limpo = conteudo.strip()
        
        # Se está vazio, não é válido
        if not conteudo_limpo:
            return False
        
        # Se contém apenas o cabeçalho do arquivo original, não é válido
        if re.search(r'# ACÓRDÃOS FORMATADOS - PARTE 3', conteudo_limpo):
            return False
        
        # Se contém apenas metadados do arquivo, não é válido
        if re.search(r'\*\*Arquivo original\*\*.*\*\*Data de conversão\*\*', conteudo_limpo):
            return False
        
        # Se tem pelo menos 100 caracteres de texto real, é válido
        texto_real = re.sub(r'[^\w\s]', '', conteudo_limpo)
        return len(texto_real) > 100
    
    def corrigir_todos_fragmentos_parte3(self):
        """Corrige todos os fragmentos da parte 3 (38-47)"""
        print("🔧 Iniciando correção dos fragmentos da parte 3...")
        
        # Lista fragmentos da parte 3
        fragmentos_parte3 = []
        for i in range(38, 48):  # Fragmentos 38 a 47
            nome_arquivo = f"fragmento_{i:03d}_decisoes.md"
            caminho_arquivo = self.pasta_fragmentos / nome_arquivo
            if caminho_arquivo.exists():
                fragmentos_parte3.append(caminho_arquivo)
        
        print(f"📁 Encontrados {len(fragmentos_parte3)} fragmentos da parte 3")
        
        fragmentos_corrigidos = 0
        for fragmento in fragmentos_parte3:
            try:
                if self.corrigir_fragmento(fragmento):
                    fragmentos_corrigidos += 1
            except Exception as e:
                print(f"❌ Erro ao corrigir {fragmento.name}: {str(e)}")
        
        print(f"\n✅ Correção concluída!")
        print(f"📊 Fragmentos corrigidos: {fragmentos_corrigidos}")
        
        return fragmentos_corrigidos

def main():
    corretor = CorretorFragmentosParte3()
    corretor.corrigir_todos_fragmentos_parte3()

if __name__ == "__main__":
    main() 