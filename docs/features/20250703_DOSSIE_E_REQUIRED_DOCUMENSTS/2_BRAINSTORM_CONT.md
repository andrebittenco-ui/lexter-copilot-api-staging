Read file: docs/features/20250703_DOSSIE_E_REQUIRED_DOCUMENSTS/2_BRAINSTORM_CONT.md

👇 RESUMO PRÉVIO
Você já tem três alternativas principais para o `ClaimSubmission`.

1. required_documents → lista simples de IDs.
2. required_tasks → lista de tasks que precisam estar concluídas.
3. required_conditions → regras/expressões (ex.: “income_check == TRUE”) que não dependem exatamente de tasks nem de documentos.

O pedido agora é: “ver isso vs ter TAMBÉM required_documents e TAMBÉM required_conditions” e dar uma visão prática + recomendação final.

--------------------------------------------------------------------
VISÃO PRÁTICA DOS 3 BLOCOS DE REQUISITO
--------------------------------------------------------------------

A. Required Documents
• Grão fino (arquivo individual).
• Rastreabilidade jurídica simples (“qual PDF está no dossiê?”).
• Útil para geração de pacote ZIP/PDF.
• Não resolve requisitos lógicos (“cálculo de renda ok?”).

B. Required Tasks
• Unidade operacional já usada pela equipe.
• Pode englobar coleta/validação de documento, preenchimento de formulário, checagem de renda, assinatura, etc.
• Permite automação de status do dossiê: dossiê = ready ⇔ ∀ task.status == completed.
• Escala bem, mas pode gerar chuva de tasks se cada documento for usado em n etapas (mitigado pelo modelo invertido RequiredDocument → Task).

C. Required Conditions
• Expressa regras que não mapeariam (bem) a tasks:
  – “claim.age ≥ 65”      (auto-avaliado)
  – “all docs approved in last 30 days” (agregação)
  – “INSS decision == denied”    (trigger externo)
• Normalmente implementadas como _feature flags_ ou _business rules_ avaliadas por engine de regras, não como linha em banco.
• Boa para automação, mas difícil de explicar a operadores (“qual condição falta?”).

--------------------------------------------------------------------
CENÁRIOS COMBINAÇÃO
--------------------------------------------------------------------

1. Somente required_documents
   • Mais simples.
   • Não cobre checagens de processo → você acaba criando tasks paralelas.

2. Somente required_tasks (minha resposta anterior)
   • Tudo (docs, checks, assinaturas) mapeado a tasks.
   • Dossiê pronto = todas tasks completas.
   • Ainda é possível saber “quais docs” via tasks do tipo `DOCUMENT_COLLECTION`.
   • Condições viram tasks automáticas (`AUTO_CHECK`) marcadas completed/failed por um cron ou webhook.

3. Tasks + Documents
   • `ClaimSubmission.required_task_ids` para fluxo.
   • `Task` tipo `DOC_COLLECTION` contém `required_document_ids`.
   • Vantagem: consultas diretas “quais docs no dossiê” sem navegar tasks.
   • Risco de dupla manutenção se alguém edita docs no task mas esquece de update em outro lugar (precisa de constraints ou serviço orquestrador).

4. Tasks + Conditions
   • Lista de tasks + lista de condições computadas.
   • Poderoso para automação (“task humanas” + “checks robotizados”).
   • Operação pode ficar confusa se UI não mostra claramente condição falhando.
   • Implementação: conditions avaliadas e transformadas em _virtual tasks_ para UX.

5. Tasks + Documents + Conditions (tudo explícito)
   • Máxima granularidade, mas também complexidade máxima.
   • Três mecanismos de blockage → aumenta chance de divergência.
   • Útil só se diferentes áreas (jurídico, compliance, produto) precisarem governar requisitos de maneira independente.

--------------------------------------------------------------------
RECOMENDAÇÃO
--------------------------------------------------------------------

1. Use **required_tasks como mecanismo ÚNICO**; modele tudo (documentos, checks automáticos, assinaturas) como tasks diferenciadas.
   • TaskType = DOCUMENT_COLLECTION → referencia RequiredDocument(s).
   • TaskType = AUTO_CHECK           → gerenciada por engine de regras.
   • TaskType = SIGNATURE            → integra com service de assinatura.

2. Mantenha a entidade **RequiredDocument** pelo valor analítico/jurídico, mas não a liste dentro do `ClaimSubmission`; a inclusão acontece via tasks `DOC_COLLECTION`.

3. Implemente condições automáticas criando _tasks virtuais_ que o sistema avalia periodicamente (cron) ou em tempo-real (event-driven) e marca `completed` ou `rejected`. Assim operador vê tudo no mesmo painel e `ClaimSubmission` continua com regra simples: “ready quando todas tasks completas”.

4. Só adicione um campo extra de `required_conditions` se houver forte exigência regulatória de auditar a regra textual; caso contrário, gere condition-tasks automaticamente a partir de configuração no JSON/YAML (mais fácil de versionar).

--------------------------------------------------------------------
ESBOÇO DE MODELO

```mermaid
erDiagram
    Claim ||--o{ Task : has
    Task ||--o{ RequiredDocument : fulfills
    Claim ||--o{ ClaimSubmission : owns
    ClaimSubmission }o--o{ Task : requires
    Task {
        int id PK
        int claim_id FK
        enum task_type "DOCUMENT_COLLECTION|AUTO_CHECK|SIGNATURE"
        enum status "PENDING|IN_PROGRESS|COMPLETED|REJECTED"
        datetime created_at
        datetime updated_at
        string assigned_to
        JSON metadata
    }
    ClaimSubmission {
        int id PK
        int claim_id FK
        string submission_type "INITIAL|LITIGATION"
        enum status "DRAFT|PENDING|READY|SUBMITTED"
        JSON required_task_ids
        int version
        datetime created_at
        datetime updated_at
    }
    RequiredDocument {
        int id PK
        int claim_id FK
        string name
        string description
        enum document_type
        bool is_mandatory
        enum status
        datetime created_at
        datetime updated_at
    }
```

--------------------------------------------------------------------
POR QUÊ ESTA OPÇÃO?

• UX única: operador/cliente sempre lida com tasks.
• Automação linear: dossiê passa de “pendente” → “pronto” sem checagens múltiplas.
• Evolução fácil: novos requisitos = novas tasks, sem migrar tabelas.
• Dados jurídicos preservados: docs continuam primeiro-class citizens.
• Menor chance de inconsistência: um só sistema de verdade para bloqueios.

Se, no futuro, surgir requisito “listar explicitamente condições em laudo externo”, basta gerar relatório consolidando tasks do tipo `AUTO_CHECK`.
