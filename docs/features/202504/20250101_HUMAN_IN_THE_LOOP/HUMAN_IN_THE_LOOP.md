# Human in the Loop

## Fluxo de Aprovação

### Fluxo Atual
`lexter-whatsapp-server` > `lexter-copilot-api` > callback_url (chama `lexter-whatsapp-server`)

### Fluxo Proposto
1. `lexter-whatsapp-server` chama a API do `lexter-copilot-api` na rota `POST /start_process_skill`
2. `lexter-copilot-api` inicia o `step-function`
3. `step-function` processa e verifica se precisa de approval request
4. Se precisa de approval request:
   - Faz crud.insert do approval request
   - Encerra o `step-function`
5. Se não precisa de approval request:
   - Processa normalmente
   - Chama o callback_url
6. Cliente abre a plataforma e vê os approval requests pendentes
7. Cliente submete uma revisao do approval request via `lexter-copilot-api` na rota `PUT /approval_request/{approval_request_id}`. Se:
   - APPROVED: envia output dict original para callback_url
   - EDITED: envia output dict editado para callback_url
   - REQUESTED_CHANGES: inicia novo `step-function` com instruções de reprocessamento

```mermaid
sequenceDiagram
    participant LWS as lexter-whatsapp-server
    participant API as lexter-copilot-api
    participant Worker as step-function-worker
    participant DB as approval_request_table
    participant Client

    LWS->>API: POST /start_process_skill
    API->>Worker: Start workflow

    alt No approval needed
        Worker-->>LWS: Direct callback
    else Approval needed
        Worker->>DB: Create approval request record
        Worker-->>API: End workflow

        alt Client approves
            Client->>API: PUT /approval_request/{id} (APPROVED)
            API->>DB: Update status to APPROVED
            API-->>LWS: Callback with original output
        else Client approves with edits
            Client->>API: PUT /approval_request/{id} (EDITED)
            API->>DB: Update status to EDITED
            API-->>LWS: Callback with edited output
        else Client requests reprocessing
            Client->>API: PUT /approval_request/{id} (REQUESTED_CHANGES)
            API->>DB: Update status to REQUESTED_CHANGES
            API->>Worker: Start new workflow with instructions
            Note over Worker: Process starts again with<br/>new approval request record
        end
    end
```


## Controle de Severidade

As ações são classificadas em três níveis de severidade:

- **Baixa**: Ações de leitura e análise sem modificação de dados
- **Média**: Modificações simples e reversíveis
- **Alta**: Alterações críticas que podem impactar processos jurídicos

## Escopo de Aprovação

A necessidade de aprovação será por requisição
- Tornar a resposta digna de aprovação pode ser definido dependendo do SubAgent, da Tool e do Contexto. Ou seja, a definição de aprovação estará por hora sendo definida no código do agente.

O cliente recebe uma solicitação de aprovação com dados pré-preenchidos e pode:

1. Aprovar integralmente
2. Aprovar com edições
3. Solicitar reprocessamento com instruções

## Schema de Aprovação
```python
class ApprovalRequest(BaseModel):
    # Core identifiers
    id: str                                      # Identificador único da solicitação
    company_id: str                             # Identificador da empresa
    exec_request_id: str                         # ID da execução da ação que gerou a solicitação

    # Request details
    applicant_phone_number: str                  # Número de telefone do solicitante
    subagent_name: str                          # Origem da solicitação
    status: str                                  # PENDING, APPROVED, EDITED, REQUESTED_CHANGES

    # Initial request data
    input_: ProcessSkillInput                    # Input da ação que gerou a solicitação
    output: ProcessSkillOutput                   # Output da ação que gerou a solicitação
    callback_url: str                            # URL para callback

    # Post-review data
    output_edited: Optional[ProcessSkillOutput]  # Output final (caso seja EDITED)
    change_instructions: Optional[str]           # Instruções para reprocessamento (caso seja REQUESTED_CHANGES)

    # Timestamps and review info
    created_at: datetime                        # Data de criação da solicitação
    reviewed_at: Optional[datetime]             # Data da revisão da solicitação
    reviewer_id: Optional[str]                  # ID do usuário que revisou a solicitação
```

## Telas

### Lista de Aprovações

Tabela com filtros para os campos:
- Status da aprovação (`Pendente` por padrão, mas permite filtrar por `Aprovado`, `Editado`, etc)
- Data/hora da solicitação (range)
- SubAgent/Tool que gerou a solicitação (múltipla seleção)
- Nível de severidade (múltipla seleção)
- Texto livre para busca na descrição da ação

Colunas da tabela:
- Status da aprovação
- Data/hora da solicitação
- SubAgent/Tool que gerou
- Breve descrição da ação
- Nível de severidade
- Botão para abrir modal com detalhes

### Modal de Aprovação

Ao clicar em uma requisição, abre um modal com:

- Contexto completo da solicitação
  - Histórico relevante da conversa
  - Documentos relacionados
  - Dados do caso
- Ação proposta pelo agente em detalhes
- Campos editáveis quando aplicável
- Opções de ação:
  - Aprovar
  - Editar e aprovar
  - Solicitar reprocessamento (com campo para instruções)
- Histórico de iterações anteriores (caso tenha havido reprocessamentos)


## Mockups

### Lista de Aprovações

```
+------------------+----------------+-------------+----------------------+--------------+--------+
| Status           | Data/Hora      | SubAgent    | Descrição           | Severidade   | Ações  |
+------------------+----------------+-------------+----------------------+--------------+--------+
| 🟡 Pendente      | 2024-01-10     | DocAnalyzer | Validar documento   | Alta         | 👁️ Ver |
|                  | 14:30          |             | de identidade       |              |        |
+------------------+----------------+-------------+----------------------+--------------+--------+
| 🟢 Aprovado      | 2024-01-10     | ChatBot     | Enviar contrato     | Média        | 👁️ Ver |
|                  | 13:15          |             | para assinatura     |              |        |
+------------------+----------------+-------------+----------------------+--------------+--------+
| 🔴 Reprocessar   | 2024-01-10     | LegalCheck  | Análise de cláusula | Alta         | 👁️ Ver |
|                  | 11:45          |             | contratual          |              |        |
+------------------+----------------+-------------+----------------------+--------------+--------+
```

### Modal de Aprovação

```
+------------------------------------------------------------------------------+
|  Detalhes da Aprovação                                                     [X] |
+------------------------------------------------------------------------------+
|                                                                              |
| 📄 Contexto                                                                  |
| +---------------------------------------------------------------------------+
| | Caso #1234 - Análise de Contrato                                          |
| | Cliente: João Silva                                                        |
| | Documentos: contrato_v1.pdf, identidade.jpg                               |
| +---------------------------------------------------------------------------+
|                                                                              |
| 💬 Histórico da Conversa                                                     |
| +---------------------------------------------------------------------------+
| | Cliente: Preciso de análise do contrato                                   |
| | Bot: Claro! Vou analisar o documento...                                   |
| +---------------------------------------------------------------------------+
|                                                                              |
| ⚡ Ação Proposta                                                             |
| +---------------------------------------------------------------------------+
| | Enviar contrato revisado para assinatura                                  |
| | Alterações sugeridas:                                                     |
| | - Ajuste na cláusula 3.2                                                 |
| | - Inclusão de anexo B                                                     |
| +---------------------------------------------------------------------------+
|                                                                              |
| 🔧 Opções                                                                    |
| +---------------------------------------------------------------------------+
| | [✓] Aprovar  [ ] Editar e Aprovar  [ ] Solicitar Reprocessamento         |
| |                                                                           |
| | Instruções: ________________________________________________            |
| |                                                                           |
| | [ Confirmar ]                    [ Cancelar ]                            |
| +---------------------------------------------------------------------------+
```

### Página de Conversas

A interface de conversas é inspirada no WhatsApp Web, com layout familiar aos usuários:
Mudanças:
- Na barra esquerda, parte superior:
    - Adicionar quickfilter para visualizar conversas com aprovações pendentes
- Na barra esquerda, em cada card de conversa:
    - Adicionar indicador visual de aprovações pendentes
- Na barra direita inferior, no campo de `Enviar mensagem`:
    - Adicionar botão de Aprovar mensagem
    - Adicionar botão de Reprocessar mensagem

```
+------------------------------------------------------------------------------+
|  Conversas                                          Conversa Atual         [X] |
+------------------------------------------------------------------------------+
|                                                                              |
| Lista de Conversas  |                 Área de Mensagens                      |
| +-----------------+ |  +------------------------------------------------+   |
| | João Silva      | |  | Cliente                                14:30   |   |
| | Maria Santos    | |  | Preciso de análise do contrato              ▼ |   |
| | Pedro Lima      | |  |                                              |   |
| | Ana Costa       | |  | Bot                                    14:31  |   |
| |                 | |  | Claro! Vou analisar o documento...          ▼ |   |
| |                 | |  |                                              |   |
| |                 | |  | Cliente                                14:35  |   |
| |                 | |  | Ok, aguardo                                 ▼ |   |
| |                 | |  |                                              |   |
| |                 | |  |                                              |   |
| |                 | |  +------------------------------------------------+   |
| |                 | |                                                      |
| |                 | |  +------------------------------------------------+   |
| |                 | |  | 💬 Mensagem sugerida (editável):               |   |
| |                 | |  | Análise concluída. O contrato está adequado    |   |
| |                 | |  | para prosseguimento.                           |   |
| |                 | |  |                                                |   |
| |                 | |  | [ Enviar ]  [ Recusar* ]                      |   |
| +-----------------+ |  +------------------------------------------------+   |
|                     |                                                      |
|                     | * Ao recusar, abrirá modal para justificativa       |
+---------------------+------------------------------------------------------+
```


[DUVIDAS]
- Que campos devemos salvar para facilitar o link com os casos?
    - Como nao temos o case_id no inicio da conversa, o ideal sera atrelar o approval request ao chat_id

- Teremos agora `Aprovacoes de Mensagens` e depois `Aprovacoes de Xpto` para cada tipod e ação (ex.: Aprova enviar solicitação de pagamento?) ou teremos uma tela geral para todas as aprovações, e um campo de tipo de ação para filtrar?

- O que acontece quando um cliente manda novas mensagens, após uma delas estar em aprovação?
    - O `whatsapp-server` não envia novas requisições para o `lexter-copilot-api`
    - Embora isso possa ser considerado um bug, as novas mensagens permanecem visíveis para o time jurídico
    - O time jurídico pode então cancelar a requisição de aprovação pendente e responder normalmente à conversa atualizada

    Cenário:
    1. Cliente mandou msg
    2. Lexter copilot api gerou `ApprovalRequest` (AR1) | AR1_PENDING
    3. Advogado Lexter solicitou reprocessamento do AR1 | AR1_REQUESTED_CHANGES, AR2_PENDING
    4. Advogado Lexter solicitou reprocessamento do AR2 | AR1_REQUESTED_CHANGES, AR2_REQUESTED_CHANGES | AR3_PENDING
    5. Cliente mandou nova msg (não vamos receber a requisição de reprocessamento)
    6. Advogado Lexter consegue ver a AR3, mas tambem as novas mensagens
        - Advogado pode cancelar a AR3, e continua com a conversa atualizada
        - ou Advogado pode aprovar / editar / reprovar a AR3
    continua...

- Por quanto tempo o `lexter-copilot-api` deveria esperar por uma aprovação? E se nao receber, o que acontece?
    - Inicialmente, não é necessário implementar controle de invalidação automática das requisições de aprovação. Elas permanecerão ativas até que uma nova requisição seja feita ou sejam invalidadas manualmente.

- Caso passe de 24h sem Aprovacao:
    - A conversa sera marcada como "Algo deu errado", enviaremos uma mensagem avisando
    - A `ApprovalRequest` continua existindo como `PENDING`
    - Se um advogado abrir a conversa, ele verá a mensagem de "Algo deu errado" e poderá aprovar / reprovar a aprovação
    - Ao aprovar, o `lexter-copilot-api` chamará o `callback_url`. O `whatsapp-server` enviará a mensagem para o cliente com o template
        # TODO: callback_url usar metodo que altera tipo de mensagem caso o retorno passe do periodo de 24h


[SUBTASKS] (A DEFINIR)
- [ ] `lexter-copilot-api`: Adicionar keys, schemas e crud para `ApprovalRequest`
- [ ] `lexter-copilot-api`: Marcar algum tipo de caso para approval request
- [ ] `lexter-copilot-api`: Usar `crud.insert approval request` quando necessario
- [ ] `lexter-copilot-api`: Adicionar endpoint para `GET approval request`
- [ ] `lexter-copilot-api`: Adicionar endpoint para `PUT approval request`
- [ ] `lexter-copilot-api`: Adicionar logic para reprocessamento de approval request que solicitou reprocessamento
- [ ] `lexter-copilot-addin`: Adicionar modal de aprovação na pagina de Conversas `https://assistente.lexter.ai/app/whatsapp-assistant/chats?phoneNumber=xxxxxxx`
- [ ] `lexter-copilot-addin`: Adicionar tela de listar approval requests usando rota de `GET approval request`
- [ ] `lexter-copilot-addin`: Adicionar modal de aprovação com contexto, histórico, ação proposta e opções de aprovação usando PUT approval request
- [ ] `lexter-whatsapp-server`: Na rota do callback_url, alterar o tipo de mensagem caso o retorno passe do periodo de 24h

[BACKLOG ou OTIMIZAÇÕES FUTURAS]

## Configurações Avançadas

### Aprovação Automática com Delay

A aprovação automática pode ser configurada com um delay, permitindo que o cliente revise a ação dentro de um prazo. gSe não houver intervenção até o fim do prazo, a ação é executada automaticamente. Isso equilibra segurança e eficiência, mantendo a possibilidade de revisão humana sem interromper o fluxo desnecessariamente.
