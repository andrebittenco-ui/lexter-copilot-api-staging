# Pull Request - Instruções Simplificadas

<!--
IMPORTANTE: Mantenha todos os exemplos GENÉRICOS e sem nomes específicos
para não enviesar ou influenciar as pessoas. Use placeholders como [AUTOR],
[DESCRIÇÃO], etc. ao invés de nomes reais ou exemplos muito específicos.
-->

## ⚙️ Configuração

### Configurações Globais

**Valores padrão** utilizados pelos scripts (podem ser sobrescritos):

```bash
# Informações do Repositório
MAIN_BRANCH="staging"
GITHUB_TEAM="lexter-ai/data"

# Slack
SLACK_CHANNEL="laas-tech"

# AWS
AWS_REGION="us-east-1"
SNS_TOPIC_ARN="arn:aws:sns:us-east-1:216495393214:aws-alerts-alertas-data-staging"
```

### Sobrescrevendo Configurações

Os scripts aceitam variáveis de ambiente para sobrescrever as configurações padrão:

```bash
# Exemplo: usar branch e equipe diferentes
export MAIN_BRANCH="develop"
export GITHUB_TEAM="outro-time/dev"

# Exemplo: usar canal Slack diferente
export SLACK_CHANNEL="outro-canal"

# Exemplo: usar configuração AWS diferente
export AWS_REGION="us-west-2"
export SNS_TOPIC_ARN="arn:aws:sns:us-west-2:123456789:outro-topic"
```

**Importante**: Estas variáveis de ambiente têm precedência sobre os valores padrão definidos nos scripts.

## 🔍 PASSOS OBRIGATÓRIOS

### 0. Verificar Branch e Preparar Mudanças

#### Verificar Branch Atual

```bash
# Verificar se está na branch $MAIN_BRANCH
git branch --show-current
```

**Se estiver na branch `$MAIN_BRANCH`:**

#### Revisar Mudanças em $MAIN_BRANCH

```bash
# Revisar todas as mudanças não commitadas
git diff

# Listar arquivos alterados
git status --porcelain | head -10
```

**Obrigatório:** Leia ao menos os 5 principais arquivos alterados para entender o PROBLEMA e IMPACTO.

#### Criar Nova Branch

```bash
# Criar branch seguindo convenção:
# feat/     - nova funcionalidade
# fix/      - correção de bug
# refactor/ - refatoração
# hotfix/   - correção urgente
# chore/    - tarefas de manutenção

git checkout -b [TIPO]/[DESCRIÇÃO-CONCISA]
```

**Exemplos de nomes de branch:**

- `feat/[NOME-DA-FUNCIONALIDADE]`
- `fix/[NOME-DO-BUG]`
- `refactor/[NOME-DA-REFATORACAO]`
- `hotfix/[NOME-DA-CORRECAO-URGENTE]`

#### Commit das Mudanças

```bash
# Adicionar arquivos (staged)
git add .

# OU adicionar arquivos específicos
git add path/to/file1.py path/to/file2.py

# Commit seguindo convenção
git commit -m "[TIPO]: [DESCRIÇÃO CONCISA]

[DESCRIÇÃO DETALHADA - OPCIONAL]
[REFERÊNCIAS - OPCIONAL]"
```

**Convenções de Commit:**

- `feat:` - nova funcionalidade
- `fix:` - correção de bug
- `refactor:` - refatoração de código
- `docs:` - mudanças em documentação
- `test:` - adição/correção de testes
- `chore:` - tarefas de manutenção

**Exemplos de mensagens:**

```bash
git commit -m "[TIPO]: [DESCRIÇÃO CONCISA]

[DETALHES DA IMPLEMENTAÇÃO]
[IMPACTO/BENEFÍCIO]"

git commit -m "[TIPO]: [DESCRIÇÃO DO PROBLEMA CORRIGIDO]"

git commit -m "[TIPO]: [DESCRIÇÃO DA REFATORAÇÃO E MOTIVO]"
```

**Para múltiplos commits:**

```bash
# Commit por funcionalidade/área
git add [ARQUIVO-SCHEMA]
git commit -m "[TIPO]: [DESCRIÇÃO DA MUDANÇA NO SCHEMA]"

git add [ARQUIVO-SERVICE]
git commit -m "[TIPO]: [DESCRIÇÃO DA MUDANÇA NO SERVICE]"

git add [ARQUIVO-ROUTE]
git commit -m "[TIPO]: [DESCRIÇÃO DA MUDANÇA NA ROTA]"
```

### 1. Revisar Mudanças Finais

```bash
# Revisar todas as mudanças da branch
git diff $MAIN_BRANCH

# Listar arquivos alterados
git diff --name-only $MAIN_BRANCH | head -10
```

### 2. Criar Pull Request

```bash
./docs/recipes/pull_request_recipe/create_pr.sh "TÍTULO" "DESCRIÇÃO" "TIPO"
```

**Parâmetros:**

- `TÍTULO`: Emoji + descrição concisa
- `DESCRIÇÃO`: PROBLEMA + SOLUÇÃO + IMPACTO (2-4 frases)
- `TIPO`: `feature` | `bugfix` | `refactor` | `hotfix`

**Automático:**

- **Assignee**: Você será automaticamente definido como responsável
- **Reviewers**: Team `lexter-ai/tech` será adicionado para revisão

### 3. Notificar Equipe

```bash
# Notificação básica (sem PR URL)
python3 docs/recipes/pull_request_recipe/slack_notifier.py "MENSAGEM" "CANAL_SLACK"

# Notificação com PR URL
python3 docs/recipes/pull_request_recipe/slack_notifier.py "MENSAGEM" "CANAL_SLACK" "PR_URL"
```

**Parâmetros:**

- `MENSAGEM`: Descrição da mudança com autor e contexto
- `CANAL_SLACK`: Nome do canal (sem #, ex: "laas-tech", "alertas")
- `PR_URL`: URL do PR (opcional)

**Diretrizes para mensagem:**

- **Tom**: Business casual, profissional mas descontraído
- **Estrutura**: @Autor + resumo da mudança + chamada para review
- **Emojis**: Use com moderação, principalmente na chamada final
- **Menções**: Use `@nome` para mencionar pessoas
- **Formatação**: Use backticks para destacar entidades técnicas
- **Chamada final**: Use humor com referências culturais (séries/filmes)

**Exemplos de uso:**

```bash
# Exemplo básico
python3 docs/recipes/pull_request_recipe/slack_notifier.py "@[AUTOR] implementou [FUNCIONALIDADE] - [BENEFÍCIO]! 🔐 [CHAMADA-HUMOR]" "[CANAL]"

# Exemplo com PR URL
python3 docs/recipes/pull_request_recipe/slack_notifier.py "@[AUTOR] corrigiu [TIPO-BUG] - [RESULTADO]! 🚀 [REFERÊNCIA-HUMOR]" "[CANAL]" "[PR_URL]"

# Usando canal configurado por variável de ambiente
python3 docs/recipes/pull_request_recipe/slack_notifier.py "@[AUTOR] refatorou [MÓDULO]" "$SLACK_CHANNEL" "$PR_URL"
```

**Configuração AWS:**

O script requer credenciais AWS configuradas:

```bash
# Configurar credenciais (se não estiver no devcontainer)
aws configure

# OU usar variáveis de ambiente
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
```

**Variáveis de ambiente opcionais:**

```bash
# Sobrescrever região AWS (padrão: us-east-1)
export AWS_REGION="us-west-2"

# Sobrescrever SNS Topic ARN
export SNS_TOPIC_ARN="arn:aws:sns:us-west-2:123456789:outro-topic"
```

## 📝 Padrão de Descrição

**Estrutura obrigatória:**

- **Resumo**: Descrição concisa da mudança e seu propósito
- **Principais mudanças**: Lista bullet com mudanças específicas
- **Seção Tipo**: Checkbox com tipo da mudança

**Formatação visual:**

- Use `backticks` para destacar paths, arquivos, funções e entidades
- Use quotes para strings e valores específicos
- Organize mudanças por categoria (schema, endpoints, funcionalidades)

**Exemplo completo:**

```bash
./docs/recipes/pull_request_recipe/create_pr.sh \
  "[EMOJI] [TÍTULO-CONCISO-DA-MUDANÇA]" \
  "[RESUMO-DO-QUE-FOI-IMPLEMENTADO]. [DESCRIÇÃO-DO-PROBLEMA-RESOLVIDO]. [BENEFÍCIO-OBTIDO].

Principais mudanças:
- [MUDANÇA-1-COM-ENTIDADES-DESTACADAS]
- [MUDANÇA-2-COM-ENTIDADES-DESTACADAS]
- [MUDANÇA-3-COM-ENTIDADES-DESTACADAS]
- [MUDANÇA-4-COM-ENTIDADES-DESTACADAS]

## Tipo
- [x] [TIPO-DA-MUDANÇA]" \
  "[TIPO-SLUG]"
```

## 🚀 Fluxo Completo

```bash
# 0. (Opcional) Configurar variáveis de ambiente se necessário
# export MAIN_BRANCH="develop"
# export GITHUB_TEAM="outro-time/dev"
# export SLACK_CHANNEL="outro-canal"

# 1. Verificar branch e preparar mudanças
git branch --show-current
# Se estiver na branch principal:
git diff  # revisar mudanças
git checkout -b [TIPO]/[DESCRIÇÃO-CONCISA]
git add .
git commit -m "[TIPO]: [DESCRIÇÃO CONCISA]"

# 2. Revisar mudanças finais
git diff $MAIN_BRANCH

# 3. Criar PR e capturar URL
PR_URL=$(./docs/recipes/pull_request_recipe/create_pr.sh "TÍTULO" "DESCRIÇÃO" "TIPO" | grep -o 'https://.*')

# 4. Notificar equipe
AUTHOR_NAME=$(git config user.name)
python3 docs/recipes/pull_request_recipe/slack_notifier.py "@$AUTHOR_NAME implementou [DESCRIÇÃO-CURTA] - [CHAMADA-HUMOR]" "$SLACK_CHANNEL" "$PR_URL"
```

## ✅ Checklist

1. **Branch verificada** - confirmado se está em `$MAIN_BRANCH`
2. **Mudanças revisadas** em $MAIN_BRANCH com `git diff`
3. **Nova branch criada** seguindo convenção `[tipo]/[descrição]`
4. **Commits realizados** seguindo boas práticas e convenções
5. **git diff $MAIN_BRANCH** executado para revisão final
6. **Principais arquivos lidos** e contexto entendido
7. **Descrição estruturada** com resumo + principais mudanças + tipo
8. **Formatação visual** com `backticks` para paths/entidades e quotes para valores
9. **Título tem emoji relevante**
10. **Assignee e reviewers configurados automaticamente**
11. **Slack notificado** com mensagem clara e humor apropriado
12. **Credenciais AWS configuradas** para envio de notificações

## 📂 Scripts Necessários

- `docs/recipes/pull_request_recipe/create_pr.sh` - Cria o pull request
- `docs/recipes/pull_request_recipe/slack_notifier.py` - Envia notificação Slack diretamente
