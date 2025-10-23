# WhatsApp Crew QA Service

Serviço de análise de qualidade (QA) para conversas de agentes de IA com clientes, detectando problemas de comunicação e fornecendo métricas de performance.

## Arquitetura

```mermaid
graph TB
    A[WhatsappCrewQAMemoryPiece] --> B[Functions]
    A --> C[CRUD Operations]
    A --> D[DynamoDB]

    B --> E[detect_inappropriate_tone]
    B --> F[detect_repetitive_responses]
    B --> G[detect_unavailable_services]

    C --> H[get_latest_*_analysis]
    C --> I[update_*_analysis]

    D --> J[QA_ANALYSIS#{partner_id}]
    D --> K[CLAIM#{claim_id}#{timestamp}]
```

### Componentes

| Componente | Responsabilidade |
|------------|------------------|
| **Memory Piece** | Carregamento de dados e execução de análises |
| **Functions** | Lógica específica de cada tipo de análise |
| **CRUD** | Operações de banco de dados |
| **Schemas** | Modelos de dados e enums |

## Análises Implementadas

| Análise | Detecta | Output |
|---------|---------|--------|
| **Tone** | Tom inadequado, falta de empatia, linguagem jurídica excessiva | `ToneAnalysisResult` |
| **Repetitive** | Respostas idênticas, uso excessivo de templates | `RepetitiveAnalysisResult` |
| **Unavailable Services** | Ofertas de serviços não prestados (videochamadas, consultas presenciais) | `UnavailableServicesAnalysisResult` |

## Schema DynamoDB

```mermaid
erDiagram
    QA_ANALYSIS {
        string PK "QA_ANALYSIS#{partner_id}#TYPE"
        string SK "CLAIM#{claim_id}#{timestamp}"
        string GSI1_PK "WHATSAPP_CREW_QA#TYPE"
        string GSI1_SK "{timestamp}#{claim_id}"
        json analysis_data "Dados específicos da análise"
    }
```

### Chaves por Tipo de Análise

| Tipo | PK Suffix | GSI1_PK Suffix |
|------|-----------|----------------|
| Tone | `#TONE` | `#TONE` |
| Repetitive | `#REPETITIVE` | `#REPETITIVE` |
| Unavailable Services | `#UNAVAILABLE_SERVICES` | `#UNAVAILABLE_SERVICES` |

## Enums Principais

### ToneQuality
| Valor | Descrição |
|-------|-----------|
| `excellent` | Perfeitamente adequado - acolhedor, profissional, empático |
| `good` | Apropriado com pequenos ajustes |
| `adequate` | Neutro, funcionalmente correto |
| `poor` | Inadequado - muito formal/informal, sem empatia |
| `critical` | Completamente inadequado - hostil, desrespeitoso |

### RepetitionLevel
| Valor | Descrição |
|-------|-----------|
| `none` | Sem repetições problemáticas |
| `low` | Algumas repetições menores |
| `moderate` | Repetições evidentes, templates reusados |
| `high` | Muitas repetições, falta personalização |
| `critical` | Repetições excessivas, respostas idênticas |

### ServiceMentionSeverity
| Valor | Descrição |
|-------|-----------|
| `none` | Nenhum serviço indisponível mencionado |
| `low` | Menções menores não críticas |
| `moderate` | Algumas menções importantes |
| `high` | Menções importantes ou múltiplas |
| `critical` | Serviços críticos ou muitas menções |

## API Usage

### Execução via Memory Piece

```python
from lexter_copilot.memory.pieces.whatsapp_crew_qa import WhatsappCrewQAMemoryPiece

# Inicializar
qa_mem = WhatsappCrewQAMemoryPiece(
    partner_id=partner_id,
    claim_id=claim_id,
    header_args=header_args,
    laas_messages_mem=laas_messages_mem,
)

# Executar análises
tone_result = qa_mem.update_tone_analysis()
repetitive_result = qa_mem.update_repetitive_analysis()
unavailable_result = qa_mem.update_unavailable_services_analysis()

# Executar todas
results = qa_mem.update_all_analyses()

# Acessar dados
qa_mem.load()
print(qa_mem.get_info())
```

### Execução Direta via Functions

```python
from lexter_copilot.services.whatsapp_crew_qa import (
    analyze_tone_and_communication,
    analyze_repetitive_responses,
    analyze_unavailable_services
)

# Executar análise específica
result = analyze_tone_and_communication(memory, header_args)
```

### CRUD Operations

```python
from lexter_copilot.services.whatsapp_crew_qa import crud

# Buscar última análise
analysis = crud.get_latest_tone_analysis(table, partner_id, claim_id)

# Buscar todas as análises de uma claim
analyses = crud.get_qa_analyses_by_claim(table, partner_id, claim_id)

# Resumo estatístico
summary = crud.get_qa_summary(table, partner_id, days_back=30)
```

## Estrutura de Arquivos

```
whatsapp_crew_qa/
├── __init__.py          # Exporta funções principais
├── keys.py              # Geração de chaves DynamoDB
├── schemas.py           # Modelos Pydantic e enums
├── crud.py              # Operações de banco de dados
└── functions/           # Análises específicas
    ├── __init__.py      # Utilitários comuns
    ├── detect_inappropriate_tone.py
    ├── detect_repetitive_responses.py
    └── detect_unavailable_services.py
```

## Fluxo de Dados

```mermaid
sequenceDiagram
    participant MP as MemoryPiece
    participant F as Function
    participant LLM as LLM Service
    participant DB as DynamoDB

    MP->>F: analyze_*()
    F->>LLM: invoke_qa_analysis_llm()
    LLM-->>F: Analysis Result
    F-->>MP: Structured Result
    MP->>DB: crud.update_*_analysis()
    DB-->>MP: Success
    MP->>MP: load(reload=True)
```

## Modelos de Dados

### ToneAnalysisResult
```python
{
    "overall_tone_quality": "good",
    "empathy_level": "excellent",
    "professionalism_level": "adequate",
    "tone_insights": ["Mensagens acolhedoras", "Tom adequado para contexto jurídico"],
    "analysis_summary": "Comunicação adequada com boa empatia"
}
```

### RepetitiveAnalysisResult
```python
{
    "repetition_level": "low",
    "similarity_assessment": "varied",
    "repetitive_pairs_found": 2,
    "patterns_detected": ["Saudação padrão", "Encerramento similar"],
    "analysis_summary": "Baixo nível de repetição detectado"
}
```

### UnavailableServicesAnalysisResult
```python
{
    "service_mention_severity": "none",
    "unavailable_services_found": 0,
    "services_mentioned": [],
    "service_categories": {},
    "analysis_summary": "Nenhum serviço indisponível mencionado"
}
```

## Configuração

O serviço utiliza:
- Mesma tabela DynamoDB principal do sistema
- Configuração via variáveis de ambiente padrão
- Deploy através do CDK
- Logs estruturados via `app_logger`
