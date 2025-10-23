# API de Tarefas - Endpoints Disponíveis ao Cortex

Esta documentação descreve todos os endpoints da API de tarefas que estão disponíveis para acesso do Cortex através do middleware `cortexAccessMiddleware`.

## Estrutura de Resposta Padrão

### TaskDTO (Schema de Resposta)
```json
{
  "id": "string",
  "claimId": "string",
  "partnerId": "string",
  "title": "string",
  "description": "string?",
  "status": "string",
  "stage": "string",
  "priority": "LOW" | "MEDIUM" | "HIGH" | "URGENT",
  "assignee": {
    "id": "string?",
    "name": "string?",
    "isPartnerUser": "boolean?"
  },
  "tags": [
    {
      "name": "string",
      "slug": "string",
      "color": "string?"
    }
  ],
  "dueDate": "string?" // ISO 8601 datetime
  "createdAt": "string", // ISO 8601 datetime
  "updatedAt": "string"  // ISO 8601 datetime
}
```

### Estrutura de Erro Padrão
```json
{
  "error": "string"
}
```

## Endpoints Disponíveis

### 1. Criar Tarefa

**POST** `/tasks`

Cria uma nova tarefa no sistema.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Request Body:**
```json
{
  "claimId": "string",
  "partnerId": "string",
  "title": "string", // 1-255 caracteres
  "description": "string?",
  "stage": "string",
  "priority": "LOW" | "MEDIUM" | "HIGH" | "URGENT",
  "assigneeId": "string?",
  "assigneeName": "string?",
  "tags": [
    {
      "name": "string", // 1-50 caracteres
      "color": "string?" // formato hex (#RRGGBB)
    }
  ],
  "dueDate": "string?" // ISO 8601 datetime
}
```

**Validações:**
- `title`: obrigatório, 1-255 caracteres
- `partnerId`: obrigatório
- `assigneeId` e `assigneeName`: ambos devem ser fornecidos juntos ou ambos omitidos
- `tags[].name`: 1-50 caracteres
- `tags[].color`: formato hexadecimal válido (#RRGGBB)
- `dueDate`: formato ISO 8601 válido

**Respostas:**
- `201`: Tarefa criada com sucesso (retorna TaskDTO)
- `400`: Dados inválidos
- `401`: Não autorizado
- `500`: Erro interno do servidor

---

### 2. Listar Tarefas

**GET** `/tasks`

Lista todas as tarefas com filtros e paginação.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Query Parameters:**
```
partnerId: string?
claimId: string?
status: string | string[]?
stage: string | string[]?
priority: string | string[]?
assigneeId: string | string[]?
tags: string | string[]?
dueDateStart: string? // ISO 8601 datetime
dueDateEnd: string? // ISO 8601 datetime
createdAtStart: string? // ISO 8601 datetime
createdAtEnd: string? // ISO 8601 datetime
isPartnerUserAssigned: "true" | "false"?
page: string? // número da página (padrão: 1)
limit: string? // itens por página (padrão: 15)
sort: Record<string, 1 | -1>? // ordenação (ex: {"createdAt": -1})
```

**Exemplo de URL:**
```
GET /tasks?partnerId=123&stage=TODO&priority=HIGH&page=1&limit=10
```

**Respostas:**
- `200`: Lista de tarefas
```json
{
  "data": [TaskDTO],
  "pagination": {
    "page": 1,
    "limit": 10,
    "totalItems": 100,
    "totalPages": 10
  }
}
```
- `401`: Não autorizado
- `500`: Erro interno do servidor

---

### 3. Buscar Tarefa por ID

**GET** `/tasks/:taskId`

Busca uma tarefa específica pelo ID.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Respostas:**
- `200`: Detalhes da tarefa (TaskDTO)
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 4. Editar Título da Tarefa

**PATCH** `/tasks/:taskId/title`

Edita o título de uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:**
```json
{
  "title": "string" // 1-200 caracteres
}
```

**Respostas:**
- `200`: Tarefa atualizada (TaskDTO)
- `400`: Dados inválidos
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 5. Editar Descrição da Tarefa

**PATCH** `/tasks/:taskId/description`

Edita a descrição de uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:**
```json
{
  "description": "string"
}
```

**Respostas:**
- `200`: Tarefa atualizada (TaskDTO)
- `400`: Dados inválidos
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 6. Editar Stage da Tarefa

**PATCH** `/tasks/:taskId/stage`

Edita o stage de uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:**
```json
{
  "stage": "string" // obrigatório
}
```

**Respostas:**
- `200`: Tarefa atualizada (TaskDTO)
- `400`: Dados inválidos
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 7. Editar Prioridade da Tarefa

**PATCH** `/tasks/:taskId/priority`

Edita a prioridade de uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:**
```json
{
  "priority": "LOW" | "MEDIUM" | "HIGH" | "URGENT"
}
```

**Respostas:**
- `200`: Tarefa atualizada (TaskDTO)
- `400`: Dados inválidos (prioridade inválida)
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 8. Editar Responsável da Tarefa

**PATCH** `/tasks/:taskId/assignee`

Edita o responsável de uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:**
```json
{
  "assigneeId": "string" // obrigatório
}
```

**Notas:**
- O sistema validará se o usuário existe antes de atribuir
- O nome do responsável será automaticamente obtido do sistema

**Respostas:**
- `200`: Tarefa atualizada (TaskDTO)
- `400`: Dados inválidos (usuário não encontrado)
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 9. Editar Data de Vencimento da Tarefa

**PATCH** `/tasks/:taskId/due-date`

Edita a data de vencimento de uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:**
```json
{
  "dueDate": "string" | null // ISO 8601 datetime ou null para remover
}
```

**Respostas:**
- `200`: Tarefa atualizada (TaskDTO)
- `400`: Dados inválidos (formato de data inválido)
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 10. Arquivar Tarefa

**PATCH** `/tasks/:taskId/archive`

Arquiva uma tarefa existente.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:** Nenhum

**Respostas:**
- `200`: Tarefa arquivada (TaskDTO)
- `400`: Operação inválida (tarefa já está arquivada)
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

### 11. Restaurar Tarefa

**PATCH** `/tasks/:taskId/restore`

Restaura uma tarefa arquivada.

**Headers:**
- `Authorization: Bearer <token>` ou `X-Cortex-Access-Token: <token>`

**Path Parameters:**
- `taskId`: string (obrigatório)

**Request Body:** Nenhum

**Respostas:**
- `200`: Tarefa restaurada (TaskDTO)
- `400`: Operação inválida (tarefa não está arquivada)
- `401`: Não autorizado
- `404`: Tarefa não encontrada
- `500`: Erro interno do servidor

---

## Autenticação

O cortex pode usar dois tipos de autenticação:

1. **JWT Token** (padrão para usuários):
   ```
   Authorization: Bearer <jwt-token>
   ```

2. **Cortex Access Token**:
   ```
   X-Cortex-Access-Token: <cortex-token>
   ```

## Notas Importantes

1. **Eventos**: Todas as operações de modificação (criar, editar, arquivar, restaurar) emitem eventos para o sistema de pub/sub.

2. **Validações**: Todos os endpoints validam os dados de entrada usando schemas Zod.

3. **Controle de Acesso**: O cortex tem acesso às operações CRUD básicas, mas não às funcionalidades de:
   - Gerenciamento de tags (criar/deletar tags)
   - Mensagens de tarefas
   - Eventos de tarefas
   - Transferência de responsável

4. **Filtros de Listagem**: A listagem suporta filtros múltiplos passando arrays ou strings únicas.

5. **Paginação**: A listagem usa paginação baseada em offset com página e limite.

6. **Ordenação**: Suporta ordenação por múltiplos campos usando objeto com valores 1 (ASC) ou -1 (DESC).

## Códigos de Status HTTP

- `200`: Operação realizada com sucesso
- `201`: Recurso criado com sucesso
- `400`: Dados inválidos na requisição
- `401`: Não autorizado (token inválido ou ausente)
- `404`: Recurso não encontrado
- `500`: Erro interno do servidor
