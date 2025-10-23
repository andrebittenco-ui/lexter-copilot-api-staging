# Criar CRUD

## Objetivo
- Criar as operações CRUD para as entidades do assistente

## Instrucoes
- Leia os arquivos relacionados
- Use a tabela nova criada `assistant_table`
- Escreva o arquivo CRUD
    - Mantenha a organizacao do arquivo, na ordem logica
    - Por entidade (macro para micro)
    - Para cada entidade, na ordem GETs > POSTs > PUTs > DELETEs
    - Siga o ARquivo de referencia como exemplo
- Ajuste os schemas para paginacao, caso necessario
- Use apenas oneliner docstrings

## Padrões para funções
- Para funções GET MANY:
  - Implementar paginação usando DynamoDBResponse
  - Ordenar em ordem decrescente por padrão (ScanIndexForward=False na query)
  - Permitir filtragem de campos específicos
  - Considerar que Response.Items não pode ser validado como modelo quando filtramos campos

## Funcões a serem criadas:
- Thread Operations:
  - `get_threads`: Retrieve threads for a company with optional filters
  - `get_thread`: Retrieve a specific thread
  - `create_thread`: Create a new thread
  - `update_thread`: Update thread properties
  - `delete_thread`: Delete a thread

- ThreadMessage Operations:
  - `get_thread_message`: Retrieve a specific message
  - `get_thread_messages`: Retrieve messages in a thread for a company
  - `create_thread_message`: Create a new message in a thread
  - `update_message_execution_status`: Update message execution status
  - `update_message_result`: Update message result data
  - `add_message_feedback`: Add feedback to a message
  - `delete_thread_message`: Delete a message

- Batch Operations:
  - `create_thread_with_first_message`: Create thread with initial user message
  - `delete_thread_and_messages`: Delete thread and all its messages


## Arquivos relacionados:
- Contexto em `docs/features/20250516_ASSISTENTE/0_ideia_inicial.md`
- Criar o arquivo `lexter_copilot/services/assistant/crud.py`
- Arquivos ja criados:
    - `lexter_copilot/services/assistant/keys.py`
    - `lexter_copilot/services/assistant/schemas.py`
- Arquivo de referencia: `lexter_copilot/crud/messages.py`
    - Vide que ao final, depois do if name == main, tem um exemplo para rodar tudo e ver cada operacao funcionando em uma sessao iterativa.
- Arquivos base da tabela:
    - `lexter_copilot/crud/base.py`
    - `lexter_copilot/constants.py`
    - `lexter_copilot/core/database.py`
    - `lexter_copilot/core/config.py`
    - `lexter_copilot/schemas/base.py` (para `DynamoDBResponse` paginacao)
