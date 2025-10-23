# Objetivo:
Ajustar a tool disqualify_and_escalate em tools.py

## Instruções:
- Extrair claim do kwargs usando `kwargs.get("kwargs", {}).get("claim")`
- Adicionar logs informativos no início da função
- Abandonar o claim usando `laas_client.abandon_claim(claim_id=claim.id, reason="DESQUALIFICADO")`
- Enviar mensagem final ao cliente usando `laas_client.send_message()`
- Enviar notificação Slack se claim não estiver em SCREENING
- Retornar `ToolResultType.NO_FURTHER_ACTION` com `NoFurtherActionResult`

## Arquivos relacionados:
- docs/features/20250607_TOOL_NO_FURTHER_ACTIONS/0_REQUISITOS.md
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/tools.py
- lexter_copilot/agents/communication/laas_whatsapp_internal/v1/__init__.py
- lexter_copilot/external_services/laas_core/schemas/claims.py
- lexter_copilot/external_services/laas_core/api_client.py
