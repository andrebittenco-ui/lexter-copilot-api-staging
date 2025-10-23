# Dossie

## Contexto

Análise de uma feature de dossiê para comunicação entre startup e escritórios de advocacia parceiros.

É importante analisar diferentes cenários e casos de uso para evitar escolhas de entidades, atributos e relacionamentos que possam limitar a evolução do sistema, especialmente em aspectos como analytics e flexibilidade para novos requisitos.

A interface atual está otimizada para o caso de uso específico do momento, porém pode não estar preparada para cenários futuros ou pode estar sendo um overengineering de uma entidade potencialmente desnecessária.

Participantes do processo: Aplicante, Lexter, Escritório Parceiro

## Entidades

- `Claim`: Casos em andamento. Seria a entidade principal, relação 1 para 1 com o aplicante
    - Possui o stage, que define a etapa do funil do caso

- `Task`: Tarefas de um caso. Relação N para 1 com o Claim
    - Relação N para 1 com RequiredDocument (várias tarefas podem usar o mesmo documento requerido)

- `TaskComments`: Comentários de uma tarefa. Relação 1 para N com o Task

- `Messages`: Mensagens de uma conversa entre a startup e o aplicante. Relação 1 para N com o Claim
    - Mensagens podem ter documentos anexados

- `Documentos`: Documentos do caso. Relação 1 para N com o Claim
    - Relação N para N com RequiredDocument (um documento pode atender múltiplos requisitos)

- `RequiredDocuments`:
    - Documentos necessários para um caso
    - Relação 1 para N com o Claim (cada caso tem seus documentos requeridos)
    - Relação 1 para N com Task (um documento requerido pode ser usado em várias tarefas)
    - Relação N para N com Documentos (um documento requerido pode ter vários documentos enviados)
    - Possui tipo de documento e tipo de pessoa (ex: RG do Aplicante, RG da Mãe)
    - Status único por documento requerido, independente das tarefas

- `ClaimSubmission` (Dossie): Submissão formal de documentos/informações do caso para aprovação do parceiro
    - Relação 1 para N com o Claim (um caso pode ter várias submissões)
    - Relação N para N com RequiredDocuments (uma submissão inclui múltiplos documentos requeridos)
    - Possui tipo (inicial, final, judicialização) e status (pendente, aprovado, rejeitado)
    - Permite tracking de versões e histórico de aprovações

## Problema Identificado

**Situação atual**: `Task` → `RequiredDocument` (1:1), mas isso cria problemas quando documentos são necessários para múltiplas etapas/tarefas do processo.

**Exemplo do problema com documentos específicos**:
- RG do Aplicante é coletado na "Coleta Inicial de Documentos" ✅
- RG do Aplicante é necessário também para "Validação de Identidade"
- RG do Aplicante é necessário também para "Montagem do Dossiê Final"
- RG da Mãe é coletado na "Coleta de Documentos Familiares" ✅
- RG da Mãe é necessário também para "Validação de Composição Familiar"
- RG da Mãe é necessário também para "Montagem do Dossiê Final"

**Exemplo do problema com diferentes pessoas**:
- RG do Aplicante (obrigatório para identificação)
- RG da Mãe (obrigatório se mora junto, para composição familiar)
- RG do Pai (obrigatório se mora junto, para composição familiar)
- RG do Filho (obrigatório se mora junto, para composição familiar)

Como lidar com isso? Criar múltiplos RequiredDocuments para o mesmo tipo de documento? Ou ter uma arquitetura que permita reutilização eficiente?

## Cenários Arquiteturais

### Opção 1: Arquitetura Atual (Task → RequiredDocument)
**Estrutura**: `Task` (1:1) → `RequiredDocument` (1:N) → `Document`

```python
# Exemplo: RGs de diferentes pessoas necessários em múltiplas tarefas
# Task 1: Coleta Inicial de Documentos
required_doc_rg_aplicante_coleta = RequiredDocument(
    id=1, task_id=1, name="RG do Aplicante - Coleta Inicial"
)
required_doc_rg_mae_coleta = RequiredDocument(
    id=2, task_id=1, name="RG da Mãe - Coleta Inicial"
)

# Task 2: Validação de Identidade
required_doc_rg_aplicante_validacao = RequiredDocument(
    id=3, task_id=2, name="RG do Aplicante - Validação Identidade"
)

# Task 3: Validação de Composição Familiar
required_doc_rg_mae_familiar = RequiredDocument(
    id=4, task_id=3, name="RG da Mãe - Validação Familiar"
)
required_doc_rg_pai_familiar = RequiredDocument(
    id=5, task_id=3, name="RG do Pai - Validação Familiar"
)

# Task 4: Montagem do Dossiê Final
required_doc_rg_aplicante_dossie = RequiredDocument(
    id=6, task_id=4, name="RG do Aplicante - Montagem Dossiê"
)
required_doc_rg_mae_dossie = RequiredDocument(
    id=7, task_id=4, name="RG da Mãe - Montagem Dossiê"
)
required_doc_rg_pai_dossie = RequiredDocument(
    id=8, task_id=4, name="RG do Pai - Montagem Dossiê"
)
```

#### ✅ Prós
- Arquitetura simples e direta
- Cada tarefa tem controle total sobre seus documentos
- Fácil de implementar e entender
- Não há dependências complexas entre tarefas

#### ❌ Contras
- **Duplicação excessiva**: RG do Aplicante aparece 3x, RG da Mãe aparece 3x, RG do Pai aparece 2x
- **Inconsistência de dados**: RG pode estar aprovado em uma tarefa e pendente em outra
- **UX extremamente confusa**: Cliente não entende por que precisa reenviar documentos já enviados
- **Coleta descoordenada**: Documentos solicitados em momentos diferentes sem visão global
- **Frustração do cliente**: "Por que não pediram tudo de uma vez?"
- **Dificuldade de analytics**: Impossível saber quantos RGs únicos foram coletados
- **Manutenção complexa**: Alterações em um tipo de documento precisam ser replicadas em múltiplas tarefas

### Opção 2: Arquitetura Invertida (RequiredDocument → Task)
**Estrutura**: `RequiredDocument` (1:N) → `Task` → `Claim`

```python
# Exemplo: RGs específicos reutilizados em múltiplas tarefas
required_doc_rg_aplicante = RequiredDocument(
    id=1, name="RG do Aplicante", document_type="identification",
    description="Documento de identidade do requerente principal"
)
required_doc_rg_mae = RequiredDocument(
    id=2, name="RG da Mãe", document_type="identification",
    description="Documento de identidade da mãe do requerente"
)
required_doc_rg_pai = RequiredDocument(
    id=3, name="RG do Pai", document_type="identification",
    description="Documento de identidade do pai do requerente"
)

# Tarefas que usam o RG do Aplicante
task_coleta_aplicante = Task(id=1, required_document_id=1, name="Coleta Inicial")
task_validacao_identidade = Task(id=2, required_document_id=1, name="Validação Identidade")
task_montagem_dossie_aplicante = Task(id=3, required_document_id=1, name="Montagem Dossiê")

# Tarefas que usam o RG da Mãe
task_coleta_familiar = Task(id=4, required_document_id=2, name="Coleta Documentos Familiares")
task_validacao_familiar = Task(id=5, required_document_id=2, name="Validação Composição Familiar")
task_montagem_dossie_mae = Task(id=6, required_document_id=2, name="Montagem Dossiê")

# Tarefas que usam o RG do Pai
task_validacao_familiar_pai = Task(id=7, required_document_id=3, name="Validação Composição Familiar")
task_montagem_dossie_pai = Task(id=8, required_document_id=3, name="Montagem Dossiê")
```

#### ✅ Prós
- **Coleta coordenada**: Todos os documentos necessários identificados desde o início
- **Reutilização eficiente**: Cada documento (RG Aplicante, RG Mãe, RG Pai) coletado apenas uma vez
- **Consistência de dados**: Status único por documento específico
- **UX excelente**: Cliente entende claramente o que já enviou e o que está pendente
- **Visão global**: Cliente vê progresso em todas as etapas simultaneamente
- **Analytics precisos**: Fácil contar documentos únicos por pessoa e por tipo
- **Manutenção simples**: Alteração em um documento afeta todas as tarefas relacionadas automaticamente

#### ❌ Contras
- **Complexidade arquitetural**: Relações mais complexas
- **Dependências entre tarefas**: Tarefa pode depender de documento de outra tarefa
- **Flexibilidade reduzida**: Difícil ter validações diferentes por tarefa
- **Migração complexa**: Mudança significativa da arquitetura atual

### Opção 3: Híbrida (DocumentType + RequiredDocument)
**Estrutura**: `DocumentType` (1:N) → `RequiredDocument` (1:1) → `Task`

```python
# Exemplo: Tipo de documento centralizado
document_type_rg = DocumentType(id=1, name="RG", description="Documento de Identificação")

# RGs específicos para diferentes tarefas
required_doc_rg_aplicante_coleta = RequiredDocument(
    id=1, document_type_id=1, task_id=1,
    name="RG do Aplicante", validation_rules="basic_validation"
)
required_doc_rg_aplicante_validacao = RequiredDocument(
    id=2, document_type_id=1, task_id=2,
    name="RG do Aplicante", validation_rules="identity_validation"
)
required_doc_rg_mae_familiar = RequiredDocument(
    id=3, document_type_id=1, task_id=3,
    name="RG da Mãe", validation_rules="family_validation"
)
required_doc_rg_pai_familiar = RequiredDocument(
    id=4, document_type_id=1, task_id=3,
    name="RG do Pai", validation_rules="family_validation"
)
required_doc_rg_aplicante_dossie = RequiredDocument(
    id=5, document_type_id=1, task_id=4,
    name="RG do Aplicante", validation_rules="final_validation"
)
required_doc_rg_mae_dossie = RequiredDocument(
    id=6, document_type_id=1, task_id=4,
    name="RG da Mãe", validation_rules="final_validation"
)
```

#### ✅ Prós
- **Flexibilidade**: Cada tarefa pode ter validações específicas
- **Padronização**: Tipos de documentos centralizados
- **Reutilização parcial**: Metadados do documento reutilizados
- **Compatibilidade**: Mais fácil migrar da arquitetura atual

#### ❌ Contras
- **Complexidade aumentada**: Mais entidades para gerenciar
- **Duplicação parcial**: Ainda pode haver duplicação de RequiredDocuments
- **Overhead**: Mais complexo que as outras opções

## Exemplos Práticos - BPC Loas

### Cenário Real: RGs de diferentes pessoas em múltiplas etapas

**Opção 1 (Atual)**:
```
Task: "Coleta Inicial de Documentos"
├── RequiredDocument: "RG do Aplicante - Coleta Inicial" (Status: ✅ Aprovado)
├── RequiredDocument: "RG da Mãe - Coleta Inicial" (Status: ✅ Aprovado)

Task: "Validação de Identidade"
├── RequiredDocument: "RG do Aplicante - Validação Identidade" (Status: ⏳ Pendente)

Task: "Validação de Composição Familiar"
├── RequiredDocument: "RG da Mãe - Validação Familiar" (Status: ⏳ Pendente)
├── RequiredDocument: "RG do Pai - Validação Familiar" (Status: ⏳ Pendente)

Task: "Montagem do Dossiê Final"
├── RequiredDocument: "RG do Aplicante - Montagem Dossiê" (Status: ⏳ Pendente)
├── RequiredDocument: "RG da Mãe - Montagem Dossiê" (Status: ⏳ Pendente)
├── RequiredDocument: "RG do Pai - Montagem Dossiê" (Status: ⏳ Pendente)
```

**Opção 2 (Invertida)**:
```
RequiredDocument: "RG do Aplicante" (Type: identification, Status: ✅ Aprovado)
├── Task: "Coleta Inicial de Documentos"
├── Task: "Validação de Identidade"
├── Task: "Montagem do Dossiê Final"

RequiredDocument: "RG da Mãe" (Type: identification, Status: ✅ Aprovado)
├── Task: "Coleta Documentos Familiares"
├── Task: "Validação Composição Familiar"
├── Task: "Montagem do Dossiê Final"

RequiredDocument: "RG do Pai" (Type: identification, Status: ⏳ Pendente)
├── Task: "Validação Composição Familiar"
├── Task: "Montagem do Dossiê Final"
```

### Cenário Real: Problemas identificados

**Opção 1 - Duplicação excessiva**:
- RG do Aplicante aparece 3 vezes (coletado 1x, mas "pendente" 2x)
- RG da Mãe aparece 3 vezes (coletado 1x, mas "pendente" 2x)
- Cliente confuso: "Por que preciso enviar o RG da minha mãe novamente?"

**Opção 2 - Reutilização eficiente**:
- RG do Aplicante (tipo: identification) coletado 1x, aprovado automaticamente para todas as tarefas
- RG da Mãe (tipo: identification) coletado 1x, aprovado automaticamente para todas as tarefas
- Cliente entende: "Já enviei todos os RGs necessários"

**Opção 3 - Flexibilidade com complexidade**:
- Permite validações diferentes por tarefa
- Mas ainda pode gerar duplicação se não gerenciado corretamente
- Cada documento é identificado pelo nome descritivo ao invés de tipos rígidos

### Cenário Real: Experiência do Cliente

**Situação**: Cliente precisa enviar RG do aplicante, RG da mãe e RG do pai para um caso de BPC Loas.

**Opção 1 (Atual) - Experiência Confusa**:
```
Etapa 1: "Coleta Inicial de Documentos"
📋 Por favor, envie:
- RG do Aplicante ✅ (enviado)
- RG da Mãe ✅ (enviado)

Etapa 2: "Validação de Identidade"
📋 Por favor, envie:
- RG do Aplicante ⏳ (cliente: "Mas eu já enviei isso!")

Etapa 3: "Validação de Composição Familiar"
📋 Por favor, envie:
- RG da Mãe ⏳ (cliente: "Já enviei também!")
- RG do Pai ⏳ (cliente: "Por que não pediram antes?")

Etapa 4: "Montagem do Dossiê Final"
📋 Por favor, envie:
- RG do Aplicante ⏳ (cliente: "De novo?!")
- RG da Mãe ⏳ (cliente: "Não entendo...")
- RG do Pai ⏳ (cliente: "Vocês não se organizam!")
```

**Opção 2 (Invertida) - Experiência Fluida**:
```
Início do Processo:
📋 Documentos necessários para seu caso:
- RG do Aplicante (identification) ✅ (enviado - usado em 3 etapas)
- RG da Mãe (identification) ✅ (enviado - usado em 3 etapas)
- RG do Pai (identification) ⏳ (pendente - será usado em 2 etapas)

Progresso das Etapas:
✅ Etapa 1: "Coleta Inicial" - Concluída com RG do Aplicante
✅ Etapa 2: "Validação de Identidade" - Concluída com RG do Aplicante
✅ Etapa 3: "Validação Familiar" - Concluída com RG da Mãe
⏳ Etapa 4: "Montagem do Dossiê" - Aguardando RG do Pai
```

## Recomendação Preliminar

**Recomendo a Opção 2 (Arquitetura Invertida)** pelos seguintes motivos:

1. **Alinhamento com UX**: Cliente entende que enviou o documento uma vez
2. **Eficiência operacional**: Reduz trabalho duplicado
3. **Dados mais limpos**: Status único por documento real
4. **Flexibilidade futura**: Permite cenários como "dossiê automático" baseado em documentos já coletados
5. **Simplicidade**: Documentos identificados por nome descritivo + tipo, sem necessidade de enums rígidos de pessoa

**Próximos passos**:
1. Validar com o time de produto se a UX faz sentido
2. Avaliar esforço de migração dos dados existentes
3. Prototipar a nova estrutura com casos de uso específicos
4. Definir como lidar com validações específicas por tarefa (se necessário)

## Exemplos de Entidades (Pydantic)

```python
from pydantic import BaseModel
from typing import Optional, List
from enum import Enum
from datetime import datetime

class DocumentType(str, Enum):
    IDENTIFICATION = "identification"
    MEDICAL_REPORT = "medical_report"
    SOCIAL_REGISTRY = "social_registry"
    PROOF_OF_RESIDENCE = "proof_of_residence"
    WORK_RECORD = "work_record"
    BIRTH_CERTIFICATE = "birth_certificate"

# PersonType removido - informação da pessoa será incluída no nome do documento

class ValidationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    NEEDS_REVISION = "needs_revision"

class SubmissionType(str, Enum):
    INITIAL = "initial"
    FINAL = "final"
    LITIGATION = "litigation"

class SubmissionStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

# Opção 2: Arquitetura Invertida
class RequiredDocument(BaseModel):
    id: int
    claim_id: int  # Vinculado diretamente ao claim
    name: str  # Ex: "RG do Aplicante", "RG da Mãe", "Laudo Médico"
    description: Optional[str] = None  # Descrição detalhada do documento
    document_type: DocumentType
    is_mandatory: bool = True
    status: ValidationStatus = ValidationStatus.PENDING
    created_at: datetime
    updated_at: datetime

class Task(BaseModel):
    id: int
    claim_id: int
    required_document_id: int  # Vinculada a um RequiredDocument específico
    title: str
    description: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime

class DocumentValidation(BaseModel):
    id: int
    required_document_id: int
    document_id: int  # Referência ao documento físico enviado
    status: ValidationStatus
    validation_notes: Optional[str] = None
    validated_by: Optional[str] = None
    validated_at: Optional[datetime] = None
    created_at: datetime

class ClaimSubmission(BaseModel):
    id: int
    claim_id: int
    submission_type: SubmissionType
    status: SubmissionStatus
    version: int = 1
    title: str
    description: Optional[str] = None
    required_document_ids: List[int] = []  # Referência aos RequiredDocuments
    comments: Optional[str] = None
    submitted_at: datetime
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

class RequiredDocumentOut(RequiredDocument):
    validations: List[DocumentValidation] = []

# Exemplo prático com a nova abordagem simplificada
required_documents_bpc = [
    RequiredDocument(
        id=1,
        claim_id=123,
        name="RG do Aplicante",
        description="Documento de identidade do requerente principal",
        document_type=DocumentType.IDENTIFICATION,
        is_mandatory=True,
        status=ValidationStatus.APPROVED
    ),
    RequiredDocument(
        id=2,
        claim_id=123,
        name="RG da Mãe",
        description="Documento de identidade da mãe para composição familiar",
        document_type=DocumentType.IDENTIFICATION,
        is_mandatory=True,
        status=ValidationStatus.APPROVED
    ),
    RequiredDocument(
        id=3,
        claim_id=123,
        name="Laudo Médico",
        description="Avaliação médica da deficiência",
        document_type=DocumentType.MEDICAL_REPORT,
        is_mandatory=True,
        status=ValidationStatus.PENDING
    ),
    RequiredDocument(
        id=4,
        claim_id=123,
        name="Comprovante de Residência",
        description="Documento que comprove endereço atual",
        document_type=DocumentType.PROOF_OF_RESIDENCE,
        is_mandatory=True,
        status=ValidationStatus.PENDING
    )
]

# Exemplo prático com validações detalhadas
required_documents_with_validations = [
    RequiredDocumentOut(
        id=1,
        claim_id=123,
        name="RG do Aplicante",
        description="Documento de identidade do requerente principal",
        document_type=DocumentType.IDENTIFICATION,
        is_mandatory=True,
        status=ValidationStatus.APPROVED,
        created_at=datetime(2025, 1, 15, 10, 0, 0),
        updated_at=datetime(2025, 1, 16, 14, 30, 0),
        validations=[
            DocumentValidation(
                id=1,
                required_document_id=1,
                document_id=101,
                status=ValidationStatus.APPROVED,
                validation_notes="Documento legível, informações corretas e dentro da validade",
                validated_by="admin@lexter.com",
                validated_at=datetime(2025, 1, 16, 14, 30, 0),
                created_at=datetime(2025, 1, 15, 12, 0, 0)
            )
        ]
    ),
    RequiredDocumentOut(
        id=2,
        claim_id=123,
        name="RG da Mãe",
        description="Documento de identidade da mãe para composição familiar",
        document_type=DocumentType.IDENTIFICATION,
        is_mandatory=True,
        status=ValidationStatus.APPROVED,
        created_at=datetime(2025, 1, 15, 10, 0, 0),
        updated_at=datetime(2025, 1, 17, 9, 15, 0),
        validations=[
            DocumentValidation(
                id=2,
                required_document_id=2,
                document_id=102,
                status=ValidationStatus.REJECTED,
                validation_notes="Documento com baixa qualidade, não é possível ler as informações",
                validated_by="admin@lexter.com",
                validated_at=datetime(2025, 1, 16, 16, 0, 0),
                created_at=datetime(2025, 1, 16, 10, 0, 0)
            ),
            DocumentValidation(
                id=3,
                required_document_id=2,
                document_id=103,
                status=ValidationStatus.APPROVED,
                validation_notes="Documento reenviado com boa qualidade, todas as informações legíveis",
                validated_by="admin@lexter.com",
                validated_at=datetime(2025, 1, 17, 9, 15, 0),
                created_at=datetime(2025, 1, 17, 8, 0, 0)
            )
        ]
    ),
    RequiredDocumentOut(
        id=3,
        claim_id=123,
        name="Laudo Médico",
        description="Avaliação médica da deficiência",
        document_type=DocumentType.MEDICAL_REPORT,
        is_mandatory=True,
        status=ValidationStatus.NEEDS_REVISION,
        created_at=datetime(2025, 1, 15, 10, 0, 0),
        updated_at=datetime(2025, 1, 18, 11, 45, 0),
        validations=[
            DocumentValidation(
                id=4,
                required_document_id=3,
                document_id=104,
                status=ValidationStatus.NEEDS_REVISION,
                validation_notes="Laudo médico precisa conter CID específico e data de avaliação mais recente",
                validated_by="admin@lexter.com",
                validated_at=datetime(2025, 1, 18, 11, 45, 0),
                created_at=datetime(2025, 1, 18, 9, 0, 0)
            )
        ]
    ),
    RequiredDocumentOut(
        id=4,
        claim_id=123,
        name="Comprovante de Residência",
        description="Documento que comprove endereço atual",
        document_type=DocumentType.PROOF_OF_RESIDENCE,
        is_mandatory=True,
        status=ValidationStatus.PENDING,
        created_at=datetime(2025, 1, 15, 10, 0, 0),
        updated_at=datetime(2025, 1, 15, 10, 0, 0),
        validations=[]  # Ainda não foi enviado documento
    )
]

# Exemplo de uso das validações para analytics
def get_document_validation_history(required_doc: RequiredDocumentOut):
    """
    Retorna histórico de validações de um documento requerido
    """
    return {
        "document_name": required_doc.name,
        "current_status": required_doc.status,
        "total_submissions": len(required_doc.validations),
        "validation_history": [
            {
                "attempt": i + 1,
                "status": val.status,
                "notes": val.validation_notes,
                "validated_by": val.validated_by,
                "validated_at": val.validated_at
            }
            for i, val in enumerate(required_doc.validations)
        ]
    }

# Exemplo de output para analytics
rg_mae_history = get_document_validation_history(required_documents_with_validations[1])
print(rg_mae_history)
# Output:
# {
#   "document_name": "RG da Mãe",
#   "current_status": "approved",
#   "total_submissions": 2,
#   "validation_history": [
#     {
#       "attempt": 1,
#       "status": "rejected",
#       "notes": "Documento com baixa qualidade, não é possível ler as informações",
#       "validated_by": "admin@lexter.com",
#       "validated_at": "2025-01-16T16:00:00"
#     },
#     {
#       "attempt": 2,
#       "status": "approved",
#       "notes": "Documento reenviado com boa qualidade, todas as informações legíveis",
#       "validated_by": "admin@lexter.com",
#       "validated_at": "2025-01-17T09:15:00"
#     }
#   ]
# }
```

````
