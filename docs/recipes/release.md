## Criando uma Release

1. Garanta que está na branch de staging e main atualizada

2. Crie uma branch de release com nome release/yyyy-mm-dd

3. Veja o diff entre a branch de staging e main

4. Se houver diferenças:
   - Faça o merge da branch de staging para a branch de release

5. Se não houver diferenças:
   - Faça o merge da branch de main para a branch de release

6. Para abrir o PR de release:

   a. Configure as variáveis de ambiente:
      ```
      export MAIN_BRANCH="main" && export GITHUB_TEAM="lexter-ai/data"
      ```

   b. Crie o PR usando:
      ```
      ./docs/recipes/pull_request_recipe/create_pr.sh "🚀 Release YYYY-MM-DD" "Release de produção YYYY-MM-DD" "feature"
      ```

   c. Notifique a equipe:
      ```
      python3 docs/recipes/pull_request_recipe/slack_notifier.py "@[AUTOR] criou release [DATA] - 🚀 [CHAMADA-HUMOR]" "$SLACK_CHANNEL" "$PR_URL"
      ```
