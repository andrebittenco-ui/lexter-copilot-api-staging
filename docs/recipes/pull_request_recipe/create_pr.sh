#!/bin/bash
# Script para criar Pull Request automaticamente
# Uso: ./create_pr.sh "título do PR" "descrição do PR" [tipo]
# Configurações definidas em: docs/recipes/pull_request_recipe/INSTRUCTIONS.md

set -e

# Configurações (definidas em INSTRUCTIONS.md)
# Podem ser sobrescritas via variáveis de ambiente
if [ -z "$MAIN_BRANCH" ]; then
    echo "❌ MAIN_BRANCH não definido. Configure com: export MAIN_BRANCH=\"branch_name\""
    exit 1
fi

if [ -z "$GITHUB_TEAM" ]; then
    echo "❌ GITHUB_TEAM não definido. Configure com: export GITHUB_TEAM=\"team_name\""
    exit 1
fi

# Verificar parâmetros
if [ $# -lt 2 ]; then
    echo "❌ Uso: $0 \"título do PR\" \"descrição do PR\" [tipo]"
    echo ""
    echo "Tipos disponíveis:"
    echo "  - feature (padrão)"
    echo "  - bugfix"
    echo "  - refactor"
    echo "  - hotfix"
    echo ""
    echo "Exemplo básico:"
    echo "  $0 \"🔐 Implementa autenticação JWT\" \"Implementa sistema JWT substituindo sessions\""
    echo ""
    echo "Configuração via variáveis de ambiente:"
    echo "  export MAIN_BRANCH=\"develop\"        # Obrigatório"
    echo "  export GITHUB_TEAM=\"outro-time/dev\"  # Obrigatório"
    echo "  $0 \"título\" \"descrição\" \"tipo\""
    echo ""
    echo "Configurações atuais:"
    echo "  - Branch base: $MAIN_BRANCH"
    echo "  - Time reviewer: $GITHUB_TEAM"
    exit 1
fi

PR_TITLE="$1"
PR_DESCRIPTION="$2"
PR_TYPE="${3:-feature}"

# Mapear tipos para checkbox
case $PR_TYPE in
    "feature")
        TYPE_SECTION="## Tipo
- [x] Nova Funcionalidade
- [ ] Correção de Bug
- [ ] Refatoração
- [ ] Hotfix"
        ;;
    "bugfix")
        TYPE_SECTION="## Tipo
- [ ] Nova Funcionalidade
- [x] Correção de Bug
- [ ] Refatoração
- [ ] Hotfix"
        ;;
    "refactor")
        TYPE_SECTION="## Tipo
- [ ] Nova Funcionalidade
- [ ] Correção de Bug
- [x] Refatoração
- [ ] Hotfix"
        ;;
    "hotfix")
        TYPE_SECTION="## Tipo
- [ ] Nova Funcionalidade
- [ ] Correção de Bug
- [ ] Refatoração
- [x] Hotfix"
        ;;
    *)
        echo "❌ Tipo inválido: $PR_TYPE"
        exit 1
        ;;
esac

# Verificar se GitHub CLI está instalado
if ! command -v gh &> /dev/null; then
    echo "❌ GitHub CLI não encontrado. Instale com: curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg"
    exit 1
fi

# Verificar se está autenticado
if ! gh auth status &> /dev/null; then
    echo "❌ GitHub CLI não autenticado. Execute: gh auth login"
    exit 1
fi

# Verificar se não está na branch MAIN
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" = "$MAIN_BRANCH" ]; then
    echo "❌ Não é possível criar PR a partir da branch $MAIN_BRANCH"
    exit 1
fi

# Obter username do GitHub do usuário atual
GITHUB_USERNAME=$(gh api user --jq .login)

# Criar PR
echo "🚀 Criando Pull Request..."
echo "📝 Título: $PR_TITLE"
echo "🌿 Branch: $CURRENT_BRANCH → $MAIN_BRANCH"
echo "👤 Assignee: $GITHUB_USERNAME"
echo "👥 Reviewers: $GITHUB_TEAM"

PR_BODY="$PR_DESCRIPTION

$TYPE_SECTION"

PR_URL=$(gh pr create \
  --title "$PR_TITLE" \
  --body "$PR_BODY" \
  --base "$MAIN_BRANCH" \
  --head "$CURRENT_BRANCH" \
  --assignee "$GITHUB_USERNAME" \
  --reviewer "$GITHUB_TEAM")

# Capturar informações do PR
PR_NUMBER=$(echo "$PR_URL" | grep -o '[0-9]\+$')
AUTHOR_NAME=$(git config user.name)

echo ""
echo "✅ PR #$PR_NUMBER criado com sucesso!"
echo "🔗 URL: $PR_URL"
echo "👤 Autor: $AUTHOR_NAME"
echo ""
echo "💡 Para notificar a equipe, use:"
echo "   ./docs/recipes/pull_request_recipe/send_slack_message.sh \"$PR_TITLE\" \"$PR_URL\""
