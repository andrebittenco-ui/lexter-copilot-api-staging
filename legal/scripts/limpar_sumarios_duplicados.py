#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para limpar sumários executivos duplicados dos fragmentos
"""
import re
import os
from pathlib import Path

class LimpadorSumariosDuplicados:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def limpar_fragmento(self, caminho_fragmento: Path) -> bool:
        """Remove sumários executivos duplicados de um fragmento"""
        print(f"🧹 Limpando duplicatas: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Remove sumários executivos duplicados
        # Padrão para encontrar sumários executivos
        padrao_sumario = r'### 📋 SUMÁRIO EXECUTIVO - DECISÃO \d+.*?---\s*\n'
        
        # Encontra todos os sumários
        sumarios = re.findall(padrao_sumario, conteudo, re.DOTALL)
        
        if len(sumarios) > 1:
            # Mantém apenas o primeiro sumário de cada decisão
            # Remove todos os sumários duplicados
            conteudo_limpo = re.sub(padrao_sumario, '', conteudo, flags=re.DOTALL)
            
            # Reconstroi o conteúdo mantendo apenas um sumário por decisão
            # Divide por decisões
            partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo_limpo)
            
            if len(partes_decisao) > 1:
                novo_conteudo = []
                novo_conteudo.append(partes_decisao[0])  # Cabeçalho do fragmento
                
                # Processa cada decisão
                for i in range(1, len(partes_decisao), 2):
                    if i + 1 < len(partes_decisao):
                        cabecalho_decisao = partes_decisao[i]  # "## DECISÃO X"
                        conteudo_decisao = partes_decisao[i + 1]  # Conteúdo da decisão
                        
                        # Adiciona apenas o primeiro sumário encontrado para esta decisão
                        sumario_para_decisao = None
                        for sumario in sumarios:
                            if f"DECISÃO {re.search(r'DECISÃO (\d+)', cabecalho_decisao).group(1)}" in sumario:
                                sumario_para_decisao = sumario
                                break
                        
                        # Adiciona ao novo conteúdo
                        novo_conteudo.append(cabecalho_decisao)
                        if sumario_para_decisao:
                            novo_conteudo.append(sumario_para_decisao)
                        novo_conteudo.append(conteudo_decisao)
                
                # Salva o fragmento limpo
                with open(caminho_fragmento, 'w', encoding='utf-8') as f:
                    f.write(''.join(novo_conteudo))
                
                print(f"✅ {caminho_fragmento.name} limpo com sucesso")
                return True
        
        return False
    
    def limpar_todos_fragmentos(self):
        """Remove sumários duplicados de todos os fragmentos"""
        print("🧹 Iniciando limpeza de sumários duplicados...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        fragmentos_limpos = 0
        for fragmento in fragmentos:
            if self.limpar_fragmento(fragmento):
                fragmentos_limpos += 1
        
        print(f"✅ Limpeza concluída! {fragmentos_limpos} fragmentos limpos")

def main():
    limpador = LimpadorSumariosDuplicados()
    limpador.limpar_todos_fragmentos()
    print("\n🎉 Limpeza de sumários duplicados finalizada!")

if __name__ == "__main__":
    main() 