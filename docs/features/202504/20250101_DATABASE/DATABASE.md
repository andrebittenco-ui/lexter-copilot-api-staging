# DATABASE

Main objectives of the database:

- To be able to view, debug and test based on a specific user's iteration history
- Prepare to optimize the data flow by reducing transited payload (no need to send the whole history every time)
- Ability to generate datasets for annotation, training, and evaluation
- Prepare to be multi-modal (?) > More of a responsibility for the client-facing service
- Generate analytics (?) > More of a responsibility for the data lake, not the database

## DynamoDB Access patterns

This project uses DynamoDB as the main database and follows the Single Table Design.

The access patterns are described below and must always be up-to-date.

Source: [dynamodb-single-table-relational-modeling](https://www.trek10.com/blog/dynamodb-single-table-relational-modeling/)

### Single Table Design Model:

Below are the tables that outline the database structure schema:

#### Database Schema

| Class/Object | PK                     | SK                         | GSI PK                     | GSI SK                                  |
|--------------|------------------------|----------------------------|----------------------------|-----------------------------------------|
| Session      | "SESSION#{session_id}" | "SESSION"                  | "SESSION"                  | "{user_id}#{session_date}#{session_id}" |
| Message      | "MSG#{msg_id}"         | "MSG"                      | "MSG#SESSION#{session_id}" | "{msg_date}#{msg_id}"                   |
| Case         | "CASE#{case_id}"       | "CASE"                     | "CASE"                     | "{user_id}#{timestamp}#{case_id}"       |
| Task Execution| "CASE#{case_id}"      | "TASK#{exec_name}"         | "TASK"                    | "{user_id}#{exec_name}#{timestamp}#{case_id}" |
| Document     | "CASE#{case_id}"       | "DOC#{document_id}"        | "DOC"                     | "{user_id}#{doc_type}#{timestamp}#{case_id}" |
| Ticket       | "TICKET#{ticket_id}"   | "TICKET#{created_at_str}"  | "TICKET"            | "{company_id}#{applicant_phone_number}#{created_at_str}#{ticket_id}" |

Each row in the table represents a unique class/object, with the corresponding fields:

- `PK`: This is the base Partition Key for the item in DynamoDB.
- `SK`: This is the base Sort Key for the item.
- `GSI PK`: This is the Partition Key for the Global Secondary Index (GSI).
- `GSI SK`: This is the Sort Key for the Global Secondary Index (GSI).

### Database Access Patterns

#### Primary Key Access Patterns

**Session Operations**
- Get specific session
  ```
  PK="SESSION#{session_id}" AND SK="SESSION"
  ```

**Message Operations**
- Get specific message
  ```
  PK="MSG#{msg_id}" AND SK="MSG"
  ```

**Case Operations**
- Get specific case
  ```
  PK="CASE#{case_id}" AND SK="CASE"
  ```
- Get case task executions
  ```
  PK="CASE#{case_id}" AND SK begins_with("TASK#")
  ```
- Get specific task execution
  ```
  PK="CASE#{case_id}" AND SK="TASK#{exec_name}"
  ```
- Get case documents
  ```
  PK="CASE#{case_id}" AND SK begins_with("DOC#")
  ```
- Get specific document
  ```
  PK="CASE#{case_id}" AND SK="DOC#{document_id}"
  ```

**Ticket Operations**
- Get all versions of a ticket (query using partition key)
  ```
  PK="TICKET#{ticket_id}"
  ```
- Get latest version of a ticket (query with sort key ordering)
  ```
  PK="TICKET#{ticket_id}"
  LIMIT 1, ScanIndexForward=false  // Returns most recent version due to SK being created_at_str
  ```
- Get specific version of a ticket (point query)
  ```
  PK="TICKET#{ticket_id}" AND SK="TICKET#{created_at_str}"
  ```

#### GSI Access Patterns

**Session GSI Operations**
- Get all user sessions (paginated)
  ```
  GSI_PK="SESSION" AND GSI_SK begins_with("{user_id}")
  ```
- Get user's last session
  ```
  GSI_PK="SESSION" AND GSI_SK begins_with("{user_id}")
  LIMIT 1, SORT DESC
  ```

**Message GSI Operations**
- Get messages from specific session chronologically
  ```
  GSI_PK="MSG#SESSION#{session_id}" AND GSI_SK begins_with("{msg_date}")
  ```
- Get all messages with action (requires scan)
  ```
  SK="MSG" AND filter on action field
  ```

**Case GSI Operations**
- Get all user cases (paginated)
  ```
  GSI_PK="CASE" AND GSI_SK begins_with("{user_id}")
  ```

**Task Execution GSI Operations**
- Get all user task executions chronologically (paginated)
  ```
  GSI_PK="TASK" AND GSI_SK begins_with("{user_id}")
  ```

**Document GSI Operations**
- Get all user documents chronologically (paginated)
  ```
  GSI_PK="DOC" AND GSI_SK begins_with("{user_id}")
  ```

**Ticket GSI Operations**
- Get all tickets for a company (query using GSI)
  ```
  GSI1_PK="TICKET" AND GSI1_SK begins_with("{company_id}")
  ```
- Get tickets by company and phone number (query using composite key)
  ```
  GSI1_PK="TICKET" AND GSI1_SK begins_with("{company_id}#{applicant_phone_number}")
  ```
- Get latest tickets for a company (query with limit)
  ```
  GSI1_PK="TICKET" AND GSI1_SK begins_with("{company_id}")
  LIMIT N, ScanIndexForward=false  // Returns N most recent tickets
  ```

Note: All list operations support pagination using LastEvaluatedKey/ExclusiveStartKey.
Rate limiting and capacity should be considered for large result sets.

#### Complex Access Patterns

**Message History**
- Get user messages from last session:
  1. Get last session using session GSI pattern with limit 1
  2. Use message GSI pattern to get session messages chronologically

  Error handling: Check session exists before querying messages

- Get all user messages:
  1. Get all sessions using session GSI pattern (paginated)
  2. For each session, use message GSI pattern

Note: Consider implementing pagination and rate limiting for large datasets

- Get messages before specific message:
  1. Get specific message using primary key
  2. Use message GSI pattern with session ID and date filtering

Error handling: Validate message exists before querying history

**Session Updates**
- Update Session.message_ids:
  1. Get specific session using primary key
  2. Compare existing and new message_ids
  3. Update session record using atomic operations

Error handling: Use conditional writes to prevent race conditions


## Sobre Single Table Design no DynamoDB

### Limitações dos campos de chave no DynamoDB

#### Partition Key (PK)
- Não suporta operações de range/filtro como begins_with, between, >, <, etc
- Deve ser fornecido o valor exato para consultas
- Determina a distribuição física dos dados entre as partições
- Deve ter cardinalidade alta para evitar hot partitions
- Tamanho máximo de 2048 bytes

#### Sort Key (SK)
- Suporta operações de range como begins_with, between, >, <
- Permite consultas eficientes dentro de uma partition key
- Útil para modelar hierarquias e relacionamentos
- Tamanho máximo de 1024 bytes
- Deve ser usado em conjunto com a PK

#### Considerações gerais
- A combinação PK + SK deve ser única
- Não é possível alterar os campos de chave após a criação
- Consultas que não usam a PK resultam em full table scan
- Índices secundários (GSI/LSI) podem contornar algumas limitações, mas têm custo adicional


## Applicant Config

Stores applicant configuration for companies.

### Schema

| Entity | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| ApplicantConfig | "APPLICANT#{company_id}" | "CONFIG#{phone_number}" | "APPLICANT_CONFIG" | "{timestamp}#{phone_number}" |

### Entities

#### ApplicantConfig
See full schema details in [APPLICANT_INFO.md](APPLICANT_INFO.md)

### Access Patterns

#### List All Applicant Config
- Get all applicant config for a company:
  ```
  PK="APPLICANT#{company_id}"
  ```
- Get all applicant config chronologically:
  ```
  GSI1_PK="APPLICANT_CONFIG"
  ```
- Get all applicant config within date range:
  ```
  GSI1_PK="APPLICANT_CONFIG" AND GSI1_SK BETWEEN {start_date} AND {end_date}
  ```

#### By Phone Number
- Get specific applicant config:
  ```
  PK="APPLICANT#{company_id}" AND SK="CONFIG#{phone_number}"
  ```
- Get last 10 applicant config for a phone number across companies:
  ```
  GSI1_PK="APPLICANT_CONFIG" AND Limit 10 AND ScanIndexForward=False
  ```
