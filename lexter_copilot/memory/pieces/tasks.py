from datetime import datetime, timedelta, timezone
from typing import List, Optional

from lexter_copilot.external_services.clients import laas_client
from lexter_copilot.external_services.laas_core.schemas.tasks import Task, TaskPriority, TaskStage
from lexter_copilot.memory.base import BaseMemoryPiece, MemoryKey


class TasksMemoryPiece(BaseMemoryPiece):
    """Memory component that stores and manages tasks for a claim"""

    key: MemoryKey = MemoryKey.TASKS
    partner_id: str
    claim_id: str
    _tasks: Optional[List[Task]] = None

    @staticmethod
    def _get_utc_now() -> datetime:
        """Get current UTC time"""
        return datetime.now(timezone.utc)

    @staticmethod
    def _normalize_datetime(dt: datetime) -> datetime:
        """Convert datetime to UTC if timezone-naive, otherwise return as-is"""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    @staticmethod
    def _calculate_days_difference(from_date: datetime, to_date: datetime) -> int:
        """Calculate days difference between two dates, handling timezones properly"""
        from_date_utc = TasksMemoryPiece._normalize_datetime(from_date)
        to_date_utc = TasksMemoryPiece._normalize_datetime(to_date)
        return (to_date_utc - from_date_utc).days

    @staticmethod
    def _format_task_list_with_overflow(tasks: List[Task], limit: int, task_type: str) -> str:
        """Format a list of tasks with overflow message"""
        result = ""
        for task in tasks[:limit]:
            result += f"- {task.title}\n"

        if len(tasks) > limit:
            result += f"... e mais {len(tasks) - limit} tarefas {task_type}"

        return result.strip()

    def load(self, reload: bool = False) -> None:
        """Load tasks from LaaS Core API if not loaded or if reload is requested"""
        if self._is_loaded and not reload:
            self._log.debug("Tasks already loaded, skipping load")
            return

        self._log.info(f"Loading tasks for claim {self.claim_id}")
        try:
            tasks_response = laas_client.get_tasks(claim_id=self.claim_id, partner_id=self.partner_id, limit="100")
            self._tasks = tasks_response.data
            self._is_loaded = True
            self._log.debug(f"Loaded {len(self._tasks)} tasks successfully")
        except Exception as e:
            self._log.error(f"Error loading tasks: {e}")
            self._tasks = []

    @property
    def tasks(self) -> List[Task]:
        """Get all tasks, loading if not loaded yet"""
        if not self._is_loaded:
            self.load()
        return self._tasks or []

    def get_active_tasks(self) -> List[Task]:
        """Get tasks that are not completed or cancelled"""
        return [task for task in self.tasks if task.stage not in [TaskStage.FEITO.value, TaskStage.CANCELADA.value]]

    def get_pending_tasks(self) -> List[Task]:
        """Get tasks with 'A fazer' stage"""
        return [task for task in self.tasks if task.stage == TaskStage.A_FAZER.value]

    def get_in_progress_tasks(self) -> List[Task]:
        """Get tasks with 'Em andamento' stage"""
        return [task for task in self.tasks if task.stage == TaskStage.EM_ANDAMENTO.value]

    def get_completed_tasks(self) -> List[Task]:
        """Get tasks with 'Feito' stage"""
        return [task for task in self.tasks if task.stage == TaskStage.FEITO.value]

    def get_overdue_tasks(self) -> List[Task]:
        """Get tasks that are overdue (due date passed and not completed)"""
        now = self._get_utc_now()
        overdue_tasks = []

        for task in self.get_active_tasks():
            if task.due_date and self._normalize_datetime(task.due_date) < now:
                overdue_tasks.append(task)

        return overdue_tasks

    def get_upcoming_tasks(self, days_ahead: int = 7) -> List[Task]:
        """Get tasks due in the next N days"""
        now = self._get_utc_now()
        future_date = now + timedelta(days=days_ahead)
        upcoming_tasks = []

        for task in self.get_active_tasks():
            if task.due_date:
                task_due_date = self._normalize_datetime(task.due_date)
                if now <= task_due_date <= future_date:
                    upcoming_tasks.append(task)

        return upcoming_tasks

    def get_high_priority_tasks(self) -> List[Task]:
        """Get tasks with HIGH or URGENT priority"""
        return [task for task in self.get_active_tasks() if task.priority in [TaskPriority.HIGH.value, TaskPriority.URGENT.value]]

    def get_tasks_by_stage(self, stage: str) -> List[Task]:
        """Get tasks filtered by stage"""
        return [task for task in self.tasks if task.stage == stage]

    def get_info(self) -> str:
        """Get formatted task information for the agent"""
        if not self._is_loaded:
            self.load()

        if not self._tasks:
            return "Nenhuma tarefa encontrada para este caso."

        info_sections = []
        info_sections.append(self._get_summary_section())
        info_sections.extend(self._get_priority_alert_sections())
        info_sections.extend(self._get_active_tasks_section())

        return "\n\n".join(info_sections)

    def _get_summary_section(self) -> str:
        """Get the summary section with task counts"""
        total_tasks = len(self._tasks or [])
        pending_count = len(self.get_pending_tasks())
        in_progress_count = len(self.get_in_progress_tasks())
        completed_count = len(self.get_completed_tasks())

        return f"""RESUMO DAS TAREFAS:
```
- Total: {total_tasks}
- A fazer: {pending_count}
- Em Andamento: {in_progress_count}
- Concluídas: {completed_count}
```"""

    def _get_priority_alert_sections(self) -> List[str]:
        """Get priority alert sections (overdue, upcoming, high priority)"""
        sections = []

        alert_configs = [
            (self.get_overdue_tasks(), self._format_overdue_tasks, "⚠️ TAREFAS ATRASADAS:"),
            (self.get_upcoming_tasks(), self._format_upcoming_tasks, "📅 PRÓXIMAS TAREFAS (7 dias):"),
            (self.get_high_priority_tasks(), self._format_high_priority_tasks, "🔥 TAREFAS DE ALTA PRIORIDADE:"),
        ]

        for tasks, formatter, header in alert_configs:
            if tasks:
                section = self._format_alert_section(tasks, formatter, header)
                sections.append(section)

        return sections

    def _format_alert_section(self, tasks: List[Task], formatter, header: str) -> str:
        """Format an alert section with consistent structure"""
        task_list = ""
        for task in tasks[:3]:  # Show first 3 tasks
            task_list += formatter(task)

        if len(tasks) > 3:
            task_type = header.split()[-1].lower().rstrip(":")  # Extract task type from header
            task_list += f"... e mais {len(tasks) - 3} tarefas {task_type}"

        return f"""{header}
```
{task_list.strip()}
```"""

    def _format_overdue_tasks(self, task: Task) -> str:
        """Format a single overdue task"""
        if task.due_date:
            days_overdue = self._calculate_days_difference(task.due_date, self._get_utc_now())
            return f"- [{task.id}] {task.title} (Atrasada há {days_overdue} dias)\n"
        return f"- [{task.id}] {task.title}\n"

    def _format_upcoming_tasks(self, task: Task) -> str:
        """Format a single upcoming task"""
        if task.due_date:
            days_until = self._calculate_days_difference(self._get_utc_now(), task.due_date)
            return f"- [{task.id}] {task.title} (Vence em {days_until} dias)\n"
        return f"- [{task.id}] {task.title}\n"

    def _format_high_priority_tasks(self, task: Task) -> str:
        """Format a single high priority task"""
        return f"- [{task.id}] {task.title} [{task.priority}]\n"

    def _get_active_tasks_section(self) -> List[str]:
        """Get active tasks detail section"""
        active_tasks = self.get_active_tasks()
        if not active_tasks:
            return []

        task_details = ""
        for task in active_tasks[:5]:  # Show first 5 active tasks
            task_details += self._format_task_detail(task)

        if len(active_tasks) > 5:
            task_details += f"... e mais {len(active_tasks) - 5} tarefas ativas"

        active_info = f"""TAREFAS ATIVAS:
```
{task_details.strip()}
```"""

        return [active_info]

    def _format_task_detail(self, task: Task) -> str:
        """Format a single task detail"""
        due_date_str = "Sem prazo"
        if task.due_date:
            # Check if the date has time information (not just 00:00:00)
            if task.due_date.hour != 0 or task.due_date.minute != 0 or task.due_date.second != 0:
                due_date_str = task.due_date.strftime("%d/%m/%Y %H:%M")
            else:
                due_date_str = task.due_date.strftime("%d/%m/%Y")

        assignee_name = task.assignee.name if task.assignee and task.assignee.name else "Não atribuída"

        description_line = ""
        if task.description:
            description_line = f"\n  Descrição: {task.description[:100]}{'...' if len(task.description) > 100 else ''}"

        return f"""- [{task.id}] {task.title}
  Status: {task.stage} | Prioridade: {task.priority}
  Responsável: {assignee_name} | Prazo: {due_date_str}{description_line}

"""

    def has_tasks(self) -> bool:
        """Check if there are any tasks for this claim"""
        return len(self.tasks) > 0

    def has_active_tasks(self) -> bool:
        """Check if there are any active tasks for this claim"""
        return len(self.get_active_tasks()) > 0

    def has_overdue_tasks(self) -> bool:
        """Check if there are any overdue tasks for this claim"""
        return len(self.get_overdue_tasks()) > 0

    def get_task_by_id(self, task_id: str) -> Optional[Task]:
        """Get a specific task by ID"""
        for task in self.tasks:
            if task.id == task_id:
                return task
        return None


if __name__ == "__main__":
    # Example usage
    claim_id = "684307550dfad8c3d22f4414"
    claim = laas_client.get_claim(claim_id)
    partner_id = claim.partner_id

    # Create and load tasks memory
    tasks_memory = TasksMemoryPiece(partner_id=partner_id, claim_id=claim_id)
    self = tasks_memory

    self = tasks_memory

    # Load tasks from API
    tasks_memory.load()

    tasks_memory.tasks

    # Get information
    print(tasks_memory.get_info())

    # Get specific task types
    print(f"Active tasks: {len(tasks_memory.get_active_tasks())}")
    print(f"Overdue tasks: {len(tasks_memory.get_overdue_tasks())}")
    print(f"Upcoming tasks: {len(tasks_memory.get_upcoming_tasks())}")
