# Conclusão Arquitetural – Dossiê / ClaimSubmission

## 1. Visão Geral
Este documento consolida as análises dos brainstorms anteriores (`0_BRAINSTORM.md`, `1_BRAINSTORM_CONT.md`, `2_BRAINSTORM_CONT.md`) e apresenta a **solução recomendada** para modelar dossiês (Claim Submissions) no domínio Lexter.

> **Decisão-chave:** `ClaimSubmission` mantém **apenas** uma lista de `required_task_ids`. Cada requisito de processo — coleta de documento, checagem automática, **aprovação do escritório parceiro** ou assinatura — é modelado como uma `Task` especializada.

```
Claim (1) ──┬───< Task >──┐
            │             │
            │             └───< RequiredDocument >─┐
            │                                     │
            └───< ClaimSubmission >───────────────┘
```

## 2. Por que Tasks como unidade de requisito?
1. **UX unificada** – Operadores e clientes interagem sempre com *tasks*; não há múltiplos conceitos de "pendência".
2. **Automação simples** – `ClaimSubmission.status == READY` ⇔ todas as `Task.status == COMPLETED`.
3. **Escalabilidade** – Adicionar um novo requisito = criar nova task; sem migrações de schema.
4. **Rastreabilidade jurídica** – `Task` do tipo `DOCUMENT_COLLECTION` referencia `RequiredDocument(s)`, preservando granularidade por arquivo.

## 3. Componentes-chave
| Entidade | Papel | Observações |
|----------|-------|-------------|
| **Task** | Unidade operacional. Tipos principais: `DOCUMENT_COLLECTION`, `AUTO_CHECK`, `REVIEW`, `ACTION`, `SIGNATURE`. | Usa metadata para especificar comportamentos específicos. |
| **RequiredDocument** | Catálogo de documentos exigidos pelo *claim*. | Usado por tasks de coleta; permite N documentos físicos via `DocumentValidation`. |
| **DocumentValidation** | Relaciona um `RequiredDocument` a N uploads físicos (PDF, imagem). | Permite múltiplos arquivos e revisões. |
| **ClaimSubmission** | Pacote formal enviado ao **escritório parceiro** (ex.: Carreira Advogados). | Contém `required_task_ids`; pronto quando todas as tasks concluídas. |

## 4. Fluxos Padrão
### 4.1 Submissão ao Escritório Parceiro (primeira análise)
1. Tasks de coleta & validação concluídas.
2. Cria-se `Task(type=REVIEW, metadata={"review_type": "partner_approval", "partner_id": "carreira"})` atribuída ao escritório.
3. Sistema gera `ClaimSubmission(name="Submissão Inicial")` com `required_task_ids` incluindo essa task.
4. Submissão fica `PENDING` até task de review mudar para `APPROVED`.

### 4.2 Protocolo Administrativo (após aprovação do parceiro)
1. Trigger: Task de aprovação do parceiro com `status == APPROVED`.
2. Nova task `AUTO_CHECK` certifica que número de protocolo interno foi gerado.
3. Cria-se `ClaimSubmission(name="Protocolo Administrativo")` (ou reusa a mesma) já pronta para INSS.

### 4.3 Protocolo Judicial
1. Trigger: `administrative_denied` (retorno do INSS).
2. Adiciona-se `Task(type=REVIEW, metadata={"review_type": "decision_analysis"})` para análise da decisão do INSS.
3. Gera-se `ClaimSubmission(name="Protocolo Judicial")` com tasks existentes + novas (`ACTION` para protocolo judicial, `SIGNATURE` se necessário).

## 5. Prós & Contras
### 👍 Prós
- **Consistência única**: Um mecanismo de bloqueio.
- **Baixo acoplamento**: `ClaimSubmission` não precisa conhecer detalhes de documentos.
- **Versionamento fácil**: Nova tentativa = nova submission, mesma lista de tasks.
- **Queries simples**: `SELECT ... FROM task WHERE id IN required_task_ids`.
- **Flexibilidade**: Metadata permite especialização sem explosão de tipos.

### 👎 Contras
- **Visibilidade de documentos indireta**: É preciso navegar `Task → RequiredDocument`.
- **Possível 'explosão' de tasks**: Mitigado agrupando múltiplos docs na mesma task.
- **Regras não-documentais**: Devem virar `AUTO_CHECK` tasks; disciplina de engenharia requerida.

## 6. DOs & DONTs
### ✅ DOs
1. Criar **TaskTypes** apenas quando necessário. Use metadata para especificidade.
2. Manter **RequiredDocument** para rastreabilidade, mas acessada via tasks.
3. Usar **cron/eventos** para marcar `AUTO_CHECK` automaticamente.
4. Guardar múltiplos uploads em **DocumentValidation** (ex.: laudo em 4 imagens).
5. Usar metadata rico para comportamentos específicos.

### ❌ DONTs
1. **Não** adicione `required_documents` ou `required_conditions` diretamente em `ClaimSubmission`.
2. **Não** crie múltiplas tasks idênticas para o mesmo documento—reutilize a mesma `DOCUMENT_COLLECTION` se possível.
3. **Não** misture lógica de submissão dentro de `Task`; mantenha `ClaimSubmission` como entidade formal separada.
4. **Não** crie novos TaskTypes sem justificativa técnica sólida.

## 7. Cenários de Uso & Anti-padrões
| Cenário | Abordagem Certa | Anti-padrão |
|---------|-----------------|-------------|
| Laudo médico com 4 imagens (2 boas, 2 ruins) | Uma `DOCUMENT_COLLECTION` + 4 `DocumentValidation` registros, aprovando somente os válidos. | 4 tasks distintas para cada imagem. |
| Condição "idade ≥ 65" | Task `AUTO_CHECK` avaliada por serviço diário. | Campo `required_conditions` textual dentro da submission. |
| Nova exigência de assinatura eletrônica | Criar task `SIGNATURE` e adicioná-la em `required_task_ids` das submissões relevantes. | Acrescentar coluna `needs_signature` em `ClaimSubmission`. |
| Análise jurídica complexa | Task `REVIEW` com metadata `{"review_type": "legal_analysis", "complexity": "high"}`. | Criar TaskType específico `LEGAL_ANALYSIS`. |
| Protocolo no órgão externo | Task `ACTION` com metadata `{"action_type": "protocol_submission", "target_agency": "inss"}`. | Criar TaskType específico `PROTOCOL_SUBMISSION`. |

## 8. Detalhamento dos TaskTypes

| TaskType | Descrição | Justificativa para Tipo Específico | Exemplos de Metadata |
|----------|-----------|-----------------------------------|---------------------|
| `DOCUMENT_COLLECTION` | Coleta e validação de documentos | Integração direta com RequiredDocument | `required_document_ids: List[int]` |
| `AUTO_CHECK` | Verificações automáticas | Comportamento automatizado específico | `condition: str`, `check_frequency: str` |
| `REVIEW` | Aprovações e análises | Workflow genérico de aprovação | `review_type: str`, `reviewer_id: str` |
| `ACTION` | Ações específicas | Workflow genérico de execução | `action_type: str`, `target_system: str` |
| `SIGNATURE` | Assinatura eletrônica/digital | Workflow específico com validação | `signature_type: str`, `document_url: str` |

## 9. Exemplos de Metadata por Contexto

### Tasks de REVIEW
```json
// Aprovação do parceiro
{"review_type": "partner_approval", "partner_id": "carreira"}

// Análise jurídica
{"review_type": "legal_analysis", "complexity": "high", "specialization": "previdenciario"}

// Revisão de decisão
{"review_type": "decision_analysis", "decision_source": "inss", "decision_type": "denial"}
```

### Tasks de ACTION
```json
// Protocolo judicial
{"action_type": "court_filing", "court_id": "123", "filing_type": "inicial"}

// Protocolo administrativo
{"action_type": "protocol_submission", "target_agency": "inss", "protocol_type": "administrative"}

// Envio de documentos
{"action_type": "document_submission", "recipient": "carreira", "submission_method": "email"}
```

## 10. Próximos Passos
1. **Modelagem** – Ajustar schemas conforme acima.
2. **Migração** – Converter requisitos existentes em tasks.
3. **UX** – Mostrar painel único de tasks; indicar quando todas completas → botão "Enviar Dossiê".
4. **Automação** – Implementar avaliador de `AUTO_CHECK` com eventos domain-driven.

## 11. Aprovação do Parceiro: Submission ou Task?

| Alternativa | Descrição | 👍 Prós | 👎 Contras |
|-------------|-----------|---------|------------|
| **A)** `ClaimSubmission` = pacote + status interno `PENDING_PARTNER` até escritório aprovar | Submissão carrega o estado de aprovação | • Menos objetos <br>• Fluxo linear | • Introduz segundo mecanismo de bloqueio (status + tasks) <br>• Difícil saber "quem precisa agir" <br>• Não reutiliza UI de tasks |
| **B)** Task `REVIEW` com metadata de parceiro dentro de `required_task_ids` (RECOMENDADO) | Submissão é macro; aprovação é task exigida | • Um único mecanismo de bloqueio (tasks) <br>• Visibilidade operacional clara ("task pendente no parceiro") <br>• Pode haver múltiplos parceiros (uma task por parceiro) <br>• Auditoria granular (quem aprovou, quando) | • Precisa garantir que task seja criada antes da submissão |

> **Escolha Recomendada:** **Alternativa B** – manter a aprovação do escritório parceiro como Task `REVIEW` com metadata específica dentro de `required_task_ids`. Assim seguimos o princípio "tudo que bloqueia é task", evitando estados paralelos e reutilizando analytics, notificações e SLA já embutidos no módulo de tasks.

## 12. Schemas de Referência (Pydantic)
Os modelos abaixo consolidam a estrutura proposta, servindo como base para implementação em FastAPI / SQLModel.

```python
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum
from datetime import datetime

# ---  Enums  --------------------------------------------------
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
    DOCUMENT_COLLECTION = "document_collection"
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

class SubmissionStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"  # aguardando tasks
    READY = "ready"      # todas tasks feitas
    SUBMITTED = "submitted"  # enviado p/ órgão externo
    ARCHIVED = "archived"

# ---  Entidades  ---------------------------------------------
class RequiredDocument(BaseModel):
    id: int
    claim_id: int
    name: str
    document_type: DocumentType
    is_mandatory: bool = True
    status: ValidationStatus = ValidationStatus.PENDING
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class DocumentValidation(BaseModel):
    id: int
    required_document_id: int
    document_id: int  # Upload físico
    status: ValidationStatus
    validated_by: Optional[str] = None
    validated_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime

class Task(BaseModel):
    id: int
    claim_id: int
    task_type: TaskType
    status: TaskStatus = TaskStatus.PENDING
    title: str
    assigned_to: Optional[str] = None  # e-mail ou UUID do parceiro/usuário
    metadata: dict = Field(default_factory=dict)  # especificidade via metadata
    created_at: datetime
    updated_at: datetime

class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    name: str  # ex.: "Submissão Inicial", "Protocolo Administrativo", "Protocolo Judicial"
    status: SubmissionStatus = SubmissionStatus.DRAFT
    required_task_ids: List[int] = []
    version: int = 1
    description: Optional[str] = None
    triggered_by: Optional[str] = None  # ex.: "all_tasks_completed"
    related_submission_id: Optional[int] = None
    external_protocol_number: Optional[str] = None
    stage_reference: Optional[str] = None  # vinculação com Claim.stage se necessário
    created_at: datetime
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    updated_at: datetime
```

> Estes modelos podem ser adaptados para ORM (SQLModel / SQLAlchemy) mantendo a mesma semântica de campos e enums.

---
*Documento gerado em 03-07-2025 consolidando decisões arquiteturais para o módulo de dossiês - Versão 1.0*
