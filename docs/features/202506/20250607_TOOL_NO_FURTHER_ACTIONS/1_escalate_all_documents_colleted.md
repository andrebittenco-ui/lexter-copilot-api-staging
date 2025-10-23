# Objetivo:
Ajustar a tool escalate_all_documents_colleted em tools.py

## Instruções:
- Extrair claim do kwargs usando `kwargs.get("kwargs", {}).get("claim")`
- Adicionar logs informativos no início da função
- Enviar mensagem final ao cliente usando `laas_client.send_message()` informando que todos os documentos foram coletados
- Enviar notificação Slack para o canal de ações necessárias indicando que há uma ação requerida pois todos os documentos já foram coletados
- Retornar `ToolResultType.NO_FURTHER_ACTION` com `NoFurtherActionResult` em vez de `ToolResultType.LAWYER_ACTION`
- Manter o summary_text para histórico mas não usar InvokeLawyerAction

## Arquivos relacionados:
- docs/features/20250607_TOOL_NO_FURTHER_ACTIONS/0_REQUISITOS.md
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/tools.py
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/__init__.py
- lexter_copilot/external_services/laas_core/schemas/claims.py
- lexter_copilot/external_services/laas_core/api_client.py
