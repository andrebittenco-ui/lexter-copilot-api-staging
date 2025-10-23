from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional

from langchain_core.tools import tool
from pydantic import BaseModel, Field

from lexter_copilot.core.app_logger import logger
from lexter_copilot.schemas.whatsapp import SimpleResponseResult, ToolResult, ToolResultType


class TaskPriority(str, Enum):
    """Task priority levels."""

    LOW = "BAIXA"
    MEDIUM = "MÉDIA"
    HIGH = "ALTA"
    URGENT = "URGENTE"


class TaskStatus(str, Enum):
    """Task status options."""

    TODO = "A fazer"
    IN_PROGRESS = "Em andamento"
    COMPLETED = "Feito"
    CANCELLED = "Cancelada"


class AiAgentFlag(str, Enum):
    """AI agent status flags."""

    NONE = "none"
    PENDING = "pending"
    ASSIGNED = "assigned"
    COMPLETED = "completed"


class CreateTaskInput(BaseModel):
    """Input schema for creating a new task."""

    title: str = Field(description="Título da tarefa")
    description: str = Field(description="Descrição detalhada da tarefa")
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM, description="Prioridade da tarefa")
    due_date: Optional[str] = Field(default=None, description="Data de vencimento (formato: DD/MM/AAAA)")
    assigned_to: Optional[str] = Field(default=None, description="Pessoa responsável pela tarefa")
    case_id: Optional[str] = Field(default=None, description="ID do caso relacionado (opcional)")
    tags: Optional[List[str]] = Field(default=None, description="Tags/etiquetas para categorizar a tarefa")
    ai_agent_flag: Optional[AiAgentFlag] = Field(default=AiAgentFlag.NONE, description="Flag de acompanhamento da tarefa pelo AI agent")


@tool(args_schema=CreateTaskInput)
def create_task(
    title: str,
    description: str,
    priority: TaskPriority = TaskPriority.MEDIUM,
    due_date: Optional[str] = None,
    assigned_to: Optional[str] = None,
    case_id: Optional[str] = None,
    tags: Optional[List[str]] = None,
    ai_agent_flag: Optional[AiAgentFlag] = AiAgentFlag.PENDING,
) -> ToolResult:
    """Cria uma nova tarefa com as informações fornecidas.

    Args:
        title: Título da tarefa
        description: Descrição detalhada da tarefa
        priority: Prioridade da tarefa
        due_date: Data de vencimento (formato: DD/MM/AAAA)
        assigned_to: Pessoa responsável pela tarefa
        case_id: ID do caso relacionado (opcional)
        tags: Tags/etiquetas para categorizar a tarefa
        ai_agent_flag: Flag de acompanhamento da tarefa pelo AI agent

    Returns:
        ToolResult com confirmação da criação da tarefa
    """
    logger.info(f"Creating new task: {title}")

    # Generate a simple task ID (in a real implementation, this would be stored in a database)
    task_id = f"TASK-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # Parse due date if provided
    parsed_due_date = None
    if due_date:
        parsed_due_date = datetime.strptime(due_date, "%d/%m/%Y")
        logger.info(f"Parsed due date: {parsed_due_date}")

    # Format tags
    tags_str = ", ".join(tags) if tags else "*(Nenhuma tag)*"

    # Format AI agent flag for display
    ai_agent_display = {
        AiAgentFlag.NONE: "❌ Sem acompanhamento",
        AiAgentFlag.PENDING: "⏳ Aguardando AI agent",
        AiAgentFlag.ASSIGNED: "🤖 AI agent atribuído",
        AiAgentFlag.COMPLETED: "✅ AI agent concluído",
    }.get(ai_agent_flag, "❓ Status desconhecido")

    # Create task markdown output
    markdown_output = f"""# ✅ Tarefa Criada com Sucesso

**ID da Tarefa:** `{task_id}`
**Data de Criação:** {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}

---

## 📋 Detalhes da Tarefa

**📌 Título:** {title}

**📝 Descrição:**
```
{description}
```

**⚡ Prioridade:** {priority.value}

**📅 Data de Vencimento:** {due_date if due_date else "*(Não definida)*"}

**👤 Responsável:** {assigned_to if assigned_to else "*(Não atribuída)*"}

**🔗 Caso Relacionado:** {case_id if case_id else "*(Nenhum caso vinculado)*"}

**🏷️ Tags:** {tags_str}

**📊 Status:** {TaskStatus.TODO.value}

**🤖 AI Agent Flag:** {ai_agent_display}

---

✅ **Tarefa criada e adicionada à lista de pendências!**
"""

    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(message=markdown_output),
    )


class CreateTaskTemplateInput(BaseModel):
    """Input schema for creating a task template."""

    template_name: str = Field(description="Nome do template")
    case_id: str = Field(description="ID do caso")
    case_stage: str = Field(description="Estágio atual do caso")


@tool(args_schema=CreateTaskTemplateInput)
def create_task_template(
    template_name: str,
    case_id: str,
    case_stage: str,
) -> ToolResult:
    """Cria tarefas baseadas em templates predefinidos para diferentes estágios de casos.

    Args:
        template_name: Nome do template (ex: 'screening', 'analysis', 'closure')
        case_id: ID do caso
        case_stage: Estágio atual do caso

    Returns:
        ToolResult com as tarefas criadas baseadas no template
    """
    logger.info(f"Creating tasks from template: {template_name} for case {case_id}")

    # Define task templates for different stages
    templates = {
        "screening": [
            {
                "title": "Verificar documentos iniciais",
                "description": "Analisar e validar todos os documentos fornecidos pelo requerente",
                "priority": TaskPriority.HIGH,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 1,
            },
            {
                "title": "Avaliar elegibilidade do caso",
                "description": "Determinar se o caso atende aos critérios de elegibilidade",
                "priority": TaskPriority.HIGH,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 2,
            },
            {
                "title": "Solicitar documentos adicionais se necessário",
                "description": "Identificar e solicitar documentos complementares",
                "priority": TaskPriority.MEDIUM,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 3,
            },
        ],
        "analysis": [
            {
                "title": "Análise jurídica detalhada",
                "description": "Realizar análise completa dos aspectos jurídicos do caso",
                "priority": TaskPriority.HIGH,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 1,
            },
            {
                "title": "Calcular estimativa de valores",
                "description": "Estimar valores de indenização e chances de sucesso",
                "priority": TaskPriority.MEDIUM,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 3,
            },
            {
                "title": "Preparar relatório de análise",
                "description": "Compilar todas as informações em relatório estruturado",
                "priority": TaskPriority.MEDIUM,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 5,
            },
        ],
        "closure": [
            {
                "title": "Preparar documentos de fechamento",
                "description": "Organizar todos os documentos necessários para o fechamento",
                "priority": TaskPriority.HIGH,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 1,
            },
            {
                "title": "Comunicar resultado ao cliente",
                "description": "Informar o cliente sobre o resultado final do caso",
                "priority": TaskPriority.HIGH,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 1,
            },
            {
                "title": "Arquivar documentos",
                "description": "Organizar e arquivar toda a documentação do caso",
                "priority": TaskPriority.LOW,
                "ai_agent_flag": AiAgentFlag.PENDING,
                "days_offset": 7,
            },
        ],
    }

    # Get template tasks
    template_tasks = templates.get(template_name.lower())
    if not template_tasks:
        available_templates = ", ".join(templates.keys())
        return ToolResult(
            type=ToolResultType.SIMPLE_RESPONSE,
            content=SimpleResponseResult(message=f"❌ Template '{template_name}' não encontrado. Templates disponíveis: {available_templates}"),
        )

    # Create markdown output
    markdown_output = f"""# 📋 Tarefas Criadas por Template

**Template:** `{template_name.upper()}`
**Caso ID:** `{case_id}`
**Estágio:** `{case_stage}`
**Data de Criação:** {datetime.now().strftime("%d/%m/%Y %H:%M:%S")}

---

## ✅ Tarefas Criadas:

"""

    # Create individual tasks
    for i, task_template in enumerate(template_tasks, 1):
        task_id = f"TASK-{case_id}-{template_name.upper()}-{i:02d}"
        due_date = datetime.now() + timedelta(days=task_template["days_offset"])

        # Format AI agent flag for display
        ai_agent_display = {
            AiAgentFlag.NONE: "❌ Sem acompanhamento",
            AiAgentFlag.PENDING: "⏳ Aguardando AI agent",
            AiAgentFlag.ASSIGNED: "🤖 AI agent atribuído",
            AiAgentFlag.COMPLETED: "✅ AI agent concluído",
        }.get(task_template["ai_agent_flag"], "❓ Status desconhecido")

        markdown_output += f"""### {i}. {task_template['title']}

**🆔 ID:** `{task_id}`
**📝 Descrição:** {task_template['description']}
**⚡ Prioridade:** {task_template['priority'].value}
**📅 Vencimento:** {due_date.strftime("%d/%m/%Y")}
**📊 Status:** {TaskStatus.TODO.value}
**🤖 AI Agent Flag:** {ai_agent_display}

---

"""

    markdown_output += f"""
✅ **{len(template_tasks)} tarefas criadas com sucesso para o caso {case_id}!**
"""

    return ToolResult(
        type=ToolResultType.SIMPLE_RESPONSE,
        content=SimpleResponseResult(message=markdown_output),
    )


# List of all task creation tools
TASK_CREATION_TOOLS = [
    create_task,
    create_task_template,
]
