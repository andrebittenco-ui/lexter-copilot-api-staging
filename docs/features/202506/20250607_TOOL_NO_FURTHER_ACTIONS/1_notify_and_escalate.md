# Objetivo:
Ajustar a tool notify_and_escalate em tools.py

## Instruções:
1. **Primeiro, ler o arquivo de agents** (`lexter_copilot/agents/communication/laas_whatsapp_internal/v1/agents.py`) para entender quais agents usam esta tool e o contexto de uso
2. **Analisar o uso atual** da tool `notify_and_escalate` no código para entender quando ela é chamada
3. **Ajustar a implementação** baseado no contexto dos agents:
   - Extrair claim do kwargs usando `kwargs.get("kwargs", {}).get("claim")`
   - Adicionar logs informativos no início da função
   - Enviar mensagem final ao cliente usando `laas_client.send_message()`
   - Enviar notificação Slack para o canal de ações necessárias
   - Retornar `ToolResultType.NO_FURTHER_ACTION` com `NoFurtherActionResult` em vez de `ToolResultType.LAWYER_ACTION`
   - Manter o summary_text para histórico mas não usar InvokeLawyerAction

## Arquivos relacionados:
- docs/features/20250607_TOOL_NO_FURTHER_ACTIONS/0_REQUISITOS.md
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/tools.py
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/agents.py
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/__init__.py
- lexter_copilot/external_services/laas_core/schemas/claims.py
- lexter_copilot/external_services/laas_core/api_client.py
