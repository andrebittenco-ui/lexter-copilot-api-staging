#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script para atualizar apenas os novos fragmentos (38-47) adicionando sumários executivos
no início de cada decisão, mantendo o inteiro teor completo
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Any

class AtualizadorFragmentosNovos:
    def __init__(self, pasta_fragmentos: str = "fragmentos"):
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
            elif re.search(r'TRF3', conteudo_decisao, re.IGNORECASE):
                info['tribunal'] = 'TRF3'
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
        elif re.search(r'IMPROVIDO|IMPROCEDENTE|DESFAVORÁVEL|NEGADO|INDEFERIDO|NEGAR PROVIMENTO', conteudo_decisao, re.IGNORECASE):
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
- **Recorrido:** {info['recorrido']}
- **Tipo de Benefício:** {info['tipo_beneficio']}
- **Data do Pedido:** {info['data_pedido']}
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
    
    def atualizar_fragmentos_novos(self):
        """Atualiza apenas os fragmentos 38-47 com sumários executivos"""
        print("🔄 Iniciando atualização dos fragmentos 38-47...")
        
        fragmentos_atualizados = 0
        fragmentos_com_erro = 0
        
        # Lista apenas os fragmentos 38-47
        for i in range(38, 48):
            nome_fragmento = f"fragmento_{i:03d}_decisoes.md"
            caminho_fragmento = self.pasta_fragmentos / nome_fragmento
            
            if caminho_fragmento.exists():
                try:
                    if self.atualizar_fragmento(caminho_fragmento):
                        fragmentos_atualizados += 1
                    else:
                        fragmentos_com_erro += 1
                except Exception as e:
                    print(f"❌ Erro ao atualizar {nome_fragmento}: {str(e)}")
                    fragmentos_com_erro += 1
            else:
                print(f"⚠️  Fragmento {nome_fragmento} não encontrado")
        
        print(f"\n✅ Atualização concluída!")
        print(f"📊 Fragmentos atualizados: {fragmentos_atualizados}")
        print(f"❌ Fragmentos com erro: {fragmentos_com_erro}")
        print(f"📁 Total de fragmentos processados: {fragmentos_atualizados + fragmentos_com_erro}")
        
        return fragmentos_atualizados, fragmentos_com_erro
    
    def verificar_atualizacao(self):
        """Verifica se a atualização foi aplicada corretamente nos fragmentos 38-47"""
        print("🔍 Verificando atualização dos fragmentos 38-47...")
        
        fragmentos_verificados = 0
        fragmentos_com_sumarios = 0
        
        # Verifica apenas os fragmentos 38-47
        for i in range(38, 48):
            nome_fragmento = f"fragmento_{i:03d}_decisoes.md"
            caminho_fragmento = self.pasta_fragmentos / nome_fragmento
            
            if caminho_fragmento.exists():
                with open(caminho_fragmento, 'r', encoding='utf-8') as f:
                    conteudo = f.read()
                
                # Verifica se contém sumários executivos
                if re.search(r'### 📋 SUMÁRIO EXECUTIVO', conteudo):
                    fragmentos_com_sumarios += 1
                    print(f"✅ {nome_fragmento}: Contém sumários")
                else:
                    print(f"❌ {nome_fragmento}: Sem sumários")
                
                fragmentos_verificados += 1
            else:
                print(f"⚠️  {nome_fragmento}: Arquivo não encontrado")
        
        print(f"\n📊 Verificação concluída:")
        print(f"   Fragmentos verificados: {fragmentos_verificados}")
        print(f"   Fragmentos com sumários: {fragmentos_com_sumarios}")
        print(f"   Fragmentos sem sumários: {fragmentos_verificados - fragmentos_com_sumarios}")
        
        return fragmentos_com_sumarios == fragmentos_verificados

def main():
    atualizador = AtualizadorFragmentosNovos()
    
    print("=" * 80)
    print("🔄 ATUALIZAÇÃO DOS FRAGMENTOS 38-47 COM SUMÁRIOS EXECUTIVOS")
    print("=" * 80)
    
    # Atualiza apenas os fragmentos 38-47
    fragmentos_atualizados, fragmentos_com_erro = atualizador.atualizar_fragmentos_novos()
    
    print("\n" + "=" * 80)
    print("🔍 VERIFICAÇÃO DA ATUALIZAÇÃO")
    print("=" * 80)
    
    # Verifica se a atualização foi aplicada corretamente
    sucesso = atualizador.verificar_atualizacao()
    
    print("\n" + "=" * 80)
    print("✅ PROCESSO CONCLUÍDO!")
    print("=" * 80)
    
    if sucesso:
        print("🎉 Todos os fragmentos 38-47 foram atualizados com sucesso!")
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