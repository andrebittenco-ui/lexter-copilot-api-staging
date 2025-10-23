#!/usr/bin/env python3
"""
Script para enviar notificações Slack sobre PRs
Uso: python3 slack_notifier.py "mensagem" "canal_slack" "[url_do_pr]"
"""

import argparse
import json
import os
import re
import sys
from typing import Dict, Optional

import boto3
from botocore.exceptions import ClientError, NoCredentialsError

# Configurações padrão - podem ser sobrescritas por variáveis de ambiente
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:216495393214:aws-alerts-alertas-data-staging")


def extract_repo_info(pr_url: str) -> Dict[str, str]:
    """Extrai informações do repositório a partir da URL do PR"""
    if not pr_url:
        return {}

    # Pattern para URLs do GitHub PR
    pattern = r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)"
    match = re.search(pattern, pr_url)

    if match:
        owner, repo, pr_number = match.groups()
        return {"owner": owner, "repo": repo, "pr_number": pr_number, "full_repo": f"{owner}/{repo}"}
    return {}


def format_message(message: str, pr_url: Optional[str] = None) -> str:
    """Formata a mensagem para o Slack"""
    if not pr_url:
        return message

    repo_info = extract_repo_info(pr_url)
    if repo_info:
        pr_key = f"PR {repo_info['full_repo']} #{repo_info['pr_number']}"
        return f"{'-' * 50}\n> Notificação: `{message}`\n> {pr_key}: <{pr_url}|Ver aqui>\n{'-' * 50}"
    else:
        return f"{'-' * 50}\n> Notificação: `{message}`\n> Pull Request: <{pr_url}|Ver aqui>\n{'-' * 50}"


def send_to_slack(message: str, slack_channel: str, pr_url: Optional[str] = None) -> bool:
    """Envia mensagem para o Slack via SNS"""
    try:
        # Criar cliente SNS
        sns_client = boto3.client("sns", region_name=AWS_REGION)

        # Formatar mensagem
        formatted_message = format_message(message, pr_url)

        # Preparar payload SNS
        sns_message = {"structuredMessage": {"message": formatted_message, "channelName": slack_channel}}

        # Publicar no SNS
        response = sns_client.publish(TopicArn=SNS_TOPIC_ARN, Message=json.dumps(sns_message, indent=2))

        print("✅ Mensagem enviada com sucesso!")
        print(f"📍 Canal: #{slack_channel}")
        print(f"📡 Message ID: {response.get('MessageId', 'N/A')}")
        return True

    except NoCredentialsError:
        print("❌ Credenciais AWS não encontradas")
        print("💡 Configure com: aws configure")
        return False
    except ClientError as e:
        print(f"❌ Erro AWS: {e.response['Error']['Message']}")
        return False
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        return False


def main():
    """Função principal"""
    parser = argparse.ArgumentParser(
        description="Envia notificações Slack sobre PRs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  python3 slack_notifier.py "João implementou autenticação JWT" "laas-tech"
  python3 slack_notifier.py "Maria corrigiu bug crítico" "alertas" "https://github.com/repo/pull/123"

Configuração AWS:
  - Região: us-east-1 (padrão)
  - Configure credenciais: aws configure
        """,
    )

    parser.add_argument("message", help="Mensagem para enviar")
    parser.add_argument("slack_channel", help="Canal do Slack (sem #)")
    parser.add_argument("pr_url", nargs="?", help="URL do PR (opcional)")

    args = parser.parse_args()

    # Validar entrada
    if not args.message.strip():
        print("❌ Mensagem não pode estar vazia")
        sys.exit(1)

    if not args.slack_channel.strip():
        print("❌ Canal do Slack é obrigatório")
        sys.exit(1)

    # Remover # do canal se presente
    channel = args.slack_channel.strip().lstrip("#")

    print("📢 Enviando notificação para Slack...")
    print(f"💬 Mensagem: {args.message}")
    print(f"📍 Canal: #{channel}")
    if args.pr_url:
        print(f"🔗 PR: {args.pr_url}")

    # Enviar notificação
    success = send_to_slack(args.message, channel, args.pr_url)

    if not success:
        sys.exit(1)


if __name__ == "__main__":
    main()
