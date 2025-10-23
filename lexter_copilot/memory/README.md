# Memory System

Sistema de memória para agentes de IA que gerencia informações de casos, conversas e configurações.

## 📁 Estrutura

```
lexter_copilot/memory/
├── base.py                 # Classes base e gerenciamento de placeholders
├── enums.py               # MemoryKey enum definitions
├── logger.py              # Logging utilities for memory operations
├── __init__.py            # Module exports and imports
├── README.md              # This documentation
└── pieces/                # Memory piece implementations
    ├── claim.py           # Basic claim information
    ├── claim_cfg.py       # Dynamic claim configurations
    ├── current_date.py    # Current date/time with Brazilian context
    ├── dict_piece.py      # Static dictionary data storage
    ├── laas_messages.py   # Messages history with temporal analysis
    ├── notes.py           # Case notes management
    ├── partner_config.py  # Partner configuration settings
    ├── requester_info.py  # Detailed requester information
    ├── tasks.py           # Tasks and deadline management
    └── thread_messages.py # Assistant thread messages
```

## 🧩 Componentes Principais

### Core Components
- **`ClaimMemoryPiece`**: Informações básicas do caso (benefício, estágio, requerente)
- **`LaasMessagesMemoryPiece`**: Histórico de mensagens com análise temporal
- **`ClaimCfgMemoryPiece`**: Configurações dinâmicas (preferências de áudio, status)
- **`RequesterInfoMemoryPiece`**: Dados detalhados do solicitante
- **`TasksMemoryPiece`**: Tarefas associadas ao caso

### Utility Components
- **`CurrentDateMemoryPiece`**: Data/hora atual com contexto brasileiro
- **`ThreadMessagesMemoryPiece`**: Mensagens de threads do assistant
- **`DictMemoryPiece`**: Dados estáticos em dicionário
- **`DateMemoryPiece`**: Componente para timestamps

## 🔧 Uso Básico

### Inicialização
```python
from lexter_copilot.memory.base import AgentMemory, MemoryKey
from lexter_copilot.memory.laas_messages import LaasMessagesMemoryPiece

# Criar memória
memory = AgentMemory()

# Adicionar componentes
laas_messages = LaasMessagesMemoryPiece(
    partner_id=partner_id,
    claim_id=claim_id
)
memory.pieces[MemoryKey.LAAS_MESSAGES] = laas_messages

# Carregar dados
memory.load_all_pieces()
```

### Acesso a Dados
```python
# Método direto
claim_info = memory.get_piece(MemoryKey.CLAIM).get_info()

# Via propriedades
messages = laas_messages.laas_messages
last_message = laas_messages.last_message
```

## 🎯 Memory Placeholders

Sistema de templates que permite injetar dados de memória em prompts com suporte a parâmetros dinâmicos.

### Sintaxe

#### Básica
```
{{/memory/LAAS_MESSAGES?last_n_messages=20}}
{{/memory/CLAIM_CFG/benefit_classifications}}
```

#### Com Parâmetros
```
{{/memory/LAAS_MESSAGES?last_n_messages=10}}
{{/memory/LAAS_MESSAGES?include_timestamps=false&last_n_messages=5}}
{{/memory/CLAIM_CFG?update_audio_preference=false}}
```

### Tipos de Parâmetros
- **Inteiros**: `count=10` → `{'count': 10}`
- **Booleanos**: `enabled=true` → `{'enabled': True}`
- **Strings**: `name=test` → `{'name': 'test'}`
- **Listas**: `tags=a&tags=b` → `{'tags': ['a', 'b']}`

### Uso dos Placeholders
```python
# Como método da classe AgentMemory (recomendado)
result = memory.replace_memory_placeholders(content)

# Como método de memory piece individual (para testes)
result = individual_piece.replace_memory_placeholders(content)
```

## 📖 Exemplos Práticos

### 1. Análise de Conversas Recentes
```python
# Template
prompt = """
Analise as últimas mensagens:
{{/memory/LAAS_MESSAGES?last_n_messages=5&include_timestamps=false}}

Dados do requerente:
{{/memory/REQUESTER_INFO}}
"""

# Processamento
final_prompt = memory.replace_memory_placeholders(prompt)
```

### 2. Configuração Dinâmica
```python
# Verificar preferência de áudio sem atualizar
config_info = memory.get_piece(MemoryKey.CLAIM_CFG).get_info(update_audio_preference=False)

# Via placeholder
prompt = "Config: {{/memory/CLAIM_CFG?update_audio_preference=false}}"
result = memory.replace_memory_placeholders(prompt)
```

### 3. Análise de Tarefas
```python
# Tarefas em atraso
overdue_tasks = tasks_memory.get_overdue_tasks()

# Via placeholder para resumo formatado
summary = memory.replace_memory_placeholders("{{/memory/TASKS}}")
```

## 🔍 Debugging e Monitoramento

### Pretty Summary
```python
# Visualizar status de todas as peças
print(memory.get_pretty_summary())
```

Output exemplo:
```
🧠 Memory Summary 🧠
==================================================
📋 LAAS_MESSAGES [✅ Loaded]
   • total_messages: 45
   • last_message_role: user
   • time_since_last: 15 minutes
📄 CLAIM: ClaimMemoryPiece [✅ Loaded]
📄 TASKS: TasksMemoryPiece [❌ Not loaded]
```

### Logging
```python
# Cada componente possui logging estruturado
# Format: [MEMORY_TYPE] message
```

## 🏗️ Dependências entre Componentes

### Requerem `claim_id`
- ClaimMemoryPiece
- LaasMessagesMemoryPiece
- ClaimCfgMemoryPiece
- RequesterInfoMemoryPiece
- TasksMemoryPiece

### Independentes
- ThreadMessagesMemoryPiece (requer `partner_id` + `thread_id`)
- CurrentDateMemoryPiece
- DictMemoryPiece
- DateMemoryPiece

### Com Dependências Internas
```python
# ClaimCfgMemoryPiece depende de outros componentes
claim_cfg = ClaimCfgMemoryPiece(
    partner_id=partner_id,
    claim_id=claim_id,
    claim_mem=claim_memory,           # Dependência
    laas_messages_mem=messages_memory  # Dependência
)
```

## ⚡ Features Avançadas

### Lazy Loading
```python
# Dados carregados automaticamente quando acessados
messages = laas_messages.laas_messages  # Trigger load se necessário
```

### Análise Temporal (LaasMessages)
```python
# Insights automáticos sobre a conversa
summary = laas_messages.conversation_summary
time_since_last = laas_messages.time_since_last_message
is_reinforcement = laas_messages.is_reinforcement_message
```

### Configuração Dinâmica (ClaimCfg)
```python
# Análise automática de preferências
prefers_audio = claim_cfg.claim_config.prefers_audio
dynamic_status = claim_cfg.claim_config.stage_status
```

### Gestão de Tarefas
```python
# Análise inteligente de tarefas
active_tasks = tasks.get_active_tasks()
overdue_tasks = tasks.get_overdue_tasks()
high_priority = tasks.get_high_priority_tasks()
```

## 🛠️ Implementação

O sistema utiliza:
- **Regex Pattern**: `r"\{\{/memory/([^/}?]+)(?:/([^}?]+))?(?:\?([^}]+))?\}\}"`
- **URL Parsing**: `urllib.parse.parse_qs` para parâmetros
- **Type Conversion**: Automática para int, bool, string
- **Graceful Degradation**: Fallback quando métodos não suportam parâmetros

### Arquitetura
- **AgentMemory.replace_memory_placeholders()**: Método principal que processa múltiplas memory pieces
- **BaseMemoryPiece.replace_memory_placeholders()**: Método para testar pieces individuais (cria AgentMemory temporária)
- **Suporte a Parâmetros**: Ambos os métodos suportam a sintaxe de query parameters

## 📝 Enum MemoryKey

```python
class MemoryKey(Enum):
    CLAIM = "CLAIM"
    LAAS_MESSAGES = "LAAS_MESSAGES"
    CLAIM_CFG = "CLAIM_CFG"
    REQUESTER_INFO = "REQUESTER_INFO"
    TASKS = "TASKS"
    CURRENT_DATE = "CURRENT_DATE"
    THREAD_MESSAGES = "THREAD_MESSAGES"
    # ... outros
```

## 🎯 Best Practices

1. **Inicialização**: Sempre inicializar componentes independentes primeiro
2. **Error Handling**: Verificar `_is_loaded` antes de acessar dados
3. **Performance**: Usar parâmetros para limitar dados (ex: `last_n_messages=10`)
4. **Debugging**: Usar `get_pretty_summary()` para verificar estado
5. **Templates**: Preferir placeholders com parâmetros para controle fino

## 🔗 Arquivos Relacionados

- `base.py`: Classes base e função de placeholders
- `laas_messages.py`: Gerenciamento de mensagens e análise temporal
- `claim_cfg.py`: Configurações dinâmicas e preferências
- `tasks.py`: Gestão de tarefas e prazos
- `claim.py`: Informações básicas do caso
