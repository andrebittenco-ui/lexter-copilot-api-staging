# FUP Dinâmico Contextualizado e Criação de Tarefas

## Objetivo
Implementar um sistema de criação automática de tarefas baseado em mensagens dos requerentes e um sistema de follow-up (FUP) dinâmico e contextualizado que envie lembretes proativos baseados nas tarefas criadas, com foco inicial em perícias agendadas.

## Contexto
Atualmente, o sistema de atendimento via WhatsApp processa mensagens através de agentes especializados, mas não possui um mecanismo automático para:
1. Identificar informações críticas nas mensagens (como datas de perícias) e criar tarefas correspondentes
2. Enviar lembretes proativos baseados nessas tarefas para manter os requerentes informados

## Esquema/Estrutura

### 1. Detecção de Gatilhos de Tarefas
```mermaid
graph TD
    A[Mensagem do Requerente] --> B[Processamento do Agente]
    B --> C[Análise de Gatilhos]
    C --> D{Gatilho Identificado?}
    D -->|Sim| E[Criar Tarefa via LaaS Core API]
    D -->|Não| F[Fluxo Normal]
    E --> G[Tarefa Criada]
    G --> H[Agenda FUP]
```

### 2. Estrutura de Tarefas (LaaS Core API)
```json
{
  "task_id": "string",
  "claim_id": "string",
  "title": "string",
  "description": "string",
  "type": "PERICIA_AGENDADA | DOCUMENTO_PENDENTE | RETORNO_CLIENTE",
  "status": "PENDING | IN_PROGRESS | COMPLETED | CANCELLED",
  "due_date": "datetime",
  "created_at": "datetime",
  "metadata": {
    "pericia_date": "datetime",
    "pericia_location": "string",
    "required_documents": ["string"],
    "reminder_sent": "boolean"
  }
}
```

### 3. Sistema de FUP Dinâmico
```mermaid
graph TD
    A[Task Criada] --> B[Scheduler de FUP]
    B --> C[Verificar Condições]
    C --> D{Deve Enviar Lembrete?}
    D -->|Sim| E[Gerar Mensagem Contextualizada]
    D -->|Não| F[Aguardar Próxima Verificação]
    E --> G[Enviar via WhatsApp]
    G --> H[Atualizar Status da Task]
```

## Requisitos Funcionais

### 1. Criação de Tarefas Baseada em Mensagens
1. **Detecção de Gatilhos**: Identificar automaticamente informações relevantes nas mensagens
   - Datas de perícias médicas
   - Documentos solicitados com prazo
   - Agendamentos de consultas/exames
   - Retornos solicitados pelo cliente

2. **Criação Automática de Tarefas**: Usar LaaS Core API para criar tarefas estruturadas
   - Extrair informações relevantes (datas, documentos, etc.)
   - Classificar tipo de tarefa
   - Definir prazo baseado no contexto

3. **Integração com Agentes**: Permitir que agentes criem tarefas através de tools específicas

### 2. FUP Dinâmico e Contextualizado
1. **Lembretes de Perícias**:
   - 7 dias antes: Lembrete inicial com instruções
   - 3 dias antes: Lembrete com lista de documentos
   - 1 dia antes: Lembrete final com localização e horário

2. **Personalização de Mensagens**: Gerar mensagens baseadas no contexto da tarefa e histórico do cliente

3. **Controle de Frequência**: Evitar spam, respeitando preferências do cliente

## Casos de Uso

### Caso 1: Perícia Agendada
```
Requerente: "Consegui marcar a perícia para dia 15/02/2025 às 14h no INSS de Copacabana"

Sistema:
1. Detecta data e local da perícia
2. Cria tarefa "PERICIA_AGENDADA"
3. Agenda lembretes automáticos
4. Envia confirmação ao requerente
```

### Caso 2: Documento Solicitado
```
Agente: "Preciso que você me envie o comprovante de renda atualizado até sexta-feira"

Sistema:
1. Detecta prazo e documento solicitado
2. Cria tarefa "DOCUMENTO_PENDENTE"
3. Agenda lembrete 1 dia antes do prazo
```

### Caso 3: FUP de Perícia
```
7 dias antes da perícia:
"Olá [Nome]! Sua perícia médica está agendada para [Data] às [Hora].
Preparamos um guia com tudo que você precisa saber para se preparar adequadamente."

3 dias antes:
"Lembrete importante: Sua perícia é em 3 dias. Não esqueça de levar:
- RG e CPF
- Exames médicos recentes
- Receitas médicas atuais
[Documento com lista completa anexo]"
```

## Arquitetura Proposta

### Estrutura de Arquivos
```
lexter_copilot/
├── agents/communication/laas_whatsapp_internal/
│   ├── crew/bpc_loas/v1/
│   │   ├── agents.py (modificado)
│   │   ├── tools.py (modificado)
│   │   └── task_detection.py (novo)
│   ├── base.py (modificado)
│   └── task_manager/ (novo)
│       ├── __init__.py
│       ├── task_creator.py
│       ├── fup_scheduler.py
│       └── message_templates.py
├── external_services/laas_core/
│   ├── api_client.py (modificado - endpoints de tasks)
│   └── schemas/
│       └── tasks.py (novo - schemas das tasks)
├── memory/
│   └── tasks.py (novo - memory para tasks)
└── services/
    └── task_management/ (novo)
        ├── __init__.py
        ├── task_detector.py
        └── fup_engine.py
```

### Componentes Principais

#### 1. Endpoints e Schemas (LaaS Core API)
```python
# external_services/laas_core/api_client.py
class TasksAPI:
    def create_task(self, task_data: CreateTaskRequest) -> Task:
        """POST /tasks - Cria nova tarefa"""

    def get_task(self, task_id: str) -> Task:
        """GET /tasks/{task_id} - Busca tarefa por ID"""

    def list_tasks(self, claim_id: str, filters: Optional[TaskFilters] = None) -> List[Task]:
        """GET /tasks - Lista tarefas com filtros"""

    def update_task(self, task_id: str, updates: UpdateTaskRequest) -> Task:
        """PUT /tasks/{task_id} - Atualiza tarefa"""

    def delete_task(self, task_id: str) -> bool:
        """DELETE /tasks/{task_id} - Deleta tarefa"""
```

#### 2. Memory para Tasks
```python
# memory/tasks.py
from typing import List, Optional
from datetime import datetime

from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey
from lexter_copilot.external_services.laas_core.schemas.tasks import Task
from lexter_copilot.external_services.laas_core.api_client import TasksAPI

class TasksMemoryPiece(BaseMemoryPiece):
    """Memory component that stores and manages tasks"""

    key: MemoryKey = MemoryKey.TASKS
    partner_id: str
    claim_id: str
    _tasks: Optional[List[Task]] = None
    _api_client: TasksAPI

    def load(self) -> None:
        """Load tasks from API if not loaded"""
        if self._is_loaded:
            self._log.debug("Tasks already loaded, skipping load")
            return

        self._log.info(f"Loading tasks for claim {self.claim_id}")
        try:
            self._tasks = self._api_client.list_tasks(self.claim_id)
            self._is_loaded = True
            self._log.debug("Tasks loaded successfully")
        except Exception as e:
            self._log.error(f"Error loading tasks: {e}")
            self._tasks = []

    def get_info(self) -> str:
        """Get formatted task information"""
        if not self._is_loaded:
            self.load()

        if not self._tasks:
            return "Nenhuma tarefa encontrada"

        tasks_info = []
        for task in self._tasks:
            due_date = task.due_date.strftime("%d/%m/%Y %H:%M") if task.due_date else "Sem data"
            tasks_info.append(
                f"- {task.title}\n"
                f"  Status: {task.status}\n"
                f"  Vencimento: {due_date}\n"
                f"  Descrição: {task.description}"
            )

        return "TAREFAS:\n" + "\n\n".join(tasks_info)

    def get_active_tasks(self) -> List[Task]:
        """Get active tasks for the claim"""
        if not self._is_loaded:
            self.load()

        return [task for task in (self._tasks or []) if task.status == "ACTIVE"]
```

#### 3. Tools para Agentes (CRUD)
```python
# agents/communication/laas_whatsapp_internal/tools.py
@tool
def create_task(task_type: str, title: str, description: str, due_date: Optional[datetime] = None) -> ToolResult:
    """Cria nova tarefa"""

@tool
def get_tasks(claim_id: str, status: Optional[str] = None) -> ToolResult:
    """Lista tarefas do claim"""

@tool
def update_task(task_id: str, status: Optional[str] = None, notes: Optional[str] = None) -> ToolResult:
    """Atualiza tarefa existente"""

@tool
def complete_task(task_id: str, completion_notes: Optional[str] = None) -> ToolResult:
    """Marca tarefa como concluída"""
```

### Integração com Agentes

#### Como os Agentes Usarão as Tasks:
1. **Criar Tasks**: Durante conversas, agentes podem criar tasks baseadas em informações dos requerentes
2. **Consultar Tasks**: Agentes podem listar tasks ativas para contexto nas respostas
3. **Atualizar Tasks**: Agentes podem marcar tasks como concluídas ou adicionar notas
4. **FUP Automático**: Sistema agenda lembretes baseados nas tasks criadas

#### Exemplo de Uso:
```python
# Agente detecta perícia agendada
agent.use_tool("create_task", {
    "task_type": "PERICIA_AGENDADA",
    "title": "Perícia INSS - Copacabana",
    "description": "Perícia agendada para 15/02/2025 às 14h",
    "due_date": "2025-02-15T14:00:00"
})

# Agente consulta tasks ativas
tasks = agent.use_tool("get_tasks", {"claim_id": "12345", "status": "PENDING"})
```

## DOs e DON'Ts

### DOs ✅
1. **Integrar com APIs existentes**: Usar LaaS Core API para tasks
2. **Manter consistência**: Seguir padrões de nomenclatura e estrutura do projeto
3. **Ser contextual**: Personalizar mensagens baseadas no histórico do cliente
4. **Testar gradualmente**: Implementar primeiro para perícias, depois expandir
5. **Documentar gatilhos**: Manter lista clara de padrões que geram tarefas
6. **Respeitar preferências**: Considerar configurações de comunicação do cliente
7. **Monitorar performance**: Implementar logs e métricas para o sistema

### DON'Ts ❌
1. **Não criar tarefas desnecessárias**: Ser seletivo nos gatilhos
2. **Não enviar spam**: Respeitar limites de frequência de mensagens
3. **Não ignorar contexto**: Considerar histórico antes de criar tarefas
4. **Não duplicar tarefas**: Verificar se tarefa similar já existe
5. **Não hardcodar templates**: Manter mensagens configuráveis
6. **Não quebrar fluxos existentes**: Garantir compatibilidade com agentes atuais
7. **Não ignorar falhas**: Implementar fallbacks para casos de erro

## Roadmap/Próximos Passos

### Fase 1: Fundação (Sprint 1-2)
- [ ] Criar schemas de tasks em `external_services/laas_core/schemas/tasks.py`
- [ ] Implementar endpoints de tasks em `external_services/laas_core/api_client.py`
- [ ] Criar memory para tasks em `memory/tasks.py`
- [ ] Implementar tools CRUD para agentes

### Fase 2: Integração com Agentes (Sprint 3-4)
- [ ] Integrar tools de tasks nos agentes existentes
- [ ] Implementar detecção automática de perícias
- [ ] Criar templates básicos de mensagens
- [ ] Testes iniciais com dados reais

### Fase 3: FUP Automático (Sprint 5-6)
- [ ] Implementar sistema de lembretes automáticos
- [ ] Criar personalização de mensagens baseada em contexto
- [ ] Configurar frequência e timing dos lembretes
- [ ] Implementar monitoramento de tasks

### Fase 4: Expansão (Sprint 7-8)
- [ ] Adicionar outros tipos de tarefas (documentos, retornos)
- [ ] Otimizar performance e escalabilidade
- [ ] Implementar dashboard de acompanhamento
- [ ] Documentação completa e treinamento

## Considerações Técnicas

### Integração com Sistema Atual
- Usar middleware pattern para interceptar mensagens
- Manter compatibilidade com agentes existentes
- Aproveitar sistema de memory pieces para contexto

### Escalabilidade
- Implementar queue system para processamento assíncrono
- Usar cache para templates e configurações
- Considerar rate limiting para APIs externas

### Monitoramento
- Métricas de tarefas criadas vs. executadas
- Taxa de sucesso dos lembretes
- Performance do sistema de detecção
