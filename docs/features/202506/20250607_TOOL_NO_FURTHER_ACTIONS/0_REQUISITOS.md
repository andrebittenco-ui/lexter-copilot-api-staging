# Objetivo:
Atualizar as tools para que elas executem de fato as alterações, e passem a retornar um ToolResult de No further actions needed

## Contexto:
Agora a execução das ações é feita diretamente pela Lia e não pelo `lexter-whatsapp-server-bsp` ou `legal-core`.

## Instruções Gerais:

### 1. Padrão de Retorno
- Todas as tools que executam ações finais devem retornar `ToolResultType.NO_FURTHER_ACTION`
- Usar `NoFurtherActionResult` como content com uma mensagem descritiva do que foi processado

### 2. Estrutura de Logging
- Adicionar logs informativos no início da função
- Usar formato consistente para logs de debug

### 3. Execução de Ações
- Executar as ações necessárias diretamente na tool (ex: abandon_claim, send_message)
- Enviar notificações Slack quando apropriado
- Verificar condições específicas antes de executar certas ações (ex: stage do claim)

### 4. Tratamento de Parâmetros
- Extrair claim do kwargs usando `kwargs.get("kwargs", {}).get("claim")`
- Validar parâmetros necessários antes de executar ações

### 5. Tratamento de Erros
- Não usar try/except nas tools
- Deixar falhar naturalmente para facilitar debug e identificação de problemas

### 6. Preservação de Interface
- **NUNCA alterar os docstrings das tools** - eles são usados em prompts dos agentes
- **NUNCA alterar os parâmetros de entrada** das tools - mantém compatibilidade com agentes existentes
- Apenas alterar a implementação interna das funções

### 7. Padrão de Notificação Slack
- Usar formato padronizado para mensagens Slack seguindo o padrão do `send_slack_notification.py`
- Estrutura da mensagem:
  ```
  > :emoji: [TIPO] Mensagem principal
  > - Detalhes adicionais (quando necessário)
  > :bust_in_silhouette: Responsável: Nome do responsável
  > :link: <URL|Texto do Link>
  ```
- Tipos de mensagem:
  - `:information_source: [AVISO]` - Para informações gerais
  - `:warning: [ATENÇÃO]` - Para situações que requerem atenção
  - `:rotating_light: [AÇÃO]` - Para situações que requerem ação imediata
  - `:x: [ABANDONO]` - Para casos abandonados
  - `:memo: [INFO]` - Para transferências e mudanças de status
- Incluir sempre que possível:
  - Nome do responsável usando `claim.assignee.name` ou fallback para "Advogado responsável"
  - Link para o chat usando `urls.claim(claim.id)`
  - Resumo ou contexto relevante
