# Objetivo:
Atualizar a função prepare_failure_output no __init__.py

## Contexto:
A função `prepare_failure_output` é chamada quando há falhas no sistema (ex: limite de tentativas de tool audit ou mensagens repetidas atingido). Atualmente ela cria uma `InvokeLawyerAction` para transferir o caso, mas deveria executar as ações diretamente.

## Instruções:
1. **Analisar o uso atual** da função `prepare_failure_output` no código para entender quando ela é chamada
2. **Ajustar a implementação** para executar as ações diretamente:
   - Manter logs informativos existentes
   - **NÃO enviar mensagem ao cliente** - falhas do sistema não devem gerar mensagens para o usuário
   - Enviar alerta grave no Slack para notificar sobre a falha crítica do sistema
   - Atualizar status do claim se necessário
   - Retornar `ProcessSkillOutput` com `success=False` mas sem payload de ação (já que as ações foram executadas)
   - Manter o padrão de billable=False para falhas

## Considerações especiais:
- Esta função é diferente das tools normais - ela é um método de fallback para falhas do sistema
- Não precisa seguir exatamente o padrão `ToolResultType.NO_FURTHER_ACTION` das tools
- Foco em alertar internamente sobre a falha sem impactar o usuário final
- O alerta Slack deve ser classificado como grave/crítico para garantir atenção imediata

## Arquivos relacionados:
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/__init__.py
- docs/features/20250607_TOOL_NO_FURTHER_ACTIONS/0_REQUISITOS.md
