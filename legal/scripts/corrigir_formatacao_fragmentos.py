#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para corrigir a formatação dos fragmentos
Adiciona quebras de linha adequadas entre cabeçalho e sumário
"""
import re
import os
from pathlib import Path

class CorretorFormatacaoFragmentos:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def corrigir_fragmento(self, caminho_fragmento: Path) -> bool:
        """Corrige a formatação de um fragmento"""
        print(f"🔧 Corrigindo formatação: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Corrige o problema de cabeçalho colado ao sumário
        # Padrão: ## DECISÃO X### 📋 SUMÁRIO EXECUTIVO
        # Deve ficar: ## DECISÃO X\n\n### 📋 SUMÁRIO EXECUTIVO
        conteudo_corrigido = re.sub(
            r'(## DECISÃO \d+)(### 📋 SUMÁRIO EXECUTIVO)',
            r'\1\n\n\2',
            conteudo
        )
        
        # Garante que há quebras de linha adequadas após o sumário
        conteudo_corrigido = re.sub(
            r'(---\n)( - Processo:)',
            r'\1\n\2',
            conteudo_corrigido
        )
        
        # Salva o fragmento corrigido
        with open(caminho_fragmento, 'w', encoding='utf-8') as f:
            f.write(conteudo_corrigido)
        
        print(f"✅ {caminho_fragmento.name} formatado corretamente")
        return True
    
    def corrigir_todos_fragmentos(self):
        """Corrige a formatação de todos os fragmentos"""
        print("🔧 Iniciando correção de formatação de todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        fragmentos_corrigidos = 0
        
        for fragmento in fragmentos:
            try:
                if self.corrigir_fragmento(fragmento):
                    fragmentos_corrigidos += 1
            except Exception as e:
                print(f"❌ Erro ao corrigir {fragmento.name}: {str(e)}")
        
        print(f"\n✅ Correção de formatação concluída!")
        print(f"📊 Fragmentos corrigidos: {fragmentos_corrigidos}")
        print(f"📁 Total de fragmentos processados: {len(fragmentos)}")
        
        return fragmentos_corrigidos

def main():
    corretor = CorretorFormatacaoFragmentos()
    
    print("=" * 80)
    print("🔧 CORREÇÃO DE FORMATAÇÃO DOS FRAGMENTOS")
    print("=" * 80)
    
    fragmentos_corrigidos = corretor.corrigir_todos_fragmentos()
    
    print("\n" + "=" * 80)
    print("✅ PROCESSO CONCLUÍDO!")
    print("=" * 80)
    print(f"📊 Fragmentos corrigidos: {fragmentos_corrigidos}")
    print("🎯 Formatação padronizada aplicada com sucesso!")

if __name__ == "__main__":
    main() 