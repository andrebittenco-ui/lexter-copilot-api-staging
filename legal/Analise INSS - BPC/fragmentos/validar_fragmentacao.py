#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para validar a fragmentação das decisões judiciais usando padrões identificados
"""

import re
import os
from typing import List, Dict, Tuple

class ValidadorFragmentacao:
    def __init__(self):
        self.padrao_inicio = r'Poder Judiciário.*?RECURSO CÍVEL.*?RELATOR.*?VOTO'
        self.padrao_fim = r'Identificações de pessoas físicas foram ocultadas'
        self.decisoes_validas = []
        self.decisoes_invalidas = []
        
    def validar_arquivo_original(self, caminho_arquivo: str) -> Tuple[int, List[str]]:
        """Valida um arquivo original para contar decisões usando padrões identificados."""
        print(f"Validando arquivo original: {caminho_arquivo}")
        
        try:
            with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                conteudo = f.read()
        except UnicodeDecodeError:
            with open(caminho_arquivo, 'r', encoding='latin-1') as f:
                conteudo = f.read()
        
        # Encontrar todas as ocorrências do padrão de fim
        padroes_fim = list(re.finditer(self.padrao_fim, conteudo, re.IGNORECASE))
        
        print(f"Encontrados {len(padroes_fim)} padrões de fim no arquivo original")
        
        # Extrair decisões completas
        decisoes_completas = []
        posicao_atual = 0
        
        for i, match_fim in enumerate(padroes_fim):
            fim = match_fim.end()
            
            # Encontrar o início da decisão (padrão anterior)
            padrao_inicio_match = re.search(self.padrao_inicio, conteudo[posicao_atual:fim], re.IGNORECASE | re.DOTALL)
            
            if padrao_inicio_match:
                inicio = posicao_atual + padrao_inicio_match.start()
                decisao_completa = conteudo[inicio:fim].strip()
                
                if len(decisao_completa) > 500:  # Filtrar apenas decisões com conteúdo significativo
                    decisoes_completas.append(decisao_completa)
                
                posicao_atual = fim
            else:
                # Se não encontrar padrão de início, procurar pelo próximo padrão de fim
                posicao_atual = fim
        
        return len(decisoes_completas), decisoes_completas
    
    def validar_arquivos_fragmentados(self, diretorio_fragmentos: str) -> Tuple[int, List[str]]:
        """Valida os arquivos fragmentados para verificar se estão completos."""
        print(f"Validando arquivos fragmentados em: {diretorio_fragmentos}")
        
        if not os.path.exists(diretorio_fragmentos):
            print(f"Diretório não encontrado: {diretorio_fragmentos}")
            return 0, []
        
        arquivos_fragmentados = [f for f in os.listdir(diretorio_fragmentos) if f.endswith('.md')]
        arquivos_fragmentados.sort()
        
        print(f"Encontrados {len(arquivos_fragmentados)} arquivos fragmentados")
        
        decisoes_validas = []
        decisoes_invalidas = []
        
        for arquivo in arquivos_fragmentados:
            caminho_arquivo = os.path.join(diretorio_fragmentos, arquivo)
            
            try:
                with open(caminho_arquivo, 'r', encoding='utf-8') as f:
                    conteudo = f.read()
                
                # Verificar se contém padrão de início
                tem_inicio = bool(re.search(self.padrao_inicio, conteudo, re.IGNORECASE))
                
                # Verificar se contém padrão de fim
                tem_fim = bool(re.search(self.padrao_fim, conteudo, re.IGNORECASE))
                
                # Verificar se tem conteúdo significativo
                tem_conteudo = len(conteudo) > 1000
                
                if tem_inicio and tem_fim and tem_conteudo:
                    decisoes_validas.append(arquivo)
                else:
                    decisoes_invalidas.append({
                        'arquivo': arquivo,
                        'tem_inicio': tem_inicio,
                        'tem_fim': tem_fim,
                        'tem_conteudo': tem_conteudo,
                        'tamanho': len(conteudo)
                    })
                    
            except Exception as e:
                decisoes_invalidas.append({
                    'arquivo': arquivo,
                    'erro': str(e)
                })
        
        return len(decisoes_validas), decisoes_invalidas
    
    def comparar_contagens(self, arquivos_originais: List[str], diretorio_fragmentos: str):
        """Compara a contagem de decisões entre arquivos originais e fragmentados."""
        print("\n" + "="*80)
        print("VALIDAÇÃO DE FRAGMENTAÇÃO DE DECISÕES JUDICIAIS")
        print("="*80)
        
        total_original = 0
        total_fragmentado = 0
        
        # Validar arquivos originais
        print("\n📋 ANÁLISE DOS ARQUIVOS ORIGINAIS:")
        print("-" * 50)
        
        for arquivo in arquivos_originais:
            if os.path.exists(arquivo):
                count, _ = self.validar_arquivo_original(arquivo)
                nome_arquivo = os.path.basename(arquivo)
                print(f"📄 {nome_arquivo}: {count} decisões")
                total_original += count
            else:
                print(f"❌ Arquivo não encontrado: {arquivo}")
        
        print(f"\n📊 Total de decisões nos arquivos originais: {total_original}")
        
        # Validar arquivos fragmentados
        print("\n📋 ANÁLISE DOS ARQUIVOS FRAGMENTADOS:")
        print("-" * 50)
        
        count_validas, invalidas = self.validar_arquivos_fragmentados(diretorio_fragmentos)
        total_fragmentado = count_validas
        
        print(f"✅ Decisões válidas: {count_validas}")
        print(f"❌ Decisões inválidas: {len(invalidas)}")
        
        if invalidas:
            print("\n🔍 DECISÕES INVÁLIDAS DETECTADAS:")
            for invalida in invalidas[:10]:  # Mostrar apenas as primeiras 10
                print(f"  - {invalida['arquivo']}")
                if 'erro' in invalida:
                    print(f"    Erro: {invalida['erro']}")
                else:
                    print(f"    Início: {invalida['tem_inicio']}, Fim: {invalida['tem_fim']}, Conteúdo: {invalida['tem_conteudo']}, Tamanho: {invalida['tamanho']}")
        
        # Comparação
        print("\n📈 COMPARAÇÃO:")
        print("-" * 30)
        print(f"Arquivos originais: {total_original} decisões")
        print(f"Arquivos fragmentados: {total_fragmentado} decisões válidas")
        
        if total_original == total_fragmentado:
            print("✅ FRAGMENTAÇÃO PERFEITA! Todas as decisões foram corretamente fragmentadas.")
        elif total_fragmentado > total_original:
            print(f"⚠️  POSSÍVEL SOBREFRAGMENTAÇÃO: {total_fragmentado - total_original} decisões a mais")
        else:
            print(f"❌ POSSÍVEL SUBFRAGMENTAÇÃO: {total_original - total_fragmentado} decisões faltando")
        
        # Calcular precisão
        if total_original > 0:
            precisao = (total_fragmentado / total_original) * 100
            print(f"📊 Precisão da fragmentação: {precisao:.1f}%")
        
        return total_original, total_fragmentado, invalidas
    
    def gerar_relatorio_detalhado(self, arquivos_originais: List[str], diretorio_fragmentos: str):
        """Gera um relatório detalhado da validação."""
        total_original, total_fragmentado, invalidas = self.comparar_contagens(arquivos_originais, diretorio_fragmentos)
        
        relatorio = f"""# RELATÓRIO DE VALIDAÇÃO DE FRAGMENTAÇÃO

## Resumo Executivo

**Data da Validação**: {__import__('datetime').datetime.now().strftime('%d/%m/%Y %H:%M:%S')}

### 📊 Resultados da Validação

- **Total de Decisões nos Arquivos Originais**: {total_original}
- **Total de Decisões Fragmentadas Válidas**: {total_fragmentado}
- **Decisões Inválidas**: {len(invalidas)}

### 🎯 Precisão da Fragmentação

"""
        
        if total_original > 0:
            precisao = (total_fragmentado / total_original) * 100
            relatorio += f"- **Taxa de Precisão**: {precisao:.1f}%\n"
        
        if total_original == total_fragmentado:
            relatorio += "- **Status**: ✅ FRAGMENTAÇÃO PERFEITA\n"
        elif total_fragmentado > total_original:
            relatorio += f"- **Status**: ⚠️ POSSÍVEL SOBREFRAGMENTAÇÃO ({total_fragmentado - total_original} decisões a mais)\n"
        else:
            relatorio += f"- **Status**: ❌ POSSÍVEL SUBFRAGMENTAÇÃO ({total_original - total_fragmentado} decisões faltando)\n"
        
        relatorio += f"""
### 📋 Detalhamento por Arquivo Original

"""
        
        for arquivo in arquivos_originais:
            if os.path.exists(arquivo):
                count, _ = self.validar_arquivo_original(arquivo)
                nome_arquivo = os.path.basename(arquivo)
                relatorio += f"- **{nome_arquivo}**: {count} decisões\n"
        
        if invalidas:
            relatorio += f"""
### ❌ Decisões Inválidas Detectadas

"""
            for invalida in invalidas[:20]:  # Limitar a 20 para não ficar muito longo
                relatorio += f"- **{invalida['arquivo']}**\n"
                if 'erro' in invalida:
                    relatorio += f"  - Erro: {invalida['erro']}\n"
                else:
                    relatorio += f"  - Início: {invalida['tem_inicio']}, Fim: {invalida['tem_fim']}, Conteúdo: {invalida['tem_conteudo']}, Tamanho: {invalida['tamanho']}\n"
        
        relatorio += f"""
### 🔍 Padrões Utilizados na Validação

- **Padrão de Início**: `{self.padrao_inicio}`
- **Padrão de Fim**: `{self.padrao_fim}`

### 📝 Observações

1. **Fragmentação Baseada em Padrões**: A validação utiliza os padrões identificados pelo usuário para verificar a precisão da fragmentação
2. **Verificação de Completude**: Cada arquivo fragmentado é verificado quanto à presença dos padrões de início e fim
3. **Filtro de Conteúdo**: Apenas arquivos com mais de 1000 caracteres são considerados válidos
4. **Compatibilidade**: Suporte a diferentes codificações (UTF-8 e Latin-1)

---
**Status Final**: {'✅ VALIDAÇÃO BEM-SUCEDIDA' if total_original == total_fragmentado else '⚠️ NECESSITA REVISÃO'}
"""
        
        return relatorio

def main():
    """Função principal."""
    # Arquivos originais
    arquivos_originais = [
        "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/acordaos parte 1.md",
        "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/acordaos formatados parte 2.md",
        "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analises decisoes INSS/acordaos formatados parte 3.md"
    ]
    
    # Diretório dos fragmentos
    diretorio_fragmentos = "/Users/igorromanelli/Desktop/Lexter/Repo/lexter-copilot-api-staging/legal/Analise INSS - BPC/fragmentos/decisoes_fragmentadas_v2"
    
    # Executar validação
    validador = ValidadorFragmentacao()
    relatorio = validador.gerar_relatorio_detalhado(arquivos_originais, diretorio_fragmentos)
    
    # Salvar relatório
    with open("RELATORIO_VALIDACAO_FRAGMENTACAO.md", "w", encoding="utf-8") as f:
        f.write(relatorio)
    
    print("\n📄 Relatório salvo em: RELATORIO_VALIDACAO_FRAGMENTACAO.md")

if __name__ == "__main__":
    main() 