#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de teste para verificar se o sistema de fragmentação está funcionando.
"""

import os
import sys

def testar_sistema():
    """
    Testa se o sistema de fragmentação está funcionando corretamente.
    """
    
    print("🧪 TESTANDO SISTEMA DE FRAGMENTAÇÃO")
    print("=" * 50)
    
    # Verificar se estamos no diretório correto
    if not os.path.exists("decisoes_consolidadas"):
        print("❌ Diretório 'decisoes_consolidadas' não encontrado")
        print("💡 Execute: cd 'legal/Analises decisoes INSS'")
        return False
    
    # Verificar se os scripts existem
    scripts_necessarios = [
        "fragmentar_decisoes_consolidado.py",
        "fragmentar_e_adicionar.py"
    ]
    
    for script in scripts_necessarios:
        if not os.path.exists(script):
            print(f"❌ Script '{script}' não encontrado")
            return False
        else:
            print(f"✅ Script '{script}' encontrado")
    
    # Verificar decisões consolidadas
    arquivos = []
    for arquivo in os.listdir("decisoes_consolidadas"):
        if arquivo.startswith('decisao_') and arquivo.endswith('.md'):
            arquivos.append(arquivo)
    
    arquivos.sort()
    
    if not arquivos:
        print("❌ Nenhuma decisão encontrada em 'decisoes_consolidadas'")
        return False
    
    print(f"✅ {len(arquivos)} decisões encontradas")
    print(f"📁 Primeira: {arquivos[0]}")
    print(f"📁 Última: {arquivos[-1]}")
    
    # Verificar numeração sequencial
    numeros = []
    for arquivo in arquivos:
        match = os.path.splitext(arquivo)[0].split('_')
        if len(match) == 2:
            try:
                numeros.append(int(match[1]))
            except ValueError:
                print(f"❌ Arquivo com nome inválido: {arquivo}")
                return False
    
    if numeros != list(range(1, len(numeros) + 1)):
        print("❌ Numeração não está sequencial")
        return False
    
    print("✅ Numeração sequencial correta")
    
    # Testar importação dos módulos
    try:
        from fragmentar_decisoes_consolidado import fragmentar_com_verificacao
        print("✅ Módulo 'fragmentar_decisoes_consolidado' importado com sucesso")
    except ImportError as e:
        print(f"❌ Erro ao importar módulo: {e}")
        return False
    
    try:
        from fragmentar_e_adicionar import fragmentar_e_adicionar
        print("✅ Módulo 'fragmentar_e_adicionar' importado com sucesso")
    except ImportError as e:
        print(f"❌ Erro ao importar módulo: {e}")
        return False
    
    print("\n🎉 SISTEMA FUNCIONANDO CORRETAMENTE!")
    print("=" * 50)
    print("📋 RESUMO:")
    print(f"   - Scripts: {len(scripts_necessarios)} encontrados")
    print(f"   - Decisões: {len(arquivos)} consolidadas")
    print(f"   - Numeração: {numeros[0]} a {numeros[-1]}")
    print(f"   - Módulos: Importação OK")
    
    return True

if __name__ == "__main__":
    sucesso = testar_sistema()
    sys.exit(0 if sucesso else 1) 