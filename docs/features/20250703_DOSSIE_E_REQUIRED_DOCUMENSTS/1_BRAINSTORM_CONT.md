# Cenários Arquiteturais: ClaimSubmission x Task x RequiredDocuments

## Resumo Executivo

### Decisão Recomendada: **ClaimSubmission Independente**

**Contexto:** Protocolo administrativo (INSS) seguido de protocolo judicial (se negado)

**Arquitetura:**
- `ClaimSubmission` independente de `Task`
- Relacionamento simples com `RequiredDocuments` via lista de IDs
- Campos de contexto: `triggered_by`, `related_submission_id`

**Justificativa:**
- Protocolo é **submissão formal**, não tarefa operacional
- Flexibilidade para protocolo judicial condicional
- Simplicidade sem perder rastreabilidade
- Preparado para automação futura

### Fluxo Jurídico Visualizado

```mermaid
flowchart TD
    A[Caso BPC Loas] --> B[Coleta de Documentos]
    B --> C[Instrução do Caso]
    C --> D[Protocolo Administrativo INSS]

    D --> E{Resultado INSS}
    E -->|Aprovado| F[Benefício Concedido]
    E -->|Negado| G[Protocolo Judicial]

    G --> H{Resultado Judicial}
    H -->|Procedente| I[Benefício Concedido]
    H -->|Improcedente| J[Caso Encerrado]

    subgraph "Documentos Necessários"
        K[RG do Aplicante]
        L[CPF do Aplicante]
        M[Laudo Médico]
        N[Comprovante de Residência]
        O[Declaração de Composição Familiar]
        P[Decisão Administrativa INSS]
        Q[Procuração para Ação Judicial]
    end

    subgraph "Protocolo Administrativo"
        D --> R[ClaimSubmission INITIAL]
        R --> S[Documentos: RG, CPF, Laudo, Comp. Residência, Declaração]
    end

    subgraph "Protocolo Judicial"
        G --> T[ClaimSubmission LITIGATION]
        T --> U[Documentos: Todos anteriores + Decisão INSS + Procuração]
    end

    style D fill:#e1f5fe
    style G fill:#fff3e0
    style R fill:#e8f5e8
    style T fill:#fce4ec
```

## Contexto da Análise

Com base no brainstorm anterior, precisamos definir como o `ClaimSubmission` (Dossiê) se relaciona com `Task` e `RequiredDocuments`. Esta decisão impacta diretamente:

- **UX**: Como o cliente visualiza e interage com o dossiê
- **Workflow**: Como as tarefas e documentos são organizados
- **Flexibilidade**: Capacidade de adaptar a novos cenários
- **Complexidade**: Manutenção e evolução do sistema

## Cenário 1: ClaimSubmission como Tipo de Task

### Estrutura
```
Claim (1:N) → Task
└── TaskType: "submission" (ClaimSubmission é uma Task especial)
```

### Implementação
```python
class TaskType(str, Enum):
    DOCUMENT_COLLECTION = "document_collection"
    VALIDATION = "validation"
    SUBMISSION = "submission"  # ClaimSubmission é um tipo de Task
    REVIEW = "review"

class Task(BaseModel):
    id: int
    claim_id: int
    task_type: TaskType
    title: str
    status: str
    # Campos específicos para submission
    submission_type: Optional[SubmissionType] = None  # initial, final, litigation
    required_document_ids: List[int] = []
    version: Optional[int] = None
    created_at: datetime
```

### Exemplo Prático (Fluxo Jurídico Real)
```python
# Fluxo de um caso BPC Loas - do protocolo administrativo ao judicial

# Tarefas operacionais
task_coleta = Task(
    id=1, claim_id=123, task_type=TaskType.DOCUMENT_COLLECTION,
    title="Coleta e Validação de Documentos", status="completed"
)

task_instrucao = Task(
    id=2, claim_id=123, task_type=TaskType.VALIDATION,
    title="Instrução do Caso", status="completed"
)

# ClaimSubmission como Task - Protocolo Administrativo
task_protocolo_admin = Task(
    id=3, claim_id=123, task_type=TaskType.SUBMISSION,
    title="Protocolo Administrativo - INSS", status="pending_review",
    submission_type=SubmissionType.INITIAL,
    required_document_ids=[1, 2, 3, 4, 5],  # RG, CPF, Laudo Médico, Comp. Residência, Declaração Renda
    version=1
)

# Se perder no administrativo, nova Task para protocolo judicial
task_protocolo_judicial = Task(
    id=4, claim_id=123, task_type=TaskType.SUBMISSION,
    title="Protocolo Judicial - Ação Previdenciária", status="pending",
    submission_type=SubmissionType.LITIGATION,
    required_document_ids=[1, 2, 3, 4, 5, 6, 7],  # Docs anteriores + Decisão INSS + Procuração
    version=1
)
```

### ✅ Prós
- **Simplicidade arquitetural**: Uma entidade menos para gerenciar
- **Workflow unificado**: Todas as ações do caso são "tasks"
- **Compatibilidade**: Aproveita toda a infraestrutura existente de Task
- **Visão linear**: Cliente vê dossiê como mais uma etapa do processo
- **Facilidade de implementação**: Extensão natural da arquitetura atual

### ❌ Contras
- **Sobrecarga semântica**: Task acumula responsabilidades demais
- **Flexibilidade limitada**: Difícil adicionar funcionalidades específicas de dossiê
- **Queries complexas**: Filtrar submissions dentro de tasks gera SQL complexo
- **Violação de princípios**: Single Responsibility Principle violado
- **Dificuldade de analytics**: Submissions misturadas com outras tasks
- **Limitações futuras**: Dossiê pode precisar de funcionalidades que não fazem sentido para Task

## Cenário 2: ClaimSubmission Independente de Task

### Estrutura
```
Claim (1:N) → ClaimSubmission
Claim (1:N) → RequiredDocuments
ClaimSubmission (N:N) → RequiredDocuments
```

### Implementação
```python
class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    submission_type: SubmissionType
    status: SubmissionStatus
    version: int = 1
    title: str
    description: Optional[str] = None
    required_document_ids: List[int] = []
    comments: Optional[str] = None
    submitted_at: datetime
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class RequiredDocument(BaseModel):
    id: int
    claim_id: int
    name: str
    document_type: DocumentType
    status: ValidationStatus
    # Não há referência direta a Task
    created_at: datetime
```

### Exemplo Prático (Fluxo Jurídico Real)
```python
# Documentos coletados durante a instrução do caso BPC Loas
required_docs = [
    RequiredDocument(id=1, claim_id=123, name="RG do Aplicante", status="approved"),
    RequiredDocument(id=2, claim_id=123, name="CPF do Aplicante", status="approved"),
    RequiredDocument(id=3, claim_id=123, name="Laudo Médico", status="approved"),
    RequiredDocument(id=4, claim_id=123, name="Comprovante de Residência", status="approved"),
    RequiredDocument(id=5, claim_id=123, name="Declaração de Composição Familiar", status="approved"),
    RequiredDocument(id=6, claim_id=123, name="Decisão Administrativa INSS", status="pending"),
    RequiredDocument(id=7, claim_id=123, name="Procuração para Ação Judicial", status="pending")
]

# Protocolo Administrativo - independente de task
protocolo_administrativo = ClaimSubmission(
    id=1, claim_id=123,
    submission_type=SubmissionType.INITIAL,
    status=SubmissionStatus.PENDING,
    title="Protocolo Administrativo - Requerimento BPC",
    description="Submissão inicial do requerimento administrativo junto ao INSS",
    required_document_ids=[1, 2, 3, 4, 5],  # Documentos básicos para requerimento
    version=1
)

# Protocolo Judicial - só acontece se perder no administrativo
protocolo_judicial = ClaimSubmission(
    id=2, claim_id=123,
    submission_type=SubmissionType.LITIGATION,
    status=SubmissionStatus.PENDING,
    title="Protocolo Judicial - Ação Previdenciária",
    description="Ajuizamento de ação judicial após indeferimento administrativo",
    required_document_ids=[1, 2, 3, 4, 5, 6, 7],  # Todos os docs + decisão INSS + procuração
    version=1
)

# Cenário: Protocolo administrativo aprovado - não precisa do judicial
# Cenário: Protocolo administrativo negado - ativa o judicial
```

### ✅ Prós
- **Responsabilidade clara**: ClaimSubmission tem propósito específico
- **Flexibilidade total**: Pode evoluir independentemente de Task
- **Analytics simples**: Fácil consultar apenas submissions
- **Controle granular**: Versionamento e aprovação independentes
- **Escalabilidade**: Fácil adicionar funcionalidades específicas de dossiê
- **Separação de conceitos**: Dossiê é diferente de tarefa operacional

### ❌ Contras
- **Complexidade adicional**: Mais uma entidade para gerenciar
- **Sincronização**: Necessário manter consistência entre Task e ClaimSubmission
- **Possível confusão**: Cliente pode não entender diferença entre task e submission
- **Overhead**: Mais tabelas, mais joins, mais complexidade de queries
- **Desenvolvimento**: Mais endpoints, mais validações, mais testes

## Cenário 3: ClaimSubmission Relacionado com Task

### Estrutura
```
Claim (1:N) → Task
Task (1:N) → ClaimSubmission
ClaimSubmission (N:N) → RequiredDocuments
```

### Implementação
```python
class Task(BaseModel):
    id: int
    claim_id: int
    title: str
    status: str
    task_type: str
    created_at: datetime

class ClaimSubmission(BaseModel):
    id: int
    task_id: int  # Ligado a uma Task específica
    claim_id: int
    submission_type: SubmissionType
    status: SubmissionStatus
    version: int = 1
    title: str
    required_document_ids: List[int] = []
    created_at: datetime
```

### Exemplo Prático (Fluxo Jurídico Real)
```python
# Task que gera protocolo administrativo
task_protocolo_admin = Task(
    id=5, claim_id=123,
    title="Protocolo Administrativo - INSS",
    status="in_progress",
    task_type="administrative_filing"
)

# Task que gera protocolo judicial (condicional)
task_protocolo_judicial = Task(
    id=6, claim_id=123,
    title="Protocolo Judicial - Ação Previdenciária",
    status="pending",
    task_type="judicial_filing"
)

# Submissions da task administrativa
submission_admin_v1 = ClaimSubmission(
    id=1, task_id=5, claim_id=123,
    submission_type=SubmissionType.INITIAL,
    status=SubmissionStatus.REJECTED,
    title="Protocolo Administrativo - Versão 1",
    required_document_ids=[1, 2, 3, 4, 5],
    version=1,
    comments="Rejeitado por falta de laudo médico atualizado"
)

submission_admin_v2 = ClaimSubmission(
    id=2, task_id=5, claim_id=123,
    submission_type=SubmissionType.INITIAL,
    status=SubmissionStatus.APPROVED,
    title="Protocolo Administrativo - Versão 2",
    required_document_ids=[1, 2, 3, 4, 5],  # Mesmo docs, laudo atualizado
    version=2,
    comments="Aprovado para protocolo no INSS"
)

# Submission judicial (só acontece se administrativo for negado pelo INSS)
submission_judicial = ClaimSubmission(
    id=3, task_id=6, claim_id=123,
    submission_type=SubmissionType.LITIGATION,
    status=SubmissionStatus.PENDING,
    title="Protocolo Judicial - Ação Previdenciária",
    required_document_ids=[1, 2, 3, 4, 5, 6, 7],  # Docs anteriores + decisão INSS + procuração
    version=1,
    comments="Ajuizamento após indeferimento administrativo"
)
```

### ✅ Prós
- **Rastreabilidade**: Cada submission vinculada a uma task específica
- **Workflow claro**: Task de "montagem" → Submissions
- **Versionamento**: Múltiplas tentativas por task
- **Organização**: Submissions agrupadas por contexto/etapa
- **Controle**: Task pode ter regras específicas para suas submissions

### ❌ Contras
- **Dependência rígida**: Submission sempre precisa de uma Task
- **Complexidade**: Relacionamento adicional para gerenciar
- **Limitação**: Submissions não podem ser independentes de tasks
- **Overhead**: Queries precisam sempre incluir Task
- **Confusão**: Cliente pode não entender por que submission está "dentro" de task

## Cenário 4: ClaimSubmission Relacionado Diretamente com RequiredDocuments

### Estrutura
```
Claim (1:N) → RequiredDocuments
RequiredDocuments (N:N) → ClaimSubmission
Task (N:N) → RequiredDocuments
```

### Implementação
```python
class RequiredDocumentSubmission(BaseModel):
    """Tabela de junção N:N entre RequiredDocument e ClaimSubmission"""
    id: int
    required_document_id: int
    claim_submission_id: int
    included_at: datetime
    notes: Optional[str] = None

class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    submission_type: SubmissionType
    status: SubmissionStatus
    version: int = 1
    title: str
    created_at: datetime

    # Relacionamento via tabela de junção
    def get_required_documents(self):
        return RequiredDocument.filter(
            RequiredDocument.id.in_(
                select(RequiredDocumentSubmission.required_document_id)
                .where(RequiredDocumentSubmission.claim_submission_id == self.id)
            )
        )
```

### Exemplo Prático
```python
# Documentos do caso
rg_aplicante = RequiredDocument(id=1, name="RG do Aplicante", status="approved")
rg_mae = RequiredDocument(id=2, name="RG da Mãe", status="approved")
laudo_medico = RequiredDocument(id=3, name="Laudo Médico", status="pending")
comprovante_residencia = RequiredDocument(id=4, name="Comprovante de Residência", status="approved")

# Dossiê parcial (apenas documentos aprovados)
dossie_parcial = ClaimSubmission(
    id=1, claim_id=123,
    submission_type=SubmissionType.INITIAL,
    title="Dossiê Parcial - Documentos Básicos",
    status=SubmissionStatus.PENDING
)

# Relacionamentos N:N
RequiredDocumentSubmission(required_document_id=1, claim_submission_id=1)  # RG Aplicante
RequiredDocumentSubmission(required_document_id=2, claim_submission_id=1)  # RG Mãe
RequiredDocumentSubmission(required_document_id=4, claim_submission_id=1)  # Comprovante

# Dossiê completo (quando laudo médico estiver pronto)
dossie_completo = ClaimSubmission(
    id=2, claim_id=123,
    submission_type=SubmissionType.FINAL,
    title="Dossiê Completo - Todos os Documentos",
    status=SubmissionStatus.PENDING
)

# Relacionamentos N:N para dossiê completo
RequiredDocumentSubmission(required_document_id=1, claim_submission_id=2)  # RG Aplicante
RequiredDocumentSubmission(required_document_id=2, claim_submission_id=2)  # RG Mãe
RequiredDocumentSubmission(required_document_id=3, claim_submission_id=2)  # Laudo Médico
RequiredDocumentSubmission(required_document_id=4, claim_submission_id=2)  # Comprovante
```

### ✅ Prós
- **Flexibilidade máxima**: Qualquer combinação de documentos em qualquer submission
- **Reutilização**: Mesmo documento pode estar em múltiplas submissions
- **Granularidade**: Controle fino sobre quais documentos incluir
- **Evolutivo**: Fácil adicionar/remover documentos de submissions existentes
- **Analytics poderoso**: Consultas complexas sobre quais documentos estão em quais submissions

### ❌ Contras
- **Complexidade alta**: Tabela de junção adiciona overhead significativo
- **Queries complexas**: Sempre precisará de joins para consultar documentos
- **Manutenção**: Relacionamentos N:N são mais difíceis de manter
- **Performance**: Queries podem ser lentas com muitos documentos
- **Inconsistência**: Possível ter submissions com documentos não aprovados

## Cenário 5: Híbrido - ClaimSubmission com Task Optional

### Estrutura
```
Claim (1:N) → ClaimSubmission
ClaimSubmission (N:1) → Task [OPTIONAL]
ClaimSubmission (N:N) → RequiredDocuments
```

### Implementação
```python
class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    task_id: Optional[int] = None  # Opcional - pode ou não estar ligado a uma Task
    submission_type: SubmissionType
    status: SubmissionStatus
    version: int = 1
    title: str
    description: Optional[str] = None
    required_document_ids: List[int] = []
    is_automatic: bool = False  # Se foi gerado automaticamente
    trigger_event: Optional[str] = None  # Ex: "all_documents_approved"
    created_at: datetime
```

### Exemplo Prático
```python
# Dossiê automático (sem task específica)
dossie_automatico = ClaimSubmission(
    id=1, claim_id=123,
    task_id=None,  # Não vinculado a nenhuma task
    submission_type=SubmissionType.INITIAL,
    title="Dossiê Automático - Documentos Básicos",
    status=SubmissionStatus.PENDING,
    required_document_ids=[1, 2, 4],
    is_automatic=True,
    trigger_event="basic_documents_approved"
)

# Dossiê manual (vinculado a task específica)
task_montagem = Task(id=5, title="Montagem do Dossiê Final")
dossie_manual = ClaimSubmission(
    id=2, claim_id=123,
    task_id=5,  # Vinculado a task específica
    submission_type=SubmissionType.FINAL,
    title="Dossiê Final - Revisão Manual",
    status=SubmissionStatus.PENDING,
    required_document_ids=[1, 2, 3, 4],
    is_automatic=False
)
```

### ✅ Prós
- **Flexibilidade total**: Suporta dossiês automáticos e manuais
- **Evolutivo**: Permite diferentes workflows sem quebrar o sistema
- **Simplicidade quando necessário**: Dossiês simples não precisam de Task
- **Rastreabilidade quando necessário**: Dossiês complexos podem ter Task
- **Futuro**: Preparado para automação e diferentes cenários

### ❌ Contras
- **Complexidade conceitual**: Dois tipos de submissions podem confundir
- **Validações condicionais**: Regras diferentes para automático vs manual
- **Queries condicionais**: Precisa tratar task_id NULL em muitos lugares
- **Testes**: Mais cenários para testar e validar

## Análise Específica: Protocolo Administrativo vs Judicial

### Contexto do Fluxo Jurídico Real

No fluxo jurídico da Lexter, temos duas **submissões distintas** que podem acontecer:

1. **Protocolo Administrativo**: Primeira tentativa junto ao INSS
2. **Protocolo Judicial**: Só acontece se o administrativo for negado

### Questões Centrais

#### 1. "Faz sentido ClaimSubmission ser uma Task?"

**✅ Argumentos A Favor:**
- **Visibilidade operacional**: Aparece no workflow como qualquer outra atividade
- **Simplicidade**: Reutiliza toda infraestrutura existente de Task
- **Rastreabilidade**: Fácil ver quando protocolo foi iniciado/concluído
- **Comentários**: Pode usar TaskComments para feedback do parceiro

**❌ Argumentos Contra:**
- **Responsabilidade confusa**: Task acumula conceitos diferentes (atividade vs submissão)
- **Flexibilidade limitada**: Protocolos podem precisar de funcionalidades específicas
- **Analytics complexos**: Mistura dados operacionais com dados de submissão
- **Violação conceitual**: Protocolo não é uma "tarefa" no sentido tradicional

#### 2. "Faz sentido ser ClaimSubmission com task_id linkada?"

**✅ Argumentos A Favor:**
- **Rastreabilidade**: Sempre sabemos qual task gerou a submissão
- **Workflow claro**: Task "Protocolo Administrativo" → ClaimSubmission
- **Versionamento**: Múltiplas tentativas organizadas por task
- **Contexto**: Submissão sempre tem contexto operacional

**❌ Argumentos Contra:**
- **Dependência rígida**: Submissão sempre precisa de uma task
- **Complexidade**: Relacionamento adicional sem benefício claro
- **Limitação futura**: E se quisermos submissões automáticas?
- **Overhead**: Sempre precisa criar task para fazer submissão

#### 3. "E a relação com RequiredDocuments?"

**📋 Cenário Real:**
```python
# Protocolo Administrativo
protocolo_admin = ClaimSubmission(
    required_document_ids=[1, 2, 3, 4, 5],  # RG, CPF, Laudo, Comp. Residência, Declaração
    title="Protocolo Administrativo - INSS"
)

# Protocolo Judicial (se perder no administrativo)
protocolo_judicial = ClaimSubmission(
    required_document_ids=[1, 2, 3, 4, 5, 6, 7],  # Docs anteriores + Decisão INSS + Procuração
    title="Protocolo Judicial - Ação Previdenciária"
)
```

**✅ Lista Simples de IDs:**
- **Simplicidade**: Fácil de implementar e entender
- **Performance**: Queries simples, sem joins complexos
- **Flexibilidade**: Qualquer combinação de documentos

**❌ Alternativas Mais Complexas:**
- **N:N com tabela de junção**: Overkill para esse caso
- **Dependência de Task**: Limita flexibilidade desnecessariamente

### Análise por Cenário no Contexto Jurídico

#### Cenário 1: ClaimSubmission como Task
```python
# Vantagem: Visibilidade total no workflow
task_protocolo_admin = Task(
    id=3, task_type=TaskType.SUBMISSION,
    title="Protocolo Administrativo - INSS",
    submission_type=SubmissionType.INITIAL,
    status="pending_review"
)

# Desvantagem: Mistura conceitos
# - Task deveria ser "atividade operacional"
# - Protocolo é "submissão formal externa"
```

#### Cenário 2: ClaimSubmission Independente
```python
# Vantagem: Clareza conceitual
protocolo_administrativo = ClaimSubmission(
    submission_type=SubmissionType.INITIAL,
    title="Protocolo Administrativo - INSS",
    required_document_ids=[1, 2, 3, 4, 5]
)

# Desvantagem: Pode ficar "solto" no workflow
# - Como o usuário sabe quando foi iniciado?
# - Como rastrear atividades relacionadas?
```

#### Cenário 3: ClaimSubmission com Task Linkada
```python
# Vantagem: Melhor de ambos os mundos
task_protocolo = Task(
    id=5, title="Protocolo Administrativo - INSS",
    task_type="administrative_filing"
)

submission_protocolo = ClaimSubmission(
    task_id=5,  # Linkada à task
    submission_type=SubmissionType.INITIAL,
    required_document_ids=[1, 2, 3, 4, 5]
)

# Desvantagem: Complexidade adicional
# - Sempre precisa criar task para fazer submissão
# - Relacionamento que pode não ser necessário
```

### Recomendação para o Fluxo Jurídico

**Para o contexto específico da Lexter:**

1. **Protocolo Administrativo**: Sempre acontece após instrução → **Previsível**
2. **Protocolo Judicial**: Só acontece se administrativo negado → **Condicional**
3. **Ambos são formais**: Não são "tarefas operacionais" → **Submissões**

**Recomendação: Cenário 2 (ClaimSubmission Independente) com ajustes:**

```python
class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    submission_type: SubmissionType  # INITIAL, LITIGATION
    status: SubmissionStatus
    title: str
    required_document_ids: List[int] = []

    # Campos para contexto do workflow
    triggered_by: Optional[str] = None  # "case_instruction_completed", "administrative_denied"
    related_submission_id: Optional[int] = None  # Protocolo judicial referencia o administrativo

    submitted_at: datetime
    reviewed_at: Optional[datetime] = None
    created_at: datetime
```

## Recomendação com Base nos Cenários

### Análise dos Impactos por Domínio

#### **UX/Cliente**
- **Melhor**: Cenário 2 (Independente) ou 5 (Híbrido)
- **Pior**: Cenário 1 (Como Task)

#### **Simplicidade Técnica**
- **Melhor**: Cenário 1 (Como Task)
- **Pior**: Cenário 4 (N:N com RequiredDocuments)

#### **Flexibilidade Futura**
- **Melhor**: Cenário 5 (Híbrido) ou 2 (Independente)
- **Pior**: Cenário 1 (Como Task)

#### **Performance**
- **Melhor**: Cenário 1 (Como Task) ou 2 (Independente)
- **Pior**: Cenário 4 (N:N com RequiredDocuments)

### Recomendação Final: **Cenário 2 (ClaimSubmission Independente) com Contexto Jurídico**

**Justificativa baseada no fluxo jurídico real:**

1. **Clareza conceitual**: Protocolo administrativo e judicial são **submissões formais**, não tarefas operacionais
2. **Flexibilidade**: Permite protocolo judicial condicional (só se administrativo negado)
3. **Simplicidade**: Não força relacionamento com Task quando desnecessário
4. **Rastreabilidade**: Campos `triggered_by` e `related_submission_id` mantêm contexto
5. **Futuro**: Preparado para automação (ex: protocolo judicial automático após negativa)

**Implementação específica para o contexto jurídico:**
```python
class SubmissionType(str, Enum):
    INITIAL = "initial"              # Protocolo Administrativo
    LITIGATION = "litigation"        # Protocolo Judicial
    APPEAL = "appeal"                # Recursos (futuro)
    SETTLEMENT = "settlement"        # Acordos (futuro)

class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    submission_type: SubmissionType
    status: SubmissionStatus
    version: int = 1
    title: str
    description: Optional[str] = None
    required_document_ids: List[int] = []  # Lista simples - performance e simplicidade

    # Contexto do workflow jurídico
    triggered_by: Optional[str] = None  # "case_instruction_completed", "administrative_denied"
    related_submission_id: Optional[int] = None  # Protocolo judicial referencia o administrativo
    external_protocol_number: Optional[str] = None  # Número do protocolo no INSS/TRF

    # Comentários e feedback
    comments: Optional[str] = None
    partner_feedback: Optional[str] = None

    # Timestamps
    submitted_at: datetime
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
```

**Exemplo de uso no fluxo jurídico:**
```python
# Protocolo administrativo (automático após instrução)
protocolo_admin = ClaimSubmission(
    claim_id=123,
    submission_type=SubmissionType.INITIAL,
    title="Protocolo Administrativo - Requerimento BPC",
    required_document_ids=[1, 2, 3, 4, 5],
    triggered_by="case_instruction_completed"
)

# Protocolo judicial (condicional, referencia o administrativo)
protocolo_judicial = ClaimSubmission(
    claim_id=123,
    submission_type=SubmissionType.LITIGATION,
    title="Protocolo Judicial - Ação Previdenciária",
    required_document_ids=[1, 2, 3, 4, 5, 6, 7],
    triggered_by="administrative_denied",
    related_submission_id=protocolo_admin.id
)
```

**Vantagens desta abordagem:**
- ✅ **Protocolo não é task**: Conceitos bem separados
- ✅ **Flexibilidade**: Protocolo judicial só existe se necessário
- ✅ **Rastreabilidade**: `triggered_by` e `related_submission_id` mantêm contexto
- ✅ **Simplicidade**: Lista simples de `required_document_ids`
- ✅ **Performance**: Queries simples, sem joins complexos
- ✅ **Futuro**: Preparado para automação e novos tipos de submissão

**Próximos passos:**
1. Prototipar com dados reais de BPC Loas
2. Validar UX: como mostrar protocolo administrativo vs judicial
3. Definir regras de negócio para criação automática de protocolo judicial
4. Implementar campos de feedback do parceiro (`partner_feedback`)
5. Testar performance com volume esperado de submissões
