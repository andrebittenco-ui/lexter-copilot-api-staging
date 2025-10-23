# Chat History Functions

Este módulo fornece funções para gerenciar o histórico de chat entre o sistema e os usuários.

## Funções Implementadas

### 1. `load_chat_history_from_file(file_path: str) -> Optional[ChatHistory]`

**Descrição**: Carrega o histórico de chat de um arquivo JSON.

**Parâmetros**:
- `file_path`: Caminho para o arquivo JSON contendo o histórico de chat

**Retorna**:
- `ChatHistory`: Objeto com o histórico de chat ou `None` se o arquivo não existir ou for inválido

**Exemplo de uso**:
```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import load_chat_history_from_file

chat_history = load_chat_history_from_file("chat_histories/chat_history_123456_SCREENING_20250307_121530.json")
if chat_history:
    print(f"Carregado histórico com {len(chat_history.laas_messages)} mensagens")
```

### 2. `save_chat_history_to_file(chat_history: ChatHistory, claim_id: str, stage: ClaimStage) -> str`

**Descrição**: Salva o histórico de chat em um arquivo JSON.

**Parâmetros**:
- `chat_history`: Objeto ChatHistory para salvar
- `claim_id`: ID do claim (usado no nome do arquivo)
- `stage`: Estágio atual do claim (usado no nome do arquivo)

**Retorna**:
- `str`: Caminho para o arquivo criado

**Exemplo de uso**:
```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import save_chat_history_to_file
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage

file_path = save_chat_history_to_file(chat_history, "123456", ClaimStage.SCREENING)
print(f"Histórico salvo em: {file_path}")
```

### 3. `post_chat_history_to_laas(chat_history: ChatHistory, claim_id: str, stage: ClaimStage) -> None`

**Descrição**: Envia o histórico de chat para a API LAAS Core.

**Parâmetros**:
- `chat_history`: Objeto ChatHistory com mensagens para enviar
- `claim_id`: ID do claim para enviar as mensagens
- `stage`: Estágio atual para atualizar

**Retorna**:
- `None`

**Exemplo de uso**:
```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import post_chat_history_to_laas
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage

post_chat_history_to_laas(chat_history, "123456", ClaimStage.SCREENING)
```

### 4. `create_chat_history_from_claim(claim_id: str, stage: ClaimStage) -> ChatHistory`

**Descrição**: Cria um objeto ChatHistory a partir de um claim ID, buscando dados da API LAAS.

**Parâmetros**:
- `claim_id`: ID do claim para buscar dados
- `stage`: Estágio atual do claim

**Retorna**:
- `ChatHistory`: Objeto com dados atuais do claim

**Exemplo de uso**:
```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import create_chat_history_from_claim
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage

chat_history = create_chat_history_from_claim("123456", ClaimStage.SCREENING)
print(f"Criado histórico com {len(chat_history.laas_messages)} mensagens")
```

## Estrutura do ChatHistory

```python
class ChatHistory(BaseModel):
    claim_id: str
    stage: ClaimStage
    claim: Claim
    laas_messages: List[LaasMessage]
    claim_config: ClaimConfig
    created_at: datetime = Field(default_factory=datetime.now)
```

## Formato do Arquivo JSON

Os arquivos são salvos no formato:
```
chat_histories/chat_history_{claim_id}_{stage}_{timestamp}.json
```

Exemplo: `chat_histories/chat_history_123456_SCREENING_20250307_121530.json`

## Exemplo Completo de Uso

```python
from lexter_copilot.agents.communication.laas_whatsapp_internal.run_claim.history import (
    create_chat_history_from_claim,
    save_chat_history_to_file,
    load_chat_history_from_file,
    post_chat_history_to_laas
)
from lexter_copilot.external_services.laas_core.schemas.claims import ClaimStage

# 1. Criar histórico de chat a partir de um claim
claim_id = "6851e398488f52e37cf3a052"
stage = ClaimStage.SCREENING

chat_history = create_chat_history_from_claim(claim_id, stage)

# 2. Salvar em arquivo
file_path = save_chat_history_to_file(chat_history, claim_id, stage)

# 3. Carregar do arquivo
loaded_history = load_chat_history_from_file(file_path)

# 4. Enviar para LAAS (se necessário)
# post_chat_history_to_laas(chat_history, claim_id, stage)
```

## Notas Importantes

- Os arquivos são salvos na pasta `chat_histories/` que é criada automaticamente
- As mensagens que já existem no LAAS são ignoradas no `post_chat_history_to_laas`
- O formato JSON é compatível com serialização Pydantic
- Logs são gerados para todas as operações importantes
