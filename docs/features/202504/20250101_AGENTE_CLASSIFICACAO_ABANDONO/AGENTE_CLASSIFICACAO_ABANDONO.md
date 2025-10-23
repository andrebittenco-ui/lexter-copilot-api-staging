# Agente de Classificação do Abandono

Criar agente que, no momento de abandono por tempo do lead, avalia as mensagens da conversa e reclassifica o abandono do Lead:
- Reclassificação de acordo com abandono com poucas ou nenhuma mensagem
- Reclassificação de acordo com o teor das mensagens que fizeram o cliente abandonar a conversa

## Fluxo Atual
1. `lexter-whatsapp-server-bsp` roda job `chatsToProcessQueueProcessorTask`
2. Dentro do job, caso passe do critério de inatividade:
    - Atualiza o `Chat.leadStage` para "Abandonado sem motivo"
        - Que adiciona um `ApplicantEvent`
    - Fecha o `Ticket`
    - E retorna none, para remover o chat da fila

## Sugestão de Fluxo Novo
1. `lexter-whatsapp-server-bsp` roda job `chatsToProcessQueueProcessorTask`
2. Dentro do job, caso passe do critério de inatividade:
    - Atualiza o `Chat.leadStage` para "Abandonado sem motivo"
        - Que adiciona um `ApplicantEvent`
    - Fecha o `Ticket`
    - [NOVO] Faz um `POST skill_predict` no `lexter-copilot-api` com `skill_id = abandonment_classification` com o `company_id`, `applicant_phone_number`
    - E retorna none, para remover o chat da fila
3. O `lexter-copilot-api` inicia um step function para executar esta skill e retorna um `ACCEPTED` no `POST skill_predict`
4. O step function do `lexter-copilot-api`:
    - Pega os detalhes do chat e suas mensagens com base na company e applicant phone number
    - Classifica o motivo do abandono
    - Faz um `PATCH /chat` no `lexter-whatsapp-server-bsp` atualizando o `Chat.leadStage` para `Abandonado` com o tipo de abandono e os detalhes do abandono
        - O `lexter-whatsapp-server-bsp`, caso tenha uma atualização de abandono:
            - Se o `Chat.leadStage` já for "Abandonado", apenas atualiza o motivo do último Applicant Event de `to_Abandonado`
            - Caso contrário, segue o fluxo normal (já existente):
                - Atualiza o leadStage para `Abandonado`
                - Adiciona um Applicant Event de stage_change com o motivo


`Critério de Abandono Automático`:
- Com `leadStage` em `Triagem`
- Que tiveram mais de X tempo sem atividade do usuário
- Futuramente, sem tarefas atribuídas

## Tipos de abandono

Os motivos listados abaixo são para abandono durante a conversa, não por inatividade. Atualmente, todos os casos de inatividade são classificados apenas como CLIENT_ABANDONED, o que é muito genérico. Precisamos criar uma nova lista de motivos específicos para abandono por inatividade, permitindo uma classificação mais precisa pelo LLM.

```python
class ArchiveReason(str, Enum):
    CLIENT_ABANDONED = "CLIENT_ABANDONED"  # Abandonado pelo cliente
    OUT_OF_INTEREST = "OUT_OF_INTEREST"  # Fora do interesse
    NOT_QUALIFIED_LEAD = "NOT_QUALIFIED_LEAD"  # Lead não qualificado
    DOES_NOT_MEET_MINIMUM_REQUIREMENTS = "DOES_NOT_MEET_MINIMUM_REQUIREMENTS"  # Não atende aos requisitos mínimos
    DOES_NOT_MEET_INCOME_CRITERIA = "DOES_NOT_MEET_INCOME_CRITERIA"  # Não atende ao critério de renda
    DOES_NOT_MEET_HEALTH_CRITERIA = "DOES_NOT_MEET_HEALTH_CRITERIA"  # Não atende ao critério de saúde
    ALREADY_APPLIED_FOR_BENEFIT = "ALREADY_APPLIED_FOR_BENEFIT"  # Já deu entrada no benefício e quer tirar dúvidas
    ALREADY_HAS_LAWYER = "ALREADY_HAS_LAWYER"  # Já tem advogado
    INQUIRING_ABOUT_OTHER_BENEFITS = "INQUIRING_ABOUT_OTHER_BENEFITS"  # Quer falar sobre outros benefícios
    CLIENT_OPT_OUT = "CLIENT_OPT_OUT"  # Cliente optou por não receber mais mensagens
    OTHER = "OTHER"  # Outros
```

## TODOs:

- [Lucas] (`lexter-whatsapp-server-bsp`) Ao fechar o chat por inatividade, chamar rota de skill de prever motivo inatividade
- [Alessandra] (`lexter-copilot-api`) Criar agente para skill `abandonment_classification` que classifica motivo de abandono por inatividade
    - Enquanto tasks de rota nao estao prontas, usar o data lake
- [Lucas] (`lexter-whatsapp-server-bsp`) Criar rota para GET messages
- [Lucas] (`lexter-whatsapp-server-bsp`) Criar rota para Update Chat que permita atualizar motivo do abandono


## Predição motivo por inatividade

```python
class Agenbt(BaseAgent):
    def skill_predict(
        self,
        input_: ProcessSkillInput,
    ) -> ProcessSkillOutput:

    company_id = input_.header_args.company_id
    phone_number = input_.header_args.session_id

    chat = bsp_client.get_chat(company_id, phone_number)
    chat_messages = bsp_client.get_chat_messages(company_id, phone_number)


```
