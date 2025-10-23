# Serviço de Gerenciamento Automático de Tasks

## Visão Geral

O serviço de gerenciamento de tasks analisa automaticamente mensagens e contexto de claims para realizar operações completas de CRUD (Create, Update, Delete) em tasks, garantindo que compromissos, prazos e ações específicas sejam adequadamente gerenciadas.

**Nova funcionalidade v2.0**: Sistema de acompanhamento humanizado onde o agente inteligente cria automaticamente **2 tasks** para eventos importantes usando apenas as 3 ferramentas básicas, com nomenclatura muito mais clara e intuitiva.

## Arquitetura Simplificada v2.0

```
lexter_copilot/services/task_management/
├── __init__.py              # Exportações principais (3 tools + utilitários)
├── schemas.py               # Estruturas de dados (Pydantic models)
├── logic.py                 # Função principal execute_automated_task_operations
├── tools.py                 # 3 Tools básicas: create_task, update_task, delete_task
├── agents.py                # Agente inteligente com política integrada
└── README.md               # Esta documentação

lexter_copilot/core/
└── task_utils.py           # Utilitários centrais (tagging, rounding)
```

## Uso Básico

### Função Principal

```python
from lexter_copilot.services.task_management import execute_automated_task_operations

# Executar operações automáticas
result = execute_automated_task_operations(
    claim_id="claim_12345",
    partner_id="partner_67890"
)
```

### Tools para Agentes (Apenas 3)

```python
# O agente tem acesso a 3 tools básicas
@tool
def create_task(title: str, description: str, priority: str = "MEDIUM", ...) -> ToolResult:
    """Cria uma nova task baseada nos dados fornecidos"""

@tool
def update_task(task_id: str, title: str = None, stage: str = None, ...) -> ToolResult:
    """Atualiza uma task existente com novos dados"""

@tool
def delete_task(task_id: str, reason: str, ...) -> ToolResult:
    """Remove (arquiva) uma task existente"""
```

## Funcionalidades Principais

### 1. Operações Automáticas (3 Tools Básicas)
- **CREATE**: Novas tasks baseadas em compromissos identificados
- **UPDATE**: Atualização de informações, stage/status de tasks existentes
- **DELETE**: Arquivamento de tasks duplicadas ou obsoletas

### 2. Melhorias Automáticas
- **Tags Inteligentes**: Atribuição automática baseada no conteúdo
- **Arredondamento de Horários**: Due dates arredondados para 0, 15, 30, 45 min
- **Tag "AI Created"**: Todas as tasks recebem tag de auditoria
- **Conversão de Timezone**: Automática de Brasília (GMT-3) para UTC
- **Horários Inteligentes**: Definição automática de horários apropriados

### 3. Política de Acompanhamento Humanizado (v2.0)
- **Agente Inteligente**: Reconhece eventos importantes e cria 2 tasks automaticamente
- **Nomenclatura Clara**: "Lembrete para [evento] no dia X" antes e depois
- **Timing Inteligente**: Baseado no horário do evento para otimizar acompanhamento
- **Suporte Contínuo**: Garantia de preparação e follow-up para beneficiários

### Como Funciona (v2.0)
O agente inteligente reconhece automaticamente eventos importantes e usa **2 chamadas da ferramenta create_task** para implementar a política de acompanhamento com nomenclatura muito mais clara.

### Sistema de 2 Tasks para Eventos Importantes

Quando o agente identifica um evento importante com mais de 1 dia de antecedência, ele automaticamente executa **2 chamadas de create_task**:

#### 1. Task de Lembrete Antes (1 dia antes às 09:00)
```python
create_task(
    title="Lembrete para perícia no dia 15/02",
    description="Enviar orientações e verificar preparação para perícia INSS agendada para 15/02/2025 às 14:00 no INSS de Copacabana. Confirmar documentos, local e horário.",
    priority="HIGH",
    due_date=datetime(2025, 2, 14, 9, 0),
    claim=claim
)
```

#### 2. Task de Verificação Depois (timing inteligente)
```python
create_task(
    title="Lembrete para verificar se perícia do dia 15/02 ocorreu bem",
    description="Verificar como foi a perícia INSS do dia 15/02/2025. Perguntar sobre resultado, como se sentiu e próximos passos.",
    priority="MEDIUM",
    due_date=calculate_followup_datetime(datetime(2025, 2, 15, 14, 0)),  # Timing inteligente
    claim=claim
)
```

### Timing Inteligente para Verificação
- **Evento de manhã** (antes 12h): verificar no mesmo dia às 17h
- **Evento à tarde/noite** (12h+): verificar no próximo dia às 09h
- **Se próximo dia é fim de semana**: empurrar para segunda-feira às 09h

### Nomenclatura Clara e Intuitiva
- **Antes**: `"Lembrete para [evento] no dia [data]"`
- **Depois**: `"Lembrete para verificar se [evento] do dia [data] ocorreu bem"`

### Benefícios da Nova Abordagem
- **Clareza**: Títulos muito mais intuitivos e fáceis de entender
- **Preparação**: Cliente recebe orientações antes do evento
- **Suporte Inteligente**: Acompanhamento no timing ideal baseado no horário do evento
- **Prevenção**: Reduz ansiedade e aumenta preparação
- **Humanização**: Demonstra cuidado contínuo com o beneficiário
- **Simplicidade**: Implementado com apenas as 3 ferramentas básicas

### 4. Integração com APIs
- **LaaS Core API**: Endpoints completos para CRUD de tasks
- **Memory System**: Integração com ClaimMemoryPiece, TasksMemoryPiece
- **Slack Alerts**: Notificações automáticas de operações

## Política de Acompanhamento Humanizado

### Como Funciona (v2.0)
O agente inteligente reconhece automaticamente eventos importantes e usa **2 chamadas da ferramenta create_task** para implementar a política de acompanhamento com nomenclatura muito mais clara.

### Eventos que Ativam a Política
- Perícias médicas no INSS
- Consultas médicas importantes
- Exames médicos
- Audiências e reuniões jurídicas
- Procedimentos hospitalares
- Visitas a órgãos públicos importantes

### Sistema de 2 Tasks para Eventos Importantes

Quando o agente identifica um evento importante com mais de 1 dia de antecedência, ele automaticamente executa **2 chamadas de create_task**:

#### 1. Task de Lembrete Antes (1 dia antes às 09:00)
```python
create_task(
    title="Lembrete para perícia no dia 15/02",
    description="Enviar orientações e verificar preparação para perícia INSS agendada para 15/02/2025 às 14:00 no INSS de Copacabana. Confirmar documentos, local e horário.",
    priority="HIGH",
    due_date=datetime(2025, 2, 14, 9, 0),
    claim=claim
)
```

#### 2. Task de Verificação Depois (timing inteligente)
```python
create_task(
    title="Lembrete para verificar se perícia do dia 15/02 ocorreu bem",
    description="Verificar como foi a perícia INSS do dia 15/02/2025. Perguntar sobre resultado, como se sentiu e próximos passos.",
    priority="MEDIUM",
    due_date=calculate_followup_datetime(datetime(2025, 2, 15, 14, 0)),  # Timing inteligente
    claim=claim
)
```

### Timing Inteligente para Verificação
- **Evento de manhã** (antes 12h): verificar no mesmo dia às 17h
- **Evento à tarde/noite** (12h+): verificar no próximo dia às 09h
- **Se próximo dia é fim de semana**: empurrar para segunda-feira às 09h

### Nomenclatura Clara e Intuitiva
- **Antes**: `"Lembrete para [evento] no dia [data]"`
- **Depois**: `"Lembrete para verificar se [evento] do dia [data] ocorreu bem"`

### Benefícios da Nova Abordagem
- **Clareza**: Títulos muito mais intuitivos e fáceis de entender
- **Preparação**: Cliente recebe orientações antes do evento
- **Suporte Inteligente**: Acompanhamento no timing ideal baseado no horário do evento
- **Prevenção**: Reduz ansiedade e aumenta preparação
- **Humanização**: Demonstra cuidado contínuo com o beneficiário
- **Simplicidade**: Implementado com apenas as 3 ferramentas básicas

## Gerenciamento de Timezone e Horários

### Conversão Automática de Timezone
- **Input**: Horário de Brasília (GMT-3/GMT-2 conforme horário de verão)
- **Processamento**: Conversão automática para UTC
- **Storage**: Todas as tasks armazenadas em UTC na base de dados
- **Display**: Conversão de volta para horário local quando necessário

### Horários Inteligentes
Quando horário não é especificado pelo usuário:

| Tipo de Task | Horário Padrão | Justificativa |
|--------------|----------------|---------------|
| **Preventiva** | 09:00 | Preparação matinal, tempo para organização |
| **Acompanhamento** | 14:00 | Período pós-evento, tempo para assimilação |
| **Geral** | 10:00 | Horário comercial padrão |
| **Documentos Urgentes** | 09:00 | Início do expediente |

### Exemplos de Conversão
```python
# Input do usuário (horário de Brasília)
due_date = datetime(2025, 2, 15, 14, 0)  # 15/02/2025 14:00 BRT

# Conversão automática para UTC
utc_date = convert_brasilia_to_utc(due_date)  # 15/02/2025 17:00 UTC

# Armazenamento na API
api_request = {"dueDate": utc_date.isoformat()}  # "2025-02-15T17:00:00Z"
```

## API Endpoints Disponíveis

### Principais Endpoints
- `POST /tasks` - Criar task
- `GET /tasks` - Listar tasks (com filtros)
- `GET /tasks/:id` - Buscar task específica
- `PATCH /tasks/:id/stage` - Atualizar stage
- `PATCH /tasks/:id/priority` - Atualizar prioridade
- `PATCH /tasks/:id/due-date` - Atualizar vencimento
- `PATCH /tasks/:id/archive` - Arquivar task

Ver [documentação completa da API](docs/features/20250715_FUP_DINAMICO_CONTEXTUALIZADO/1_LEGAL_CORE_API_DOCS.md) para detalhes.

## Configuração e Níveis de Confiança

### Níveis de Confiança por Operação

#### CREATE (0.4-1.0)
- **Alta (0.8-1.0)**: Data específica + local + horário
- **Média (0.6-0.8)**: Data aproximada + tipo identificado
- **Baixa (0.4-0.6)**: Menções vagas de compromissos

#### UPDATE (0.4-1.0)
- **Alta (0.8-1.0)**: Referência clara + nova informação específica
- **Média (0.6-0.8)**: Menção provável + mudança identificada
- **Baixa (0.4-0.6)**: Possível alteração

#### DELETE (0.5-1.0)
- **Alta (0.9-1.0)**: Indicação explícita de duplicação/erro
- **Média (0.7-0.9)**: Indicação clara de irrelevância

## Exemplos de Uso Atualizado

### Criação com Política de Acompanhamento (v2.0)
```
Cliente: "Consegui marcar a perícia para dia 15/02/2025 às 14h no INSS de Copacabana"

Sistema v2.0 (Agente inteligente executa automaticamente):
✅ 2 chamadas de create_task:
   1. "Lembrete para perícia no dia 15/02" (14/02 09:00 UTC, HIGH)
   2. "Lembrete para verificar se perícia do dia 15/02 ocorreu bem" (16/02 09:00 UTC, MEDIUM)
✅ Timing inteligente: Como evento é às 14h (tarde), verificação no dia seguinte às 09h
✅ Tags aplicadas: ["AI Created", "GERID", "Comunicação-Cliente"]
✅ Timezone convertido: BRT → UTC automaticamente
✅ Notificações Slack enviadas para as 2 tasks
```

### Evento de Manhã (Timing Diferente)
```
Cliente: "Consulta marcada para segunda às 10h"

Sistema v2.0:
✅ 2 chamadas de create_task:
   1. "Lembrete para consulta no dia 15/02" (14/02 09:00 UTC, HIGH)
   2. "Lembrete para verificar se consulta do dia 15/02 ocorreu bem" (15/02 17:00 UTC, MEDIUM)
✅ Timing inteligente: Como evento é às 10h (manhã), verificação no mesmo dia às 17h
```

## Validações e Prevenções Aprimoradas

- **Duplicação**: Verificação de tasks similares (>50% similaridade)
- **Datas**: Validação de datas futuras para criação
- **Timezone**: Validação de conversão UTC correta
- **Horários**: Verificação de horários válidos (não madrugada)
- **Dependências**: Verificação de existência para UPDATE/DELETE
- **Política**: Verificação de elegibilidade para tasks preventivas
- **Rollback**: Desfaz operações em caso de inconsistência
- **Rate Limiting**: Controle de frequência de operações

## Monitoramento Aprimorado

- **Slack Alerts**: Notificações automáticas de operações (incluindo preventivas)
- **Logs Estruturados**: Rastreamento completo de operações
- **Métricas**: Tasks criadas, atualizadas, taxa de sucesso, cobertura preventiva
- **Auditoria**: Tag "AI Created" para tracking
- **Timezone Tracking**: Logs de conversão de horários
- **Policy Compliance**: Métricas de aplicação da política de acompanhamento

## Fluxo BPC-LOAS Padronizado

O serviço suporta o fluxo completo de protocolo BPC-LOAS com tags padronizadas:

1. **Avaliação**: `Tag: Advogado`
2. **Protocolo**: `Tag: GERID`
3. **Pós-Protocolo**: `Tags: GERID, Comunicação-Cliente, Advogado`
4. **Acompanhamento**: `Tags: Agente` (futuro)

Ver [workflow completo](docs/task_tags.md) para detalhes do processo.

## Fluxo de Execução v2.0

```mermaid
graph TD
    A[1. Inicializar Memory] --> B[2. Agente Analisa Conversa]
    B --> C{Evento Importante?}
    C -->|Sim| D[2x create_task: Lembrete Antes + Verificação Depois]
    C -->|Não| E[1x create_task: Task simples]
    C -->|Mudança| F[update_task: Alterar task existente]
    C -->|Remoção| G[delete_task: Arquivar task]
    D --> H[4. Aplicar Melhorias Automáticas]
    E --> H
    F --> H
    G --> H
    H --> I[5. Validar & Notificar]
```

## Diferencial v2.0: Simplicidade + Inteligência

**Antes (v1.0):**
- 1 tool: create_task
- 1 task por evento
- Sem acompanhamento

**v2.0 (Abordagem Atual):**
- 3 tools básicas: create_task, update_task, delete_task
- Agente inteligente decide quando criar 2 tasks para eventos importantes
- Nomenclatura clara e intuitiva
- Timing inteligente baseado no horário do evento
- Política de acompanhamento implementada via instruções do agente
- Máxima flexibilidade com simplicidade

**Vantagens da Abordagem v2.0:**
- ✅ **Simplicidade**: Apenas 3 ferramentas para manter
- ✅ **Clareza**: Nomenclatura muito mais intuitiva
- ✅ **Inteligência**: Timing otimizado baseado no horário do evento
- ✅ **Flexibilidade**: Agente decide dinamicamente quantas tasks criar
- ✅ **Manutenibilidade**: Lógica centralizada nas instruções do agente
- ✅ **Eficiência**: Sem ferramentas redundantes ou complexas
- ✅ **Humanização**: Política de acompanhamento ainda funciona perfeitamente

## Próximos Passos v2.1

- **Integração em Tempo Real**: Execução durante skill_predict dos agentes
- **Behavior Tasks**: Sistema de triggers e comportamentos automáticos
- **FUP Dinâmico**: Follow-ups automáticos baseados em tasks
- **Machine Learning**: Melhoria contínua da detecção de tasks
- **Smart Reminders**: Lembretes automáticos via WhatsApp
- **Analytics Dashboard**: Métricas de efetividade do acompanhamento
- **Personalization**: Horários personalizados por perfil de cliente
