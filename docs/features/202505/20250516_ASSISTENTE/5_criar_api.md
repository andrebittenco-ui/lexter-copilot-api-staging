# Criar API

## Objetivo
- Criar o arquivo `lexter_copilot/services/assistant/api.py`
- Adicionar classes de schemas específicas para os endpoints no arquivo `lexter_copilot/services/assistant/schemas.py`, usando nomenclatura `CreateMessageInput`, etc.
- Criar os endpoints da API
- Conectar o router no `lexter_copilot/handlers/chat_api.py`

## Endpoints a implementar

### Mensagens
- `POST /threads/{thread_id}/messages/{message_id}/feedback` - Adicionar feedback
- `PUT /threads/{thread_id}/messages/{message_id}/status` - Atualizar status de execução
- `PUT /threads/{thread_id}/messages/{message_id}/result` - Atualizar resultado da mensagem
- `GET /threads/{thread_id}/messages/{message_id}` - Obter mensagem específica
- `GET /threads/{thread_id}/messages` - Listar mensagens de uma thread
- `POST /threads/{thread_id}/messages` - Criar nova mensagem

### Threads
- `GET /threads/{thread_id}` - Obter thread específica
- `PUT /threads/{thread_id}` - Atualizar thread (título, status)
- `DELETE /threads/{thread_id}` - Deletar thread e suas mensagens
- `GET /threads` - Listar threads (filtrar por user_id, status, datas)
- `POST /threads` - Criar nova thread

## Instruções de implementação
- Use `UserAuthMiddleware` para autenticação
- Valide `company_id` do contexto de autenticação
- Implemente paginação para endpoints de listagem
- Trate erros com try/except e retorne HTTPExceptions apropriadas
- Para criação de thread com primeira mensagem, use o método batch do CRUD
- Ao atualizar status de mensagem, verifique se a mensagem existe antes
- Implemente validação de parâmetros de entrada
- Nao use prefix nas routes, declare elas completas, pois facilita em buscas futuras

## Ordem dos endpoints
- Defina rotas mais específicas antes das genéricas (ex: `/threads/{thread_id}/messages/{message_id}/feedback` antes de `/threads`)
- Organize por especificidade: mais parâmetros → menos parâmetros → endpoints genéricos
- Para mesma especificidade, use ordem: GET, POST, PUT, DELETE

## Arquivos relacionados:
- Contexto em `docs/features/20250516_ASSISTENTE/0_ideia_inicial.md`
- Arquivos ja criados:
    - `lexter_copilot/services/assistant/schemas.py`
    - `lexter_copilot/services/assistant/crud.py`
- Arquivo de referencia: `lexter_copilot/api/applicant_config.py`
    - Use a mesma autenticacao `UserAuthMiddleware`
