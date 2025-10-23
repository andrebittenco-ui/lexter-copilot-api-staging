# Release Branch - Instruções

<!--
IMPORTANTE: Mantenha todos os exemplos GENÉRICOS e sem nomes específicos
para não enviesar ou influenciar as pessoas. Use placeholders como [AUTOR],
[DESCRIÇÃO], etc. ao invés de nomes reais ou exemplos muito específicos.
-->

## 🚀 FLUXO RELEASE (Staging → Main)

**Para releases de staging → main:**

### ⚙️ Configurações para Release

**Valores específicos para release** (diferentes do fluxo normal):

```bash
# Branch de destino para release
MAIN_BRANCH="main"
GITHUB_TEAM="lexter-ai/tech"

# Slack (mesmo canal padrão)
SLACK_CHANNEL="laas-tech"

# AWS (mesmas configurações padrão)
AWS_REGION="us-east-1"
SNS_TOPIC_ARN="arn:aws:sns:us-east-1:216495393214:aws-alerts-alertas-data-staging"
```

### 0. Verificar Estado e Criar Branch de Release

```bash
# 1. Verificar se está em staging
git branch --show-current

# 2. Revisar o que será incluído no release
git diff --name-only main | head -15
git log --oneline main..staging | head -10

# 3. Criar branch de release com data yyyymmdd
git checkout -b release/YYYYMMDD

# 4. Push da branch para o repositório
git push -u origin release/YYYYMMDD
```

**Convenção de nomes:**
- `release/YYYYMMDD` - onde YYYY é ano, MM é mês, DD é dia
- Exemplos: `release/20250730`, `release/20251225`

### 1. Revisar Mudanças do Release

```bash
# Revisar todas as mudanças que serão incluídas no release
git diff main

# Listar arquivos alterados vs main
git diff --name-only main | head -15

# Ver commits incluídos no release
git log --oneline main..HEAD | head -15
```

**Obrigatório:** Leia ao menos os 5 principais arquivos alterados para entender o ESCOPO e IMPACTO do release.

### 2. Criar Pull Request para Main

```bash
# Configurar para criar PR contra main
export MAIN_BRANCH="main"
export GITHUB_TEAM="lexter-ai/tech"

# Criar PR contra main
./docs/recipes/pull_request_recipe/create_pr.sh "TÍTULO" "DESCRIÇÃO" "TIPO"
```

**Parâmetros específicos para release:**

- `TÍTULO`: 🚀 Release YYYY.MM.DD - [RESUMO-PRINCIPAIS-FEATURES]
- `DESCRIÇÃO`: Lista das principais features/fixes incluídas no release
- `TIPO`: `feature` (usar feature para releases, pois "release" não é suportado pelo script)
- `MAIN_BRANCH=main`: Define main como branch de destino (ao invés de staging)

**Estrutura obrigatória da descrição:**

```
Release contendo as principais features desenvolvidas em staging durante [PERÍODO].

Principais mudanças incluídas:
- **[CATEGORIA-1]**: [DESCRIÇÃO-CONCISA-DA-MUDANÇA]
- **[CATEGORIA-2]**: [DESCRIÇÃO-CONCISA-DA-MUDANÇA]
- **[CATEGORIA-3]**: [DESCRIÇÃO-CONCISA-DA-MUDANÇA]
- **[CATEGORIA-4]**: [DESCRIÇÃO-CONCISA-DA-MUDANÇA]

Esta release consolida o trabalho realizado na branch staging e está pronta para deploy em produção.
```

### 3. Notificar Equipe sobre Release

```bash
# Notificação específica para release
python3 docs/recipes/pull_request_recipe/slack_notifier.py "@[AUTOR] abriu release [DATA] para main - [PRINCIPAIS-FEATURES]! 🚀 [CHAMADA-REVIEW]" "$SLACK_CHANNEL" "$PR_URL"
```

**Diretrizes para mensagem de release:**

- **Tom**: Professional mas entusiasmado (é um release!)
- **Estrutura**: @Autor + "abriu release" + data + resumo + chamada de ação
- **Emojis**: 🚀 obrigatório para releases
- **Chamada final**: Use humor relacionado a deploy/lançamento

**Exemplos de chamadas finais para release:**
- "Hora do deploy galera, vamos revisar essa belezura!"
- "Release pronto para decolar! 🛫"
- "É hoje que fazemos história! Bora revisar?"
- "Deploy time! Que comecem os reviews!"

### 4. Exemplo Completo

```bash
# Data: 30/07/2025 = 20250730
git branch --show-current  # Verificar se está em staging
git diff --name-only main | head -15  # Revisar mudanças
git log --oneline main..staging | head -10  # Ver commits

# Criar branch de release
git checkout -b release/20250730
git push -u origin release/20250730

# Configurar para criar PR contra main
export MAIN_BRANCH="main"
export GITHUB_TEAM="lexter-ai/tech"

# Criar PR para main
PR_URL=$(./docs/recipes/pull_request_recipe/create_pr.sh \
  "🚀 Release 2025.07.30 - [PRINCIPAIS-FEATURES]" \
  "Release contendo as principais features desenvolvidas em staging durante julho de 2025.

Principais mudanças incluídas:
- **[CATEGORIA-1]**: [DESCRIÇÃO-CONCISA]
- **[CATEGORIA-2]**: [DESCRIÇÃO-CONCISA]
- **[CATEGORIA-3]**: [DESCRIÇÃO-CONCISA]
- **[CATEGORIA-4]**: [DESCRIÇÃO-CONCISA]

Esta release consolida o trabalho realizado na branch staging e está pronta para deploy em produção." \
  "feature" | grep -o 'https://.*')

# Notificar equipe
AUTHOR_NAME=$(git config user.name)
python3 docs/recipes/pull_request_recipe/slack_notifier.py \
  "@$AUTHOR_NAME abriu release 2025.07.30 para main - [RESUMO-FEATURES]! 🚀 Hora do deploy galera, vamos revisar essa belezura!" \
  "$SLACK_CHANNEL" \
  "$PR_URL"
```

## ⚠️ Importantes Diferenças do Fluxo Normal

### Para Releases:
- **Branch base**: `main` (ao invés de `staging`)
- **Comparação**: `git diff main` (ao invés de `git diff staging`)
- **Tipo**: `feature` para releases (script não suporta "release")
- **Naming**: `release/YYYYMMDD` (ao invés de `feat/`, `fix/`, etc.)
- **Reviewers**: `lexter-ai/tech` (equipe completa para releases)
- **Slack**: Tom mais entusiasmado, menção a deploy

### Para PRs Normais:
- **Branch base**: `staging`
- **Comparação**: `git diff staging`
- **Tipo**: `feature`, `bugfix`, `refactor`, `hotfix`
- **Naming**: `feat/`, `fix/`, `refactor/`, `hotfix/`
- **Reviewers**: `lexter-ai/data` (equipe padrão)
- **Slack**: Tom business casual normal

## ✅ Checklist Release

1. **Branch verificada** - confirmado se está em `staging`
2. **Mudanças revisadas** vs `main` com `git diff main`
3. **Commits revisados** com `git log --oneline main..staging`
4. **Branch de release criada** seguindo convenção `release/YYYYMMDD`
5. **Push realizado** para repositório remoto
6. **Variáveis configuradas** `MAIN_BRANCH="main"` e `GITHUB_TEAM="lexter-ai/tech"`
7. **Principais arquivos lidos** e escopo do release entendido
8. **Descrição estruturada** com resumo + principais mudanças por categoria
9. **Título tem emoji 🚀** e data no formato YYYY.MM.DD
10. **Assignee e reviewers configurados** automaticamente
11. **Slack notificado** com mensagem entusiasmada sobre release
12. **Credenciais AWS configuradas** para envio de notificações

## 📂 Scripts Necessários

- `docs/recipes/pull_request_recipe/create_pr.sh` - Cria o pull request
- `docs/recipes/pull_request_recipe/slack_notifier.py` - Envia notificação Slack

## 🔄 Pós-Release

Após merge do release em `main`:

1. **Sincronizar staging** com as mudanças de `main` (se houver)
2. **Monitorar deploy** em produção
3. **Comunicar conclusão** para stakeholders
4. **Arquivar branch** de release (opcional)

```bash
# Opcional: deletar branch de release após merge
git branch -d release/YYYYMMDD
git push origin --delete release/YYYYMMDD
```
