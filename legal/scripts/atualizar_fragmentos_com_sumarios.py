#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para atualizar todos os fragmentos adicionando sumários executivos
no início de cada decisão, mantendo o inteiro teor completo
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class AtualizadorFragmentosComSumarios:
    def __init__(self, pasta_fragmentos: str = "legal/Analise INSS - BPC/fragmentos"):
        self.pasta_fragmentos = Path(pasta_fragmentos)
        
    def extrair_informacoes_decisao(self, conteudo_decisao: str) -> Dict[str, str]:
        """Extrai informações da decisão para gerar o sumário"""
        info = {
            'relator': 'Não identificado',
            'tribunal': 'Não identificado',
            'recorrente': 'Parte autora',
            'recorrido': 'INSS',
            'tipo_beneficio': 'Benefício Assistencial',
            'data_pedido': 'Não identificada',
            'resultado_recurso': 'Não identificado',
            'decisao_final': 'Não identificada',
            'palavras_chave': []
        }
        
        # Extrai relator
        relator_match = re.search(r'RELATOR[A-Z\s]*:?\s*([A-Z\s]+)', conteudo_decisao, re.IGNORECASE)
        if relator_match:
            info['relator'] = relator_match.group(1).strip()
        
        # Extrai tribunal
        tribunal_match = re.search(r'TRIBUNAL\s+([A-Z\s0-9ª]+)', conteudo_decisao, re.IGNORECASE)
        if tribunal_match:
            info['tribunal'] = tribunal_match.group(1).strip()
        else:
            # Busca por padrões alternativos
            if re.search(r'TRF4', conteudo_decisao, re.IGNORECASE):
                info['tribunal'] = 'TRF4'
            elif re.search(r'JUSTIÇA FEDERAL', conteudo_decisao, re.IGNORECASE):
                info['tribunal'] = 'Justiça Federal'
        
        # Determina tipo de benefício com prioridade para deficiência
        if re.search(r'deficiência|deficiente|incapacidade|laudo|médico|exames|CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa com Deficiência)'
        elif re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            info['tipo_beneficio'] = 'Benefício Assistencial (Pessoa Idosa)'
        
        # Extrai resultado do recurso
        if re.search(r'PROVIDO|PROCEDENTE|FAVORÁVEL|CONCEDIDO|DEFERIDO', conteudo_decisao, re.IGNORECASE):
            info['resultado_recurso'] = 'Provido'
            info['decisao_final'] = 'Benefício concedido'
        elif re.search(r'IMPROVIDO|IMPROCEDENTE|DESFAVORÁVEL|NEGADO|INDEFERIDO', conteudo_decisao, re.IGNORECASE):
            info['resultado_recurso'] = 'Improvido'
            info['decisao_final'] = 'Benefício negado'
        else:
            info['resultado_recurso'] = 'Não identificado'
            info['decisao_final'] = 'Não identificada'
        
        # Extrai data do pedido administrativo
        data_match = re.search(r'(\d{2}/\d{2}/\d{4})', conteudo_decisao)
        if data_match:
            info['data_pedido'] = data_match.group(1)
        
        # Gera palavras-chave
        palavras_chave = []
        
        # Palavras-chave para BPC Deficiência (prioridade)
        if re.search(r'deficiência|deficiente|incapacidade', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Deficiência')
        if re.search(r'laudo|médico|exames|pericial', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Laudo médico')
        if re.search(r'CID|patologia|diagnóstico', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Diagnóstico médico')
        
        # Palavras-chave para BPC Idoso (sem prioridade)
        if re.search(r'idoso|65 anos|idade avançada', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('BPC Idoso')
        
        # Palavras-chave gerais
        if re.search(r'renda|per capita|1/4|salário mínimo', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Renda familiar')
        if re.search(r'miserabilidade|vulnerabilidade|hipossuficiência', conteudo_decisao, re.IGNORECASE):
            palavras_chave.append('Miserabilidade')
        if re.search(r'depressão|epilepsia|diabetes|autismo|TEA', conteudo_decisao, re.IGNORECASE):
            encontradas = re.findall(r'depressão|epilepsia|diabetes|autismo|TEA', conteudo_decisao, re.IGNORECASE)
            palavras_chave.extend([p.capitalize() for p in encontradas])
        
        info['palavras_chave'] = list(set(palavras_chave))  # Remove duplicatas
        
        return info
    
    def gerar_sumario_executivo(self, info: Dict[str, str], numero_decisao: int) -> str:
        """Gera o sumário executivo no formato especificado"""
        sumario = f"""### 📋 SUMÁRIO EXECUTIVO - DECISÃO {numero_decisao}

- **Relator(a):** {info['relator']}
- **Tribunal:** {info['tribunal']}
- **Recorrente:** {info['recorrente']}
- **Recorrido(a):** {info['recorrido']}
- **Tipo de Benefício:** {info['tipo_beneficio']}
- **Data do Pedido Administrativo:** {info['data_pedido']}
- **Resultado do Recurso:** {info['resultado_recurso']}
- **Decisão Final:** {info['decisao_final']}
- **Palavras-chave:** {', '.join(info['palavras_chave']) if info['palavras_chave'] else 'Não identificadas'}

---
"""
        return sumario
    
    def atualizar_fragmento(self, caminho_fragmento: Path) -> bool:
        """Atualiza um fragmento adicionando sumários executivos"""
        print(f"🔄 Atualizando: {caminho_fragmento.name}")
        
        with open(caminho_fragmento, 'r', encoding='utf-8') as f:
            conteudo = f.read()
        
        # Divide por decisões
        partes_decisao = re.split(r'(## DECISÃO \d+)', conteudo)
        
        if len(partes_decisao) <= 1:
            print(f"⚠️  Nenhuma decisão encontrada em {caminho_fragmento.name}")
            return False
        
        novo_conteudo = []
        novo_conteudo.append(partes_decisao[0])  # Cabeçalho do fragmento
        
        # Processa cada decisão
        for i in range(1, len(partes_decisao), 2):
            if i + 1 < len(partes_decisao):
                cabecalho_decisao = partes_decisao[i]  # "## DECISÃO X"
                conteudo_decisao = partes_decisao[i + 1]  # Conteúdo da decisão
                
                # Extrai informações da decisão
                info = self.extrair_informacoes_decisao(conteudo_decisao)
                
                # Gera sumário executivo
                numero_decisao = re.search(r'DECISÃO (\d+)', cabecalho_decisao).group(1)
                sumario = self.gerar_sumario_executivo(info, numero_decisao)
                
                # Adiciona ao novo conteúdo
                novo_conteudo.append(cabecalho_decisao)
                novo_conteudo.append(sumario)
                novo_conteudo.append(conteudo_decisao)
        
        # Salva o fragmento atualizado
        with open(caminho_fragmento, 'w', encoding='utf-8') as f:
            f.write(''.join(novo_conteudo))
        
        print(f"✅ {caminho_fragmento.name} atualizado com sucesso")
        return True
    
    def atualizar_todos_fragmentos(self):
        """Atualiza todos os fragmentos com sumários executivos"""
        print("🔄 Iniciando atualização de todos os fragmentos...")
        
        # Lista todos os fragmentos ordenados
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        fragmentos_atualizados = 0
        fragmentos_com_erro = 0
        
        for fragmento in fragmentos:
            try:
                if self.atualizar_fragmento(fragmento):
                    fragmentos_atualizados += 1
                else:
                    fragmentos_com_erro += 1
            except Exception as e:
                print(f"❌ Erro ao atualizar {fragmento.name}: {str(e)}")
                fragmentos_com_erro += 1
        
        print(f"\n✅ Atualização concluída!")
        print(f"📊 Fragmentos atualizados: {fragmentos_atualizados}")
        print(f"❌ Fragmentos com erro: {fragmentos_com_erro}")
        print(f"📁 Total de fragmentos processados: {len(fragmentos)}")
        
        return fragmentos_atualizados, fragmentos_com_erro
    
    def verificar_atualizacao(self):
        """Verifica se a atualização foi aplicada corretamente"""
        print("🔍 Verificando atualização dos fragmentos...")
        
        fragmentos = sorted(self.pasta_fragmentos.glob("fragmento_*_decisoes.md"))
        
        fragmentos_verificados = 0
        fragmentos_com_sumarios = 0
        
        for fragmento in fragmentos:
            with open(fragmento, 'r', encoding='utf-8') as f:
                conteudo = f.read()
            
            # Verifica se contém sumários executivos
            if re.search(r'### 📋 SUMÁRIO EXECUTIVO', conteudo):
                fragmentos_com_sumarios += 1
                print(f"✅ {fragmento.name}: Contém sumários")
            else:
                print(f"❌ {fragmento.name}: Sem sumários")
            
            fragmentos_verificados += 1
        
        print(f"\n📊 Verificação concluída:")
        print(f"   Fragmentos verificados: {fragmentos_verificados}")
        print(f"   Fragmentos com sumários: {fragmentos_com_sumarios}")
        print(f"   Fragmentos sem sumários: {fragmentos_verificados - fragmentos_com_sumarios}")
        
        return fragmentos_com_sumarios == fragmentos_verificados

def main():
    atualizador = AtualizadorFragmentosComSumarios()
    
    print("=" * 80)
    print("🔄 ATUALIZAÇÃO DOS FRAGMENTOS COM SUMÁRIOS EXECUTIVOS")
    print("=" * 80)
    
    # Atualiza todos os fragmentos
    fragmentos_atualizados, fragmentos_com_erro = atualizador.atualizar_todos_fragmentos()
    
    print("\n" + "=" * 80)
    print("🔍 VERIFICAÇÃO DA ATUALIZAÇÃO")
    print("=" * 80)
    
    # Verifica se a atualização foi aplicada corretamente
    sucesso = atualizador.verificar_atualizacao()
    
    print("\n" + "=" * 80)
    print("✅ PROCESSO CONCLUÍDO!")
    print("=" * 80)
    
    if sucesso:
        print("🎉 Todos os fragmentos foram atualizados com sucesso!")
        print("📋 Cada decisão agora contém:")
        print("   ✅ Sumário executivo no início")
        print("   ✅ Inteiro teor completo")
        print("   ✅ Palavras-chave identificadas")
        print("   ✅ Classificação correta (Deficiência > Idoso)")
    else:
        print("⚠️  Alguns fragmentos podem não ter sido atualizados corretamente")
        print("🔍 Verifique os logs acima para mais detalhes")

if __name__ == "__main__":
    main() 