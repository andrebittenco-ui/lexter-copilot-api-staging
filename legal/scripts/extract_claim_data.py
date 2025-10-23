#!/usr/bin/env python3
"""
Script para extrair todos os dados de uma claim usando as classes de memory.

Uso:
    python scripts/extract_claim_data.py --claim-id <claim_id> [--output-dir <output_dir>]

Exemplo:
    python scripts/extract_claim_data.py --claim-id "683702297ba30efd6c450039" --output-dir ./exports
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.memory.pieces.claim import ClaimMemoryPiece
from lexter_copilot.memory.pieces.claim_cfg import ClaimCfgMemoryPiece
from lexter_copilot.memory.pieces.laas_messages import LaasMessagesMemoryPiece
from lexter_copilot.services.partner_configs.crud import get_partner_config


def extract_claim_data(claim_id: str, output_dir: Optional[Path] = None) -> Path:
    """
    Extrai todos os dados de uma claim usando as classes de memory.

    Args:
        claim_id: ID da claim para extrair dados
        output_dir: Diretório onde salvar o arquivo (padrão: ./exports)

    Returns:
        Path para o arquivo criado
    """
    logger.info(f"Iniciando extração de dados para claim: {claim_id}")

    # Configurar diretório de saída
    if output_dir is None:
        output_dir = Path("./exports")
    output_dir.mkdir(exist_ok=True)

    try:
        # 1. Obter dados básicos da claim para extrair partner_id
        logger.info("Obtendo dados básicos da claim...")
        claim = laas_client.get_claim(claim_id)
        partner_id = claim.partner_id
        logger.info(f"Partner ID: {partner_id}")

        # 2. Obter configuração do partner
        logger.info("Carregando configuração do partner...")
        partner_config = get_partner_config(partner_id)

        # 3. Inicializar memory pieces
        logger.info("Inicializando memory pieces...")

        # Parâmetros comuns para todas as memory pieces
        common_params = {
            "partner_id": partner_id,
            "claim_id": claim_id,
        }

        # Inicializar ClaimMemoryPiece
        claim_mem = ClaimMemoryPiece(**common_params)

        # Inicializar LaasMessagesMemoryPiece
        laas_messages_mem = LaasMessagesMemoryPiece(**common_params)

        # Inicializar ClaimCfgMemoryPiece
        claim_cfg_mem = ClaimCfgMemoryPiece(
            **common_params,
            claim_mem=claim_mem,
            laas_messages_mem=laas_messages_mem,
            partner_config=partner_config,
        )

        # 4. Carregar dados de todas as memory pieces
        logger.info("Carregando dados das memory pieces...")
        claim_mem.load()
        laas_messages_mem.load()
        claim_cfg_mem.load()

        # 5. Extrair informações formatadas
        logger.info("Extraindo informações formatadas...")

        claim_info = claim_mem.get_info()
        messages_info = laas_messages_mem.get_info()
        config_info = claim_cfg_mem.get_info()

        # Obter insights da conversa
        conversation_insights = laas_messages_mem.get_conversation_insights_only()

        # Obter análise de grupos de mensagens consecutivas
        groups_analysis = laas_messages_mem.get_consecutive_message_groups_analysis()
        groups_summary = laas_messages_mem.get_consecutive_message_groups_summary()

        # 6. Preparar conteúdo do arquivo
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        content = f"""EXTRAÇÃO DE DADOS DA CLAIM
=====================================

INFORMAÇÕES GERAIS:
- Claim ID: {claim_id}
- Partner ID: {partner_id}
- Data/Hora da Extração: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

=====================================
{claim_info}

=====================================
{config_info}

=====================================
{conversation_insights}

=====================================
ANÁLISE DE GRUPOS DE MENSAGENS CONSECUTIVAS:

Resumo: {groups_summary}

Detalhes:
- Lado: {groups_analysis.side}
- Total de Mensagens: {groups_analysis.total_messages}
- Total de Grupos: {groups_analysis.total_groups}
- Duração Total: {groups_analysis.total_duration_minutes} minutos
- Densidade: {groups_analysis.message_density} mensagens/minuto
- Alta Frequência: {'Sim' if groups_analysis.is_high_frequency else 'Não'}
- Score de Severidade: {groups_analysis.severity_score}

Grupos Detalhados:
"""

        # Adicionar detalhes dos grupos se existirem
        if groups_analysis.groups:
            for i, group in enumerate(groups_analysis.groups, 1):
                content += f"  Grupo {i}: {group.message_count} mensagens em {group.duration_minutes} min\n"
                content += f"    De {group.start_time.strftime('%Y-%m-%d %H:%M:%S')} até {group.end_time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        else:
            content += "  Nenhum grupo encontrado\n"

        content += f"""
=====================================
{messages_info}

=====================================
DADOS TÉCNICOS:

Estatísticas da Conversa:
{laas_messages_mem.conversation_summary}

Total de Mensagens Carregadas: {len(laas_messages_mem.laas_messages)}
Última Mensagem do Usuário ID: {laas_messages_mem.last_user_msg_id}
Total de Documentos de Mídia: {len(laas_messages_mem.media_docs_texts_map)}

=====================================
FIM DA EXTRAÇÃO
"""

        # 7. Salvar arquivo
        filename = f"claim_data_{claim_id}_{timestamp}.txt"
        output_file = output_dir / filename

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content)

        logger.info(f"Dados extraídos com sucesso para: {output_file}")
        logger.info(f"Tamanho do arquivo: {output_file.stat().st_size / 1024:.2f} KB")

        return output_file

    except Exception as e:
        logger.error(f"Erro durante a extração de dados: {e}")
        raise


def main():
    """Função principal do script."""
    parser = argparse.ArgumentParser(description="Extrai todos os dados de uma claim usando as classes de memory")
    parser.add_argument("--claim-id", required=True, help="ID da claim para extrair dados")
    parser.add_argument("--output-dir", type=Path, default=Path("./exports"), help="Diretório onde salvar o arquivo (padrão: ./exports)")
    parser.add_argument("--verbose", action="store_true", help="Ativar logs verbosos")

    args = parser.parse_args()

    # Configurar nível de log se necessário
    if args.verbose:
        import logging

        logging.getLogger().setLevel(logging.DEBUG)

    try:
        output_file = extract_claim_data(args.claim_id, args.output_dir)
        print("✅ Dados extraídos com sucesso!")
        print(f"📁 Arquivo salvo em: {output_file}")
        print(f"📊 Tamanho: {output_file.stat().st_size / 1024:.2f} KB")

    except Exception as e:
        print(f"❌ Erro: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
