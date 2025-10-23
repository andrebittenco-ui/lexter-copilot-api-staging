# Assistente na plataforma

## Escopo
- Na implementação atual, SEMPRE atua debaixo de uma company, nunca para múltiplas companies
- Ações podem impactar 0, 1 ou mais casos
- Um usuário pode ver e iteragir na thread de um outro usuário

## Estratégia de IDs
- Todos os IDs das entidades internas utilizam UUIDs padrão
- Exceções: `company_id` e `user_id` são IDs de entidades externas

## Esquema

| Entidade | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| Thread | "THREAD#{company_id}" | "THREAD#{thread_id}" | "THREAD#{company_id}" | "#{timestamp}" |
| ThreadMessage | "MESSAGE#{company_id}" | "THREAD#{thread_id}#MESSAGE#{message_id}" | "MESSAGE#{company_id}#{thread_id}" | "#{timestamp}" |

## Entidades

### Thread
Registro base para uma thread de interação do assistente:
- `thread_id`: Identificador único da thread (UUID)
- `company_id`: Empresa associada (ID externo)
- `created_at`: Timestamp de criação
- `updated_at`: Timestamp da última atividade
- `user_id`: Usuário que criou a thread (ID externo)
- `status`: Status da thread (enum: "active", "archived", "deleted")
- `title`: Título opcional da thread

### ThreadMessage
Mensagens individuais em uma thread:
- `message_id`: Identificador único da mensagem (UUID)
- `thread_id`: Thread pai (UUID)
- `timestamp`: Quando a mensagem foi enviada
- `role`: Origem da mensagem (enum: "user" ou "assistant")
- `user_id`: Usuário que criou a mensagem (ID externo)
- `content`: Conteúdo da mensagem
- `document_ids`: Array de IDs de documentos associados (opcional)
- `metadata`: Metadados adicionais (opcional)
- `execution_status`: Status da execução (enum: "QUEUED", "IN_PROGRESS", "COMPLETED", "FAILED", "CANCELED")
- `result`: Objeto contendo dados do resultado (para mensagens com role="assistant")
  - `markdown_content`: Conteúdo markdown (obrigatório)
  - `suggested_actions`: Lista ordenada de ações que o assistente sugere (opcional), cada uma contendo:
    - `action_type`: Tipo de ação (whatsapp_message, slack_notification, calendar_event, status_change)
    - `action_details`: Detalhes específicos da ação (destinatário, conteúdo, etc.)
    - `approval_status`: Status de aprovação para ações que exigem validação
  - `files`: Lista de arquivos para o frontend baixar (opcional), cada um contendo:
    - `url`: URL para download do arquivo
    - `label`: Rótulo descritivo do arquivo
- `feedback`: Objeto contendo dados de feedback (opcional)
  - `type`: Valor do feedback (positivo/negativo)
  - `timestamp`: Quando o feedback foi dado
  - `comment`: Comentário opcional de feedback
  - `user_id`: Usuário fornecendo feedback (ID externo)

## Regras de Negócio
- Um ThreadMessage terá `result` somente quando o `execution_status` estiver como COMPLETED ou contiver resultados parciais
- O `feedback` pode ser adicionado a qualquer mensagem com `execution_status` COMPLETED
- Mensagens com `execution_status` como FAILED não precisam conter `result`

## Caso Feliz: Assistente com Análise de Casos

### Fluxo Principal
1. Usuário solicita análise de casos com condições específicas
2. Assistente identifica os casos relevantes
3. Para cada caso, o assistente gera uma sugestão personalizada
4. Assistente apresenta ações possíveis ao usuário
5. Usuário seleciona ação desejada (filtrar casos ou iniciar jobs)

### Padrões de Acesso Otimizados
1. Buscar todas as threads de uma empresa: `PK [THREAD#{company_id}]`
2. Buscar uma thread específica: `PK [THREAD#{company_id}], SK [THREAD#{thread_id}]`
3. Buscar todas as mensagens de uma empresa: `PK [MESSAGE#{company_id}]`
4. Buscar todas as mensagens de uma thread: `GSI1 PK [MESSAGE#{company_id}#{thread_id}]`
5. Buscar uma mensagem específica: `PK [MESSAGE#{company_id}], SK [MESSAGE#{message_id}]`
7. Buscar threads mais recentes de uma company: `GSI1 PK [THREAD#{company_id}]` ordenados por GSI1 SK timestamp
8. Buscar mensagens de uma thread ordenadas por data: `GSI1 PK [MESSAGE#{company_id}#{thread_id}]` ordenados por GSI1 SK timestamp

## Diagramas de Relacionamento de Entidades

### Visão Simplificada do Sistema

```mermaid
erDiagram
    Thread ||--o{ ThreadMessage : contains
```

### Núcleo de Conversação

```mermaid
erDiagram
    Thread {
        uuid thread_id
        string company_id
        timestamp created_at
        timestamp updated_at
        string user_id
        string status
        string title
    }
    ThreadMessage {
        uuid message_id
        uuid thread_id
        timestamp timestamp
        string role
        string user_id
        string content
        array document_ids
        json metadata
        string execution_status
        json result
        json feedback
    }
    Thread ||--o{ ThreadMessage : contains
```

## Sincronicidade e Atualização do Frontend

### Modelo Assíncrono
- Skills do assistente podem ter execuções de longa duração (segundos a minutos)
- Usuários podem iniciar execuções e verificar resultados posteriormente
- Sistema mantém estado de execuções independente da sessão do usuário

### Mecanismos de Notificação
- Webhook para notificar o frontend sobre atualizações de execução:
  - Finalização de execuções
  - Resultados intermediários
  - Mudanças de status
- Endpoint de polling como fallback para verificação de atualizações
- Limite de tempo de retentativa: 3 minutos com backoff exponencial

### Atualizações em Tempo Real
```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant API
    participant Assistant
    participant Webhook

    User->>Frontend: Inicia execução
    Frontend->>API: POST /thread/{thread_id}/execute
    API->>Assistant: Inicia processamento assíncrono
    API-->>Frontend: 202 Accepted (message_id)
    Frontend->>User: Exibe indicador de progresso

    Assistant->>API: Atualiza status da mensagem (em andamento)
    API->>Webhook: Notifica progresso
    Webhook->>Frontend: Envia atualização
    Frontend->>User: Atualiza indicador de progresso

    Assistant->>API: Finaliza execução e atualiza mensagem
    API->>Webhook: Notifica conclusão
    Webhook->>Frontend: Envia resultados
    Frontend->>User: Exibe resultados completos

    alt Execução falha
        Assistant->>API: Registra falha
        API->>Webhook: Notifica erro
        Webhook->>Frontend: Envia notificação de erro
        Frontend->>User: Exibe mensagem de erro e opções de retry
    end
```

### Status de Execução
- `QUEUED`: Execução enfileirada, aguardando processamento
- `IN_PROGRESS`: Execução em andamento
- `COMPLETED`: Execução concluída com sucesso
- `FAILED`: Execução falhou
- `CANCELED`: Execução cancelada pelo usuário ou sistema

## Segurança e Isolamento de Dados
- Dados de uma company nunca são acessíveis por outra company
- Controle de acesso baseado em permissões do usuário dentro da company
- Logs de auditoria para todas as ações realizadas pelo assistente

## Estratégia de Paginação
- Listagem de threads: máximo de 20 por página
- Mensagens em thread: máximo de 50 por página
- Ordem padrão: mais recentes primeiro
- Suporte para cursor-based pagination via timestamp
