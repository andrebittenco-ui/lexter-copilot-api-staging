# Job Follow-up para Casos em Instrução

Arquivo: `lexter_copilot/jobs/fup_administrative_case_proceedings/lambda_handler.py`

## Configuração
- **Frequência**: A cada 15 minutos (seguindo boas práticas)
- **Horário**: 7h às 23h horário de Brasília (10h às 02h UTC)
- **Execução distribuída**: Para evitar sobrecarga no início do horário comercial

## Feature Flag
- `FUP_ADMINISTRATIVE_CASE_PROCEEDINGS`

## Filtros de Busca
- **Lead stage**: `LeadStage.EM_INSTRUCAO_CASO_ADMINISTRATIVO`
- **Chat mode**: `ChatMode.AI`
- **Batch size**: 100
- **Indexação**: Otimizada para campos mais acessados (conforme boas práticas)

## Condições para Envio
- **Última mensagem**: > 24 horas atrás
- **Agent name**: `Ask Docs to Client Agent`

## Execução
- **Step Function**: `cfg.CHAT_WORKER_STT_MCH_ARN`
- **Skill ID**: `whatsapp_chat`
- **Platform**: `whatsapp`
- **Source**: `job_fup_administrative_case_proceedings`

## Principais Funções
- `get_eligible_chats()` - Busca e filtra chats elegíveis
- `process_eligible_chats()` - Processa lista de chats
- `start_whatsapp_execution()` - Inicia execução via step function
- `create_process_skill_input()` - Cria payload para execução

## Dependências
- `bsp_server_client.get_all_company_chats_with_filters()`
- `ProcessSkillInput`, `HeaderArgs` schemas
- `LeadStage`, `ChatMode` enums
- AWS Step Functions client

## Arquivos Relacionados

- `lexter_copilot/external_services/bsp_server/api_client.py` - Métodos BSP Server
- `lexter_copilot/external_services/bsp_server/schemas/chat.py` - Schemas e enums
- `lexter_copilot/external_services/clients.py` - Cliente BSP Server
- `lexter_copilot/handlers/chat_worker.py`
- `lexter_copilot/agents/whatsapp_internal/abandonment_classification/v1/process_abandoned_chats.py`
- `lexter_copilot/agents/communication/whatsapp_internal/v4/__init__.py`
- `lexter_copilot/agents/communication/whatsapp_internal/v4/agents.py`
- `lexter_copilot/router.py`
