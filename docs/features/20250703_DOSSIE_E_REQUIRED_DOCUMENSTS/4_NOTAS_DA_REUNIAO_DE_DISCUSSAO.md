## NOTAS DA REUNIAO DE DISCUSSAO

- ClaimSubmission com required_task_ids e required_document_ids
    - Progresso usando ambos
    - Não existe mais Task de DOCUMENT_COLLECTION

- `ClaimSubmission` poderia ser um `Checklist` com:
    - Talvez manter o termo `Claim Submission / Dossiê` para não confundir com os checklists atuais
    - Requisitos:
        - Lista de documentos necessários (required_document_ids)
        - Lista de tarefas necessárias (required_task_ids)
    - Metadados:
        - Nome do checklist
        - Descrição detalhada
        - Vínculo opcional com Claim.stage
        - Outros campos úteis, por exemplo, resumo do caso, pontos de atenção específicos para o escritório, etc...
            - Pode ser um campo content genérico markdown
    - Status:
        - Progresso calculado (% completo)
            - Moving target mesmo, denominador pode mudar, mas mantemos as tasks mais simples
                - Exemplos
                    - "Pegar doc identificação" > "Pegar RG Mãe + Pegar RG Filho 1, + 2"
                    - "Pegar Comprovante de residência" > "Pegar carta do proprietário do aluguel xpto?"
        - Status de aprovação (pending/approved/rejected)
    - Envolvidos e Conversa / Comentários (?)
        - ex.: Lexter e Parceiro
    - Cada etapa do funil teria uma Submission

- Comunicação entre Lexter e Parceiro:
    - Cada ClaimSubmission terá sua própria thread de comunicação
    - Na interface do parceiro:
        - Todas as threads serão agrupadas por claim
        - Visualização similar a uma caixa de email
        - Facilita acompanhamento histórico das interações


- Granularidade das aprovações
    - Checklist pode ter N aprovações necessárias (ex: Lexter, Parceiro, etc)
    - Cada aprovador pode adicionar comentários específicos
    - Comentários são genéricos, não necessariamente ligados a documentos específicos
    - Agentes (IA ou humano) podem criar tasks baseadas nos comentários depois
    - Para passar para a proxima etapa, tanto as aprovacoes quanto as requyired tarefas / documentos devem estar completas

- Exemplo de Cenário: Aprovação com Ajustes
```
    Dia 1: Submissão inicial ao parceiro
        - Checklist "Submissão Inicial" criado
            - Status: PENDING
            - Required Documents: RG, CPF, Comprovante de Residência, Laudo Médico
            - Required Tasks:
                - DOCUMENT_VALIDATION (status: PENDING)
            - Approvals:
                - PARTNER_APPROVAL (status: PENDING)
                - LEXTER_APPROVAL (status: PENDING)
            - Progress: 60% (3/4 documentos, 0/1 tasks, 0/2 approvals)

    Dia 2: Análise do parceiro
        - PARTNER_APPROVAL alterada para APPROVED
            - Comentário: "Aprovado, mas necessário laudo médico até dia 15"
        - Checklist status: PENDING (aguardando documentos, tasks e LEXTER_APPROVAL)
        - Lexter cria Task PENDING_DOCUMENT baseada no comentário
            - Deadline: dia 15
            - Status: PENDING
            - Adicionada aos Required Tasks do checklist

    Dia 3-14: Protocolo e acompanhamento
        - Novo Checklist "Protocolo Administrativo" criado
            - Status: PENDING
            - Required Tasks:
                - PROTOCOL_SUBMISSION (status: PENDING)
                - PENDING_DOCUMENT (status: PENDING)
                - DOCUMENT_VALIDATION (status: PENDING)
            - Required Documents: todos anteriores
            - Approvals:
                - LEXTER_APPROVAL (status: PENDING)
            - Progress: 0% (0/4 documentos, 0/3 tasks, 0/1 approvals)

    Dia 15: Resolução da pendência
        - Laudo médico enviado e validado
        - Task DOCUMENT_VALIDATION alterada para COMPLETED
        - Task PENDING_DOCUMENT alterada para COMPLETED
        - Task PROTOCOL_SUBMISSION alterada para COMPLETED
        - LEXTER_APPROVAL alterada para APPROVED
        - Checklist "Protocolo Administrativo"
            - Progress atualizado: 100% (4/4 documentos, 3/3 tasks, 1/1 approvals)
            - Status alterado para READY
```

- Impactos UI / UX
    - Tela de aprovacao de claim uma tela mais inteira
    - Tela de tarefas cada tarefa linkada em alguma aprovacao ter algum indicador visual
        - Mesmo para required documents?
    - Ter tela / aba de Required Documents?
        - Importante para operacao interna e para debug, para saber o que tem, o que falta, quais os arquivos vinculados, etc...
        - Nao eh importante para parceiro standalone, mas sim no conceito de claim submission
