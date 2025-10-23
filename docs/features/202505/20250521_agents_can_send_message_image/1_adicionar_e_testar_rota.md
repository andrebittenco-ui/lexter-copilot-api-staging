# Adição de Suporte para Envio de Imagens em Mensagens

## Objetivo
Implementar a funcionalidade que permite aos agentes enviar mensagens de WhatsApp com anexos de imagem através da API do BSP Server.

## Arquivos relevantes

- `docs/features/20250521_agents_can_send_message_image/0_planejamento.md`
- `lexter_copilot/external_services/bsp_server/schemas/message.py`
- `lexter_copilot/external_services/bsp_server/api_client.py` (Criar funcao aqui)
- `lexter_copilot/agents/communication/whatsapp_internal/v4/tools.py`
- `lexter_copilot/agents/communication/whatsapp_internal/v4/__init__.py`

## Considerações Importantes
- Manter compatibilidade com código existente
- Implementar validações adequadas para os diferentes tipos de mídia
- Garantir que a documentação da API seja atualizada
- Adicionar testes para verificar o funcionamento correto da nova funcionalidade
