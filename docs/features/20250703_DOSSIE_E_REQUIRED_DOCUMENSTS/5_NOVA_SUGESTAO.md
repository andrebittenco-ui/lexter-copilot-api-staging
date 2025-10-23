# Conclusão Arquitetural – Dossiê / ClaimSubmission (Versão Final)

## 1. Visão Geral
O **Dossiê** (ou _ClaimSubmission_) representa um _checklist_ formal dentro de uma _claim_. Ele agrega **todos os requisitos** (documentais, processuais e de aprovação) necessários para avançar um caso em uma etapa do funil.

```
Claim (1) ──┬───< Task >──────────────────────────┐
            │                                     │
            ├───< RequiredDocument >──────────────┤
            │                                     │
            ├───< Approval >──────────────────────┤
            │                                     │
            └───< ClaimSubmission >───────────────┘
                (required_task_ids + required_document_ids + required_approval_ids)
```

> **Regra-Mestra:** _Um requisito pendente (task, documento ou aprovação) bloqueia o avanço do dossiê._

## 2. Por que separar Tasks, Documents e Approvals?
1. **Responsabilidades claras** – Operações distintas pedem modelos distintos: tarefas (ação/processo), documentos (arquivo) e aprovações (decisão).
2. **Visibilidade operacional** – Cada requisito possui status independente, permitindo SLA, notificações e auditoria específicos.
3. **Escalabilidade** – Novos tipos de aprovação ou documento não exigem migração do esquema principal; basta cadastrar novo registro.
4. **UX unificada** – Interface apresenta barra de progresso única (documentos + tasks + approvals).

## 3. Entidades Principais
| Entidade | Papel | Observações |
|----------|-------|-------------|
| **Task** | Processo operacional (ex.: _AUTO_CHECK_, _REVIEW_, _ACTION_, _SIGNATURE_). | Mantém trilha de execução. |
| **RequiredDocument** | Cataloga documento exigido. | Pode ter N _DocumentValidation_ (uploads). |
| **Approval** | Representa decisão de um ator (Lexter, parceiro, cliente, IA). | Comentário opcional e auditoria completa. |
| **ClaimSubmission** | Checklist agregador; pronto quando todos requisitos concluídos. | Calcula `progress` em tempo real. |

### 3.1 Estrutura de ClaimSubmission
| Campo | Tipo | Descrição |
|-------|------|-----------|
| `id` | str | Identificador único (ObjectId) |
| `claim_id` | str | Relação com _Claim_ |
| `name` | str | Nome descritivo (_"Submissão Inicial"_) |
| `status` | `SubmissionStatus` | _draft_, _pending_, _ready_, _submitted_, _archived_ |
| `required_task_ids` | List[str] | Tarefas bloqueantes |
| `required_document_ids` | List[str] | Documentos bloqueantes |
| `required_approval_ids` | List[str] | Aprovações bloqueantes |
| `progress` | float | % concluído (computado em tempo real) |
| `description` | str? | Markdown livre |
| `thread_id` | str? | Canal de comunicação dedicado |
| ... | ... | Outros campos de auditoria (created_at, etc.) |

### 3.2 Enumerações
```python
class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"
```

### 3.3 Modelos de Referência (Pydantic)
```python
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import datetime

# --- Enums ----------------------------------------------------
class DocumentType(str, Enum):
    IDENTIFICATION = "identification"
    MEDICAL_REPORT = "medical_report"
    SOCIAL_REGISTRY = "social_registry"
    PROOF_OF_RESIDENCE = "proof_of_residence"
    WORK_RECORD = "work_record"
    COURT_DECISION = "court_decision"

class ValidationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"

class TaskType(str, Enum):
    AUTO_CHECK = "auto_check"
    REVIEW = "review"
    ACTION = "action"
    SIGNATURE = "signature"

class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    APPROVED = "approved"

class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"

class SubmissionStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"   # aguardando requisitos
    READY = "ready"        # todos completos
    SUBMITTED = "submitted"
    ARCHIVED = "archived"

# --- Entidades ----------------------------------------------
class RequiredDocument(BaseModel):
    id: str
    claim_id: str
    name: str
    document_type: DocumentType
    is_mandatory: bool = True
    status: ValidationStatus = ValidationStatus.PENDING
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class DocumentValidation(BaseModel):
    id: str
    required_document_id: str
    document_id: str  # Upload físico
    status: ValidationStatus
    validated_by: Optional[str] = None
    validated_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime

class Task(BaseModel):
    id: str
    claim_id: str
    task_type: TaskType
    status: TaskStatus = TaskStatus.PENDING
    title: str
    assigned_to: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

class Approval(BaseModel):
    id: str
    claim_id: str
    submission_id: str
    approver_type: str  # "lexter", "partner", "client", "ai_assistant", etc.
    approver_id: Optional[str] = None  # e-mail, UUID ou nome do sistema
    status: ApprovalStatus = ApprovalStatus.PENDING
    comment: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class ClaimSubmission(BaseModel):
    id: str
    claim_id: str
    name: str
    status: SubmissionStatus = SubmissionStatus.DRAFT
    required_task_ids: List[str] = []
    required_document_ids: List[str] = []
    required_approval_ids: List[str] = []
    progress: float = 0.0  # calculado
    description: Optional[str] = None
    thread_id: Optional[str] = None  # canal de conversa
    created_at: datetime
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    updated_at: datetime
```

## 4. Cálculo de Progresso
```
progress = (completed_tasks + approved_documents + approved_approvals) \
           / (total_tasks + total_documents + total_approvals)
```
O campo é recalculado via _trigger_ ou _evento domain-driven_ a cada mudança de status **e reavaliado em tempo-real sempre que o dossiê é carregado no frontend**.

## 5. Fluxo Padrão de Vida do Dossiê
1. **Criação** — Backend cria _ClaimSubmission_ em **status DRAFT**.
2. **População de Requisitos** — Sistema anexa tasks, documents e approvals.
3. **Publicação** — Muda para **PENDING**; operadores e parceiros recebem notificações.
4. **Execução** — Uploads, execuções de tasks e aprovações.
5. **Pronto** — Quando `status => READY`; botão "Enviar Dossiê" habilitado.
6. **Submissão** — Integração externa executa e marca **SUBMITTED**.

## 6. Exemplo de Cenário: Aprovação com Ajustes
```
Dia 1  – Submissão Inicial criada
    • Status: PENDING
    • Required Documents: RG, CPF, Comprovante de Residência, Laudo Médico
    • Required Tasks: DOCUMENT_VALIDATION
    • Approvals: PARTNER_APPROVAL, LEXTER_APPROVAL
    • Progress: 60% (3/4 docs, 0/1 tasks, 0/2 approvals)

Dia 2  – Parceiro aprova com comentário
    • PARTNER_APPROVAL => APPROVED
    • Comentário: "Necessário laudo médico até dia 15"
    → IA cria Task PENDING_DOCUMENT   (deadline 15)

Dia 15 – Pendência resolvida
    • Todos documentos validados
    • Todas tasks completas
    • LEXTER_APPROVAL => APPROVED
    • Progress => 100% → Status: READY
```

## 7. DOs & DONTs (Revisados)
### ✅ DOs
1. Use **Task** para qualquer processo com fluxo ou SLA.
2. Use **RequiredDocument** para arquivos físicos.
3. Use **Approval** para decisões explícitas de atores.
4. Calcule **progress** sempre que um requisito mudar.
5. Mantenha **thread** única por _ClaimSubmission_ para comunicação contextual.

### ❌ DONTs
1. Não sobrecarregue **ClaimSubmission.status** com lógica de aprovação.
2. Não crie TaskType redundante; prefira _metadata_.
3. Não duplique requisitos em mais de uma categoria.
4. Não ignore comentários — transforme-os em tasks ou notas estruturadas.

---
*Documento consolidado em 03-07-2025 a partir das notas de reunião e iterações de arquitetura – Versão 2.0*

### 3.4 DTOs (TypeScript)
A camada de API expõe contratos em TypeScript usando _zod_ + _zod-openapi_. Exemplo do **TaskDTO** já adaptado para IDs como `string`:
```ts
import { z } from 'zod'
import 'zod-openapi/extend'

import { TaskPriority } from './TaskEnums'
import { TaskTagDTOSchema } from './TaskTagDTO'

export const TaskDTOSchema = z
  .object({
    id: z.string(),
    claimId: z.string(),
    partnerId: z.string(),
    title: z.string(),
    description: z.string().optional(),
    status: z.string(),
    stage: z.string(),
    priority: z.nativeEnum(TaskPriority),
    assignee: z.object({
      id: z.string().nullable().optional(),
      name: z.string().nullable().optional(),
    }),
    tags: z.array(TaskTagDTOSchema).default([]),
    dueDate: z.string().nullable().optional(),
    createdAt: z.string(),
    updatedAt: z.string(),
  })
  .openapi({ ref: 'TaskDTO' })

export type TaskDTO = z.infer<typeof TaskDTOSchema>
```
Podem ser criados DTOs equivalentes para **RequiredDocument**, **Approval** e **ClaimSubmission** seguindo o mesmo padrão.

### 3.5 Comunicação — Thread & ThreadMessage
Para suportar a troca de mensagens contextualizada entre Lexter e o escritório, introduzimos uma **Thread** associada a cada _ClaimSubmission_.
```python
class Thread(BaseModel):
    id: str
    submission_id: str  # ClaimSubmission
    title: str = "Discussão do Dossiê"
    created_at: datetime

class ThreadMessage(BaseModel):
    id: str
    thread_id: str
    author_id: str  # usuário, parceiro ou IA
    author_type: str  # "lexter", "partner", "office", "ai_assistant"
    content: str
    created_at: datetime
```
Regras:
1. Cada _ClaimSubmission_ possui no máximo **uma Thread**.
2. Mensagens mantêm histórico imutável para auditoria.
3. IA pode postar mensagens automáticas (ex.: mudanças de status).

## 8. Módulos e Relacionamentos
Com base na estrutura atual do backend, o sistema de **Dossiê/ClaimSubmission** se integrará aos módulos existentes:

### 8.1 Módulos Principais
```
submissions/          # Novo módulo para ClaimSubmission
├── entities/         # ClaimSubmission, RequiredDocument, DocumentValidation
├── dto/             # SubmissionDTO, RequiredDocumentDTO, DocumentValidationDTO
├── useCases/        # createSubmission, updateProgress, submitDossier
├── repositories/    # MongoSubmissionRepository, MongoRequiredDocumentRepository
└── api/            # REST endpoints

requiredDocuments/   # Novo módulo para RequiredDocument (requisitos documentais)
├── entities/        # RequiredDocument, DocumentValidation
├── dto/            # RequiredDocumentDTO, DocumentValidationDTO
├── useCases/       # createRequiredDocument, validateRequiredDocument,
│                   # rejectRequiredDocument, linkDocumentToRequirement
├── repositories/   # MongoRequiredDocumentRepository
└── api/           # REST endpoints

approvals/          # Novo módulo para Approval
├── entities/       # Approval
├── dto/           # ApprovalDTO
├── useCases/      # createApproval, approveSubmission, rejectSubmission
└── repositories/  # MongoApprovalRepository

threads/           # Novo módulo para Thread + ThreadMessage
├── entities/      # Thread, ThreadMessage
├── dto/          # ThreadDTO, ThreadMessageDTO
├── useCases/     # createThread, addMessage, listMessages
└── repositories/ # MongoThreadRepository
```

### 8.2 Relacionamentos com Módulos Existentes
- **claims/** → Mantém referência ao `ClaimSubmission.id`
- **tasks/** → Tasks podem ser requisitos de um dossiê (`ClaimSubmission.required_task_ids`)
- **files/** → Serviço externo para upload/download de arquivos físicos
- **conversation/** → Pode notificar sobre mudanças de status via mensagens
- **users/** → Aprovadores e responsáveis por tasks

### 8.3 Separação de Responsabilidades
- **files/** (existente) → Gerencia arquivos físicos (upload, download, storage)
- **requiredDocuments/** (novo) → Gerencia requisitos documentais (o que é necessário)
- **DocumentValidation** → Faz a ponte entre requisito e arquivo físico

### 8.4 Use Cases Específicos do RequiredDocuments
```python
# Criar um requisito documental
createRequiredDocument(claim_id, document_type, name, is_mandatory)

# Validar um documento enviado contra um requisito
validateRequiredDocument(required_document_id, uploaded_file_id, validator_id)

# Rejeitar um documento enviado
rejectRequiredDocument(required_document_id, uploaded_file_id, reason)

# Listar documentos pendentes de uma claim
listPendingRequiredDocuments(claim_id)

# Vincular arquivo físico a um requisito
linkDocumentToRequirement(required_document_id, file_id)
```

### 8.5 Fluxo de Integração
1. **Claim** criado → Sistema cria **ClaimSubmission** automaticamente
2. **RequiredDocuments** criados → Baseado no tipo de claim/processo
3. **Tasks** relacionadas → Adicionadas como requisitos do dossiê
4. **Arquivo físico** enviado → Via serviço **files/** existente
5. **DocumentValidation** criada → Vincula arquivo ao requisito
6. **Approvals** solicitadas → Notificações via **conversation**
7. **Progress** recalculado → Interface atualizada em tempo real

## 9. UX Design – Componentes e Jornada do Usuário

### 9.1 Personas e Contexto
**Operador Lexter**: Precisa acompanhar progresso de múltiplos casos, identificar gargalos e comunicar-se com escritórios.
**Parceiro/Escritório**: Precisa revisar documentos, aprovar submissões e manter diálogo contextual com Lexter.

### 9.2 Distinção Visual: Requisitos vs Validações vs Aprovações

**🎯 Conceitos Fundamentais:**
- **RequiredDocument** = O que é necessário (ex: "RG obrigatório")
- **DocumentValidation** = Arquivo enviado para atender o requisito (ex: "rg_frente.pdf")
- **Approval** = Decisão sobre o dossiê completo (ex: "Aprovação do Parceiro")

**📋 Fluxo Visual:**
1. **Requisito** criado → "❌ RG - Nenhum arquivo enviado"
2. **Arquivo** enviado → "⏳ RG - 1 arquivo • Aguardando validação"
3. **Validação** aprovada → "✅ RG - 1 arquivo • Validado ✓"
4. **Dossiê** pronto → "🚀 Todos requisitos atendidos • Aguardando aprovação"

### 9.3 Telas Principais

#### 9.2.1 Dashboard de Claims
```
┌─────────────────────────────────────────────────────────────┐
│ 📊 Dashboard - Claims Ativas                                │
├─────────────────────────────────────────────────────────────┤
│ [Filtros: Status ▼] [Parceiro ▼] [Período ▼] [🔍 Buscar]   │
├─────────────────────────────────────────────────────────────┤
│ Claim #1234 - João Silva                    [●●●○○] 60%     │
│ Dossiê: Submissão Inicial                   📋 2/4 docs ✓   │
│ Última atividade: 2h ago                    ⚠️ Docs pendentes│
├─────────────────────────────────────────────────────────────┤
│ Claim #1235 - Maria Santos                  [●●●●○] 80%     │
│ Dossiê: Submissão Inicial                   ✅ Docs validados│
│ Última atividade: 1h ago                    ⏳ Aguard. aprovação│
├─────────────────────────────────────────────────────────────┤
│ Claim #1236 - Pedro Costa                   [●●●●●] 100%    │
│ Dossiê: Submissão Inicial                   🚀 Pronto       │
│ Última atividade: 30min ago                 🚀 [Enviar]     │
└─────────────────────────────────────────────────────────────┘
```

#### 9.2.2 Visão Detalhada do Dossiê
```
┌─────────────────────────────────────────────────────────────┐
│ 📋 Dossiê: Submissão Inicial - Claim #1234                  │
│ Status: Pendente                             [●●●○○] 60%     │
├─────────────────────────────────────────────────────────────┤
│ [Requisitos] [Conversa] [Histórico]                         │
├─────────────────────────────────────────────────────────────┤
│ 📄 DOCUMENTOS REQUERIDOS (3/4)                              │
│ ✅ RG                        2 arquivos • Validado ✓        │
│    └── rg_frente.pdf         Aprovado por João (2h ago)     │
│    └── rg_verso.pdf          Aprovado por João (2h ago)     │
│ ✅ CPF                       1 arquivo • Validado ✓         │
│    └── cpf_completo.pdf      Aprovado por João (2h ago)     │
│ ⚠️ Comprovante Residência    1 arquivo • Pendente revisão   │
│    └── conta_luz.pdf         Rejeitado: "Data muito antiga" │
│                              [📎 Reenviar Arquivo]          │
│ ❌ Laudo Médico              Nenhum arquivo enviado         │
│                              [📎 Enviar Arquivo]            │
├─────────────────────────────────────────────────────────────┤
│ ✅ TASKS (1/1)                                              │
│ ✅ Validação Documental      Concluída (30min ago)          │
├─────────────────────────────────────────────────────────────┤
│ ❌ APROVAÇÕES DE DOSSIÊ (0/2)                               │
│ ⏳ Aprovação Parceiro        Aguardando documentos válidos  │
│ ⏳ Aprovação Lexter          Aguardando aprovação parceiro  │
└─────────────────────────────────────────────────────────────┘
```

#### 9.2.3 Aba de Conversa
```
┌─────────────────────────────────────────────────────────────┐
│ 💬 Conversa - Dossiê #1234                                  │
├─────────────────────────────────────────────────────────────┤
│ 🤖 Sistema           2h ago                                 │
│ Dossiê criado. Aguardando documentos pendentes.             │
├─────────────────────────────────────────────────────────────┤
│ 👤 João (Parceiro)   1h ago                                 │
│ Documentos básicos aprovados. Falta apenas o laudo médico   │
│ até dia 15/01. Caso contrário, precisaremos remarcar.       │
├─────────────────────────────────────────────────────────────┤
│ 🤖 Sistema           1h ago                                 │
│ ⚠️ Task criada: "Laudo médico até 15/01"                   │
├─────────────────────────────────────────────────────────────┤
│ [Digite sua mensagem...]                        [Enviar]    │
└─────────────────────────────────────────────────────────────┘
```

#### 9.2.4 Modal de Upload
```
┌─────────────────────────────────────────────────────────────┐
│ 📎 Upload de Documento                              [✕]     │
├─────────────────────────────────────────────────────────────┤
│ Documento Requerido: Laudo Médico                            │
│ Claim: #1234 - João Silva                                   │
│ Status: Nenhum arquivo enviado                              │
├─────────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────────┐ │
│ │     Arraste arquivos aqui ou clique para selecionar     │ │
│ │                    📁 Selecionar Arquivo                │ │
│ └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│ Formatos aceitos: PDF, JPG, PNG (máx. 10MB)                │
│ ℹ️ Após envio, arquivo será validado pela equipe           │
│                                                             │
│ [Cancelar]                                      [Enviar]    │
└─────────────────────────────────────────────────────────────┘
```

#### 9.2.5 Painel de Validação de Documento
```
┌─────────────────────────────────────────────────────────────┐
│ 📋 Validação de Documento                           [✕]     │
├─────────────────────────────────────────────────────────────┤
│ Documento Requerido: Comprovante de Residência              │
│ Claim: #1234 - João Silva                                   │
│ Arquivo: conta_luz.pdf (2.3MB)                              │
├─────────────────────────────────────────────────────────────┤
│ [📄 Visualizar Arquivo] [⬇️ Download]                       │
├─────────────────────────────────────────────────────────────┤
│ ✅ Checklist de Validação:                                  │
│ ☑️ Documento é legível                                      │
│ ☑️ Dados pessoais conferem                                  │
│ ❌ Data do documento (mais de 90 dias)                      │
│ ☑️ Formato aceito                                           │
├─────────────────────────────────────────────────────────────┤
│ Observações:                                                 │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Conta de luz com data de 2024-08-15. Necessário        │ │
│ │ documento mais recente (últimos 90 dias).               │ │
│ └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│ [✅ Aprovar Documento] [❌ Rejeitar] [⚠️ Solicitar Novo]    │
└─────────────────────────────────────────────────────────────┘
```

#### 9.2.6 Painel de Aprovação de Dossiê
```
┌─────────────────────────────────────────────────────────────┐
│ ✅ Aprovação de Dossiê                              [✕]     │
├─────────────────────────────────────────────────────────────┤
│ Claim: #1235 - Maria Santos                                 │
│ Dossiê: Submissão Inicial                                   │
│ Solicitante: Lexter                                         │
├─────────────────────────────────────────────────────────────┤
│ Status dos Requisitos:                                       │
│ ✅ Documentos Requeridos: 4/4 validados                     │
│    • RG: 2 arquivos aprovados                              │
│    • CPF: 1 arquivo aprovado                               │
│    • Comprovante Residência: 1 arquivo aprovado            │
│    • Laudo Médico: 1 arquivo aprovado                      │
│ ✅ Tasks: 1/1 completas                                     │
│ ⏳ Aprovações de Dossiê: 0/2 (sua aprovação pendente)       │
├─────────────────────────────────────────────────────────────┤
│ Comentário sobre o dossiê (opcional):                       │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Todos os documentos validados. Dossiê está completo     │ │
│ │ e pode prosseguir para próxima etapa do processo.       │ │
│ └─────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────┤
│ [❌ Rejeitar Dossiê] [⚠️ Solicitar Revisão] [✅ Aprovar Dossiê] │
└─────────────────────────────────────────────────────────────┘
```

### 9.4 Componentes Reutilizáveis

#### 9.3.1 ProgressBarAggregated
```tsx
<ProgressBarAggregated
  tasks={completedTasks}
  documents={approvedDocs}
  approvals={approvedApprovals}
  total={totalRequirements}
  showDetails={true}
/>
```

#### 9.3.2 RequirementCard
```tsx
<RequirementCard
  type="document"
  title="Laudo Médico"
  status="pending"
  action={() => openUploadModal()}
  metadata={{ dueDate: "2025-01-15" }}
/>
```

#### 9.3.3 StatusBadge
```tsx
<StatusBadge
  status="ready"
  text="Pronto para Envio"
  color="green"
  icon="✅"
/>
```

#### 9.3.4 ThreadChat
```tsx
<ThreadChat
  threadId="thread_123"
  messages={messages}
  onSendMessage={handleSendMessage}
  realtime={true}
/>
```

### 9.5 Estados e Transições
- **Draft** → Interface desabilitada, apenas visualização
- **Pending** → Componentes interativos, uploads habilitados
- **Ready** → Botão "Enviar Dossiê" destacado
- **Submitted** → Interface readonly, apenas histórico
- **Archived** → Badge de arquivado, acesso limitado

### 9.6 Notificações e Feedback
- **Toast** para ações imediatas (upload, aprovação)
- **Badge** no header para dossiês pendentes
- **Email** para aprovações críticas
- **WebSocket** para updates em tempo real na conversa

### 9.7 Responsividade
- **Desktop**: Layout em 3 colunas (lista, detalhes, conversa)
- **Tablet**: Layout em 2 colunas com conversa em modal
- **Mobile**: Layout em 1 coluna com navegação por tabs

> **Princípio de Design**: Manter o usuário sempre informado sobre o progresso, com ações claras e contexto suficiente para tomada de decisão sem sair da tela principal.
