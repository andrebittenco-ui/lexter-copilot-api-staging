import asyncio
import copy
import random
import re
import traceback
import uuid
from asyncio import Semaphore
from pathlib import Path
from textwrap import dedent
from typing import Any, Dict, List, Optional, Union

import boto3
import dpath
import yaml

from lexter_copilot import enums, msgs, schemas, styles
from lexter_copilot.agents.utils import prepare_external_id
from lexter_copilot.agents_v2 import content_fixers as cfix
from lexter_copilot.agents_v2 import helper
from lexter_copilot.agents_v2.cases_crud import export_case_to_markdown_files
from lexter_copilot.agents_v2.knowledge_base import get_knowledge_base_id
from lexter_copilot.agents_v2.logic import summarize_documents
from lexter_copilot.agents_v2.logic.lines_to_html import markdown_to_html
from lexter_copilot.agents_v2.logic.shared import prepare_input_for_message
from lexter_copilot.agents_v2.utils import convert_pdf_to_images, get_digits_prefix
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.core.database import get_table
from lexter_copilot.core.settings import AGENTS_V2_BASE_DIR
from lexter_copilot.crud import cases as cases_crud
from lexter_copilot.external_services.clients import load_balancer_stf_cliente
from lexter_copilot.external_services.lite_llm import format_output, try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import (
    normalize,
    validate_exact_match,
    validate_no_repeated_words,
    validate_pydantic_schema,
    validate_regex_pattern,
)
from lexter_copilot.logic.check_files import check_files_from_user_inputs, get_file_status_and_content
from lexter_copilot.schemas import CheckFilesOutputBody, FileUserInput
from lexter_copilot.schemas import cases as case_schemas
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.schemas.skills import ProcessSkillInput
from lexter_copilot.utils import clean_tags_text

DEFAULT_CHUNK_SIZE = 500
s3_client = boto3.client("s3")


class BaseAgent:
    def __init__(
        self,
        agent_location: str,
        agents_config_path: Optional[Path] = None,
        tasks_config_path: Optional[Path] = None,
        max_concurrent_tasks: int = 10,
        overwrite: bool = False,
        tasks_cfg_overwrite: bool = False,
    ):
        # Set agent location and metadata
        self.__path__ = AGENTS_V2_BASE_DIR / agent_location
        self.__subject_folder__ = self.__path__.parent.parent.stem  # e.g. "pieces"
        self.__name__ = self.__path__.parent.stem  # e.g. "agnostic_complaint"
        self.__version__ = self.__path__.stem  # e.g. "v4"
        self.__full_name__ = f"{self.__name__}_{self.__version__}"
        self.log("Initializing Agent")

        # Initialize AWS clients
        self.s3_client = boto3.client("s3")
        self.sfn_client = load_balancer_stf_cliente
        self.table = get_table()
        self.overwrite = overwrite
        self.tasks_cfg_overwrite = tasks_cfg_overwrite
        self.FAIL_MSG = msgs.DEFAULT_FAIL_MSG

        # Static configuration that is loaded during agent setup
        self.STYLES_MAP = styles.STYLES_MAP_3  # Styling configuration for outputs
        self._set_config_paths(agents_config_path, tasks_config_path)
        self._load_agents_config()
        self._load_tasks_config()

        # Dynamic state that changes during execution
        self.case = None  # Current legal case being processed
        self.header_args = None  # Request headers and metadata
        # Add semaphore for controlling concurrent tasks
        self._task_semaphore = Semaphore(max_concurrent_tasks)
        self.log(f"Initialized task semaphore with max_concurrent_tasks={max_concurrent_tasks}")

    def _set_config_paths(self, agents_config_path: Optional[Path], tasks_config_path: Optional[Path]):
        """Set configuration paths for agents and tasks."""
        config_dir = self.__path__ / "config"
        self.agents_config_path = agents_config_path or config_dir / "agents.yaml"
        self.tasks_config_dir = tasks_config_path or config_dir
        self.tasks_config_path = self.tasks_config_dir / "tasks.yaml"
        self.tasks_qa_config_path = self.tasks_config_dir / "tasks_qa.yaml"

    def check_files_process_skill(
        self,
        input_: ProcessSkillInput,
    ) -> CheckFilesOutputBody:
        """
        Find all the file user inputs in the payload and check their status.
        - Input:
            - input_: ProcessSkillInput
        - Output: CheckFilesOutputBody
        """
        file_user_inputs = find_file_user_inputs_in_payload(input_.payload)
        check_files_output = check_files_from_user_inputs(file_user_inputs)
        return check_files_output

    def skill_predict(self, input_, **kwargs):
        """
        Predict the output of the agent for the SKILL input.
        - Input:
            - input_: ProcessSkillInput
        - Output: ProcessSkillOutput
        """
        pass

    def load_configs(self, header_args: HeaderArgs, case: case_schemas.Case):
        """Load agent and task configurations from YAML files."""
        self.header_args = header_args
        self.case = case
        self.case.id = header_args.request_id or self.case.id
        self.case.tasks_cfg = self.tasks_cfg

        # Load conectivos
        conectivos_fpath = self.__path__ / "config" / "conectivos.yaml"
        if conectivos_fpath.exists():
            with open(conectivos_fpath, "r") as f:
                self.case.conectivos = yaml.safe_load(f)

        # Load conectivos custom
        conectivos_custom_fpath = self.__path__ / "config" / "conectivos_custom.yaml"
        if conectivos_custom_fpath.exists():
            with open(conectivos_custom_fpath, "r") as f:
                self.case.conectivos_custom = yaml.safe_load(f)

        # Load style guide if exists
        style_guide_fpath = self.__path__ / "config" / "style_guide.yaml"
        if style_guide_fpath.exists():
            with open(style_guide_fpath, "r") as f:
                self.case.style_guide = yaml.safe_load(f)

        # Load merits order
        merits_order_fpath = self.__path__ / "config" / "merits_order.yaml"
        if merits_order_fpath.exists():
            with open(merits_order_fpath, "r") as f:
                self.case.merits_order = yaml.safe_load(f)

        # Load merits strategy example
        merits_strategy_example_fpath = self.__path__ / "config" / "merits_strategy_example.yaml"
        if merits_strategy_example_fpath.exists():
            with open(merits_strategy_example_fpath, "r") as f:
                self.case.merits_strategy_example = yaml.safe_load(f)

        # Load types of paragraph
        types_of_paragraph_fpath = self.__path__ / "config" / "tipos_de_paragrafo.yaml"
        if types_of_paragraph_fpath.exists():
            with open(types_of_paragraph_fpath, "r") as f:
                self.case.tipos_de_paragrafo = yaml.safe_load(f)

        # Load vade mecum
        vade_mecum_fpath = self.__path__ / "config" / "vade_mecum.yaml"
        if vade_mecum_fpath.exists():
            with open(vade_mecum_fpath, "r") as f:
                self.case.vade_mecum = yaml.safe_load(f)

        # Load conectivos por tipo de parágrafo
        conectivos_por_tipo_paragrafo_fpath = self.__path__ / "config" / "conectivos_por_tipo_paragrafo.yaml"
        if conectivos_por_tipo_paragrafo_fpath.exists():
            with open(conectivos_por_tipo_paragrafo_fpath, "r") as f:
                self.case.conectivos_por_tipo_paragrafo = yaml.safe_load(f)

    def _load_agents_config(self):
        """Load agents configuration from YAML."""
        self.log(f"Loading agents config from {self.agents_config_path.name}...", how="debug")
        try:
            with open(self.agents_config_path, "r") as f:
                agents_yaml = yaml.safe_load(f)
                self.agents_cfg = {name: case_schemas.Agent(**cfg) for name, cfg in agents_yaml.items()}
        except (FileNotFoundError, yaml.YAMLError) as e:
            self.log(f"Error loading agents config: {e}", how="error")
            raise

    def _load_tasks_config(self):
        """Load tasks configuration from specified YAML files in the tasks config directory."""
        self.log("Loading tasks config from directory...")
        try:
            tasks_yaml = {}
            specified_task_files = [
                "tasks_preparacao.yaml",
                "tasks_enderecamento.yaml",
                "tasks_fatos.yaml",
                "tasks_meritos.yaml",
                "tasks_pedidos.yaml",
                "tasks_content_fixers.yaml",
                "tasks_qa.yaml",
                "tasks_preparacao_qa.yaml",
                "tasks_enderecamento_qa.yaml",
                "tasks_fatos_qa.yaml",
                "tasks_meritos_qa.yaml",
                "tasks_pedidos_qa.yaml",
            ]
            for task_file_name in specified_task_files:
                task_file_path = self.tasks_config_dir / task_file_name
                self.log(f"Loading tasks config from {task_file_path.name}...", how="debug")
                with open(task_file_path, "r") as f:
                    file_tasks_yaml = yaml.safe_load(f)
                    tasks_yaml.update(file_tasks_yaml)

            # Parse tasks config
            tasks_cfg: Dict[str, case_schemas.Task] = {}
            for pos, (task_id, task_cfg_dict) in enumerate(tasks_yaml.items()):
                if task_cfg_dict.get("pos"):
                    pos = task_cfg_dict["pos"]
                task_data = {**task_cfg_dict, "pos": pos}
                task_data["name"] = task_data.get("name", task_id)

                # Set overwrite only if overwrite is True
                if self.tasks_cfg_overwrite:
                    task_data["overwrite"] = self.tasks_cfg_overwrite
                if task_data.get("type") == "direct_prompt":
                    tasks_cfg[task_id] = case_schemas.DirectPromptTask.model_validate(task_data)
                elif task_data.get("type") == "agent_prompt":
                    tasks_cfg[task_id] = case_schemas.AgentPromptTask.model_validate(task_data)
                else:
                    # Default to agent prompt
                    tasks_cfg[task_id] = case_schemas.AgentPromptTask.model_validate(task_data)

            # Update pos of qa tasks
            for task_id, _ in tasks_cfg.items():
                if task_id.startswith("qa_"):
                    if task_id[3:] in tasks_cfg:
                        tasks_cfg[task_id].pos = tasks_cfg[task_id[3:]].pos

            self.tasks_cfg = tasks_cfg
            self.log(f"Tasks config loaded with {len(tasks_cfg)} tasks")
        except (FileNotFoundError, yaml.YAMLError) as e:
            self.log(f"Error loading tasks config: {e}", how="error")
            raise

    def log(self, msg: str, how="info"):
        log_func = getattr(logger, how, logger.info)
        case_id = self.case.id if hasattr(self, "case") and self.case is not None else None
        prefix = get_digits_prefix(case_id)
        log_func(f"{prefix}'{self.__full_name__}': {msg}")

    def log_task(self, task: case_schemas.Task, msg: str, how="info"):
        log_func = getattr(logger, how, logger.info)
        case_id = self.case.id if hasattr(self, "case") and self.case is not None else None
        prefix = get_digits_prefix(case_id)
        log_func(f"{prefix}_{task.pos:02d} - '{task.name}' iter_{task.iteration}: {msg}")

    async def start_task(
        self,
        task: case_schemas.Task,
        case_dict: Optional[Dict] = None,
    ):
        """Start a task with semaphore control."""
        if task.matrix:
            await self._process_matrix_task(task)
        else:
            async with self._task_semaphore:
                await self._process_single_task(task, case_dict=case_dict)

    async def _process_single_task(
        self,
        task: case_schemas.Task,
        case_dict: Optional[Dict] = None,
    ) -> case_schemas.TaskExecution:
        # Process task execution, handling existing executions and overwrite cases
        task_execution_name = self._prepare_task_execution_name(task)
        task_execution = cases_crud.get_case_task_execution(self.table, self.case.id, task_execution_name)
        if self._should_skip_execution(task_execution, task.overwrite):
            self.log_task(task, "Task already completed, skipping")
            return task_execution

        # Start execution
        task_execution = self._create_task_execution(task)
        try:
            if task.use_kb:
                result = await self.run_kb_task(task)
            else:
                result = await self.run_task(task, case_dict=case_dict)
            self._update_task_execution_result(task, result)
            cases_crud.complete_task_execution(self.table, self.case.id, task_execution_name, task_result=result)
        except Exception as e:
            error_traceback = traceback.format_exc()
            self.log_task(task, f"Task failed: '{str(e)}'\nTraceback:\n{error_traceback}", how="error")
            cases_crud.complete_task_execution(self.table, self.case.id, task_execution_name, error=str(e))

        if cfg.DEBUG_MODE:
            self.save_and_export_case()
        return task_execution

    def _prepare_task_execution_name(self, task: case_schemas.Task) -> str:
        """Prepare task execution name from task."""
        return f"{task.name}_{task.iteration}"

    def _should_skip_execution(self, execution: Optional[case_schemas.TaskExecution], overwrite: bool) -> bool:
        """Check if execution should be skipped based on execution status and overwrite flag."""
        has_completed_execution = execution is not None and execution.status == "completed"
        return has_completed_execution and not overwrite

    async def run_task(
        self,
        task: case_schemas.Task,
        case_dict: Optional[Dict] = None,
    ) -> str:
        """Run a single task with the given case data."""
        max_retries = 2
        attempt = 0

        while attempt < max_retries:
            try:
                self.log_task(task, f"Executing task (attempt {attempt + 1}/{max_retries})")

                # Get messages based on task type
                messages = await self._get_task_messages(task, case_dict)

                # Get parameters for this attempt
                params = self._get_attempt_params(task, attempt)

                # Get content validators
                content_validators = self._get_content_validators(task)

                # Execute LLM call
                content = await self._execute_llm_call(task, messages, params, content_validators)

                # Apply content fixers if needed
                content = await self._apply_content_fixers(task, content)

                return content

            except Exception as e:
                attempt += 1
                if attempt == max_retries:
                    error_details = self._format_error_details(e)
                    self.log_task(task, f"Task execution failed after {max_retries} attempts.\n{error_details}", how="error")
                    raise

                error_details = self._format_error_details(e)
                self.log_task(task, f"Task execution failed (attempt {attempt}/{max_retries}).\n{error_details}\nRetrying...", how="warning")
                await asyncio.sleep(1)

    async def _get_task_messages(
        self,
        task: case_schemas.Task,
        case_dict: Optional[Dict] = None,
    ) -> List[llm_schemas.Message]:
        """Get messages for task based on its type."""
        if isinstance(task, case_schemas.DirectPromptTask):
            if case_dict is None:
                case_dict = copy.deepcopy(self.case.model_dump(exclude_none=True))
            return await self._get_direct_prompt_messages(task, case_dict)
        else:
            return self._get_agent_prompt_messages(task)

    async def _get_direct_prompt_messages(
        self,
        task: case_schemas.DirectPromptTask,
        case_dict: Dict,
    ) -> List[llm_schemas.Message]:
        """Process direct prompt task messages."""
        # Process custom inputs
        for name, custom_input in task.custom_inputs.items():
            value = self._get_source_value(
                task=task,
                case_dict=case_dict,
                key=custom_input.source,
                fields=custom_input.fields,
                add_triple_backticks=custom_input.add_triple_backticks,
                filter_doc_ids_source=custom_input.filter_doc_ids_source,
                filter_doc_types=custom_input.filter_doc_types,
            )
            case_dict[name] = value

        # Process messages
        messages = copy.deepcopy(task.complete_prompt)
        for message in messages:
            message.content = message.content.replace("{{iteration}}", str(task.iteration))

            # Find and replace innermost placeholders (no nested {{}})
            pattern = r"\{\{[^\{\}]*\}\}"
            while re.search(pattern, message.content):
                matches = re.finditer(pattern, message.content)
                for match in matches:
                    key = message.content[match.start() + 2 : match.end() - 2]
                    value = self._get_source_value(case_dict, key, task, add_triple_backticks=False)
                    value = str(value).replace("```", "").strip()
                    if not value:
                        self.log_task(task, f"Warning: Empty value for placeholder '{key}'", how="warning")
                    message.content = message.content[: match.start()] + value + message.content[match.end() :]
                    break

        return messages

    def _get_agent_prompt_messages(self, task: case_schemas.Task) -> List[llm_schemas.Message]:
        """Get messages for agent prompt task."""
        task_inputs = self.prepare_task_inputs(task)
        system_msg = self.prepare_system_msg(task)
        user_msg = llm_schemas.Message(role="user", content=prepare_input_for_message(task_inputs))
        return [system_msg, user_msg]

    def _get_attempt_params(self, task: case_schemas.Task, attempt: int) -> Dict:
        """Get parameters based on attempt number."""
        if attempt == 0:
            return self.prepare_task_params(task.params)
        return self.prepare_task_params(task.fallback_params or task.params)

    def _get_content_validators(self, task: case_schemas.Task) -> List:
        """Get content validators from task config."""
        validators = []
        if task.validators:
            for validator_config in task.validators:
                if validator_config["type"] == "regex_pattern":
                    validators.append(validate_regex_pattern(validator_config["pattern"]))
                elif validator_config["type"] == "exact_match":
                    validators.append(
                        validate_exact_match(
                            values=validator_config["values"],
                            use_lowercase=validator_config.get("use_lowercase", True),
                            remove_accents=validator_config.get("remove_accents", True),
                            strip_spaces=validator_config.get("strip_spaces", True),
                            strip_breaklines=validator_config.get("strip_breaklines", True),
                            strip_quotes=validator_config.get("strip_quotes", True),
                        )
                    )
                elif validator_config["type"] == "no_repeated_words":
                    validators.append(
                        validate_no_repeated_words(
                            max_repetitions=validator_config["max_repetitions"],
                            ignore_stopwords=validator_config.get("ignore_stopwords", True),
                            ignore_words=validator_config.get("ignore_words", None),
                        )
                    )
                elif validator_config["type"] == "pydantic_schema":
                    validators.append(validate_pydantic_schema(validator_config["schema"]))
        return validators

    async def _execute_llm_call(
        self,
        task: case_schemas.Task,
        messages: List[llm_schemas.Message],
        params: Dict,
        content_validators: List,
    ) -> str:
        """Execute LLM call with given parameters."""
        messages_dicts = [msg.model_dump() for msg in messages]
        llm_response = await try_call_load_balancer_proxy_async(
            messages,
            params=params,
            base_agent=self,
            header_args=self.header_args,
            action=f"{task.name}_{task.iteration}",
            external_id=prepare_external_id("agnos", messages_dicts, params),
            base_metadata_dict={"tags": task.tags},
            content_validators=content_validators,
            validate_content_retries=4,
        )
        if not llm_response.success:
            raise Exception(llm_response.error_msg)
        return format_output(llm_response.chat_completion)

    async def _apply_content_fixers(self, task: case_schemas.Task, content: str) -> str:
        """Apply content fixers to the response."""
        if not task.content_fixers:
            return content

        for content_fixer in task.content_fixers:
            if content_fixer["name"] == cfix.NORMALIZAR_STRING:
                content = await self.normalizar_string(task, content, content_fixer)
            elif content_fixer["name"] == cfix.AJUSTAR_REFERENCIAS_DOCUMENTOS:
                content = await self.ajustar_referencias_documentos(task, content, content_fixer)
            elif content_fixer["name"] == cfix.REMOVER_FORMATACAO:
                content = cfix.remover_formatacao(content)
            elif content_fixer["name"] == cfix.REMOVER_TAGS_ARGUMENTOS:
                content = cfix.remover_tags_argumentos(content)
            else:
                self.log_task(task, f"Unknown content fixer: {content_fixer['name']}", how="warning")
        return content

    def _format_error_details(self, error: Exception) -> str:
        """Format error details for logging."""
        return f"Error type: {type(error).__name__}\nError message: {str(error)}\nTraceback:\n{traceback.format_exc()}"

    async def normalizar_string(self, task: case_schemas.Task, content: str, content_fixer: Dict) -> str:
        """Normalize string to lowercase."""
        return normalize(content, **content_fixer.get("params", {}))

    async def ajustar_referencias_documentos(self, task: case_schemas.Task, content: str, content_fixer: Dict) -> str:
        """
        Find and fix invalid document references in content using content fixer task.

        Args:
            content: Text content to check for document references

        Returns:
            Content with valid document references after attempting fixes

        Note:
            Will make up to 3 attempts to fix invalid references, keeping the version
            that reduces or maintains the number of invalid references.
        """
        MAX_ATTEMPTS = 3
        placeholder = "DOCUMENT_ID_INVALIDO"

        fixed_content = content

        for _ in range(MAX_ATTEMPTS):
            invalid_refs = self._get_invalid_doc_refs(fixed_content)
            if not invalid_refs:
                break

            try:
                fixed_content = await self._attempt_fix_doc_references(task, fixed_content, invalid_refs, placeholder)
            except Exception as e:
                error_details = f"Error fixing document references:\nError type: {type(e).__name__}\nError message: {str(e)}\nInvalid references: {invalid_refs}\nTraceback:\n{traceback.format_exc()}"
                self.log_task(task, error_details, how="error")

        return fixed_content

    def _get_invalid_doc_refs(self, content: str) -> list[str]:
        """
        Find invalid document references in content.

        Args:
            content: Text content to check for document references

        Returns:
            List of invalid document references
        """
        doc_refs = re.findall(r"(?:DDD_[a-zA-Z0-9]+|DOC_[a-zA-Z0-9]+|DOCUMENT_ID_INVALIDO|DOC\.\s+:)", content)
        valid_doc_ids = {doc.document_id for doc in self.case.documents}
        return sorted(set([ref for ref in doc_refs if ref not in valid_doc_ids]))

    async def _attempt_fix_doc_references(self, task: case_schemas.Task, content: str, invalid_refs: list[str], placeholder: str) -> str:
        """Helper method to attempt fixing invalid references in a single pass"""
        # Prepare content fixer task
        content_fixer_task = copy.deepcopy(self.tasks_cfg["ajustar_referencias_documentos"])
        content_fixer_task.overwrite = True

        # Replace invalid refs with placeholder
        temp_content = copy.deepcopy(content)
        for invalid_ref in invalid_refs:
            temp_content = temp_content.replace(invalid_ref, placeholder)

        # Run content fixer
        task_id = uuid.uuid4().int
        if not hasattr(self.case, "ajustar_referencias_documentos"):
            setattr(self.case, "ajustar_referencias_documentos", {})
        self.case.ajustar_referencias_documentos[str(task_id)] = {"trecho": temp_content}
        content_fixer_task.iteration = task_id
        await self.start_task(content_fixer_task)

        # Get and validate results
        new_content = self.case.ajustar_referencias_documentos[str(task_id)]["output"]
        new_invalid_refs = self._get_invalid_doc_refs(new_content)

        # Only keep new content if it reduced or maintained invalid ref count
        return new_content if len(new_invalid_refs) <= len(invalid_refs) else content

    def prepare_system_msg(self, task: case_schemas.Task) -> llm_schemas.Message:
        """Prepare system message with agent role and task description"""
        agent_cfg = self.agents_cfg[task.agent]
        base_msg = dedent(
            """
            Você está atuando como {}.

            Seu objetivo é: {}

            Histórico: {}

            Sua tarefa é: {}

            Resultado esperado: {}
            """
        ).format(agent_cfg.role, agent_cfg.goal, agent_cfg.backstory, task.description, task.expected_output)

        if task.output_example:
            base_msg += dedent(
                """
            Exemplo de resultado: ```
            {}```
            """
            ).format(task.output_example)

        return llm_schemas.Message(role="system", content=base_msg)

    def prepare_task_inputs(self, task: case_schemas.Task) -> Dict[str, Any]:
        """Prepare inputs required for a task from case data"""
        if task.task_inputs:
            return task.task_inputs

        task_inputs = {}

        for input_name, input_spec in task.expected_input.items():
            if input_spec.source:
                value = self._get_source_value(self.case.model_dump(), input_spec.source, task, input_spec.fields)
            elif input_spec.content:
                value = input_spec.content
            else:
                value = None

            # # Handle missing required inputs
            # if value is None and not input_spec.optional:
            #     raise ValueError(f"Required input '{input_spec.source}' not found in case data")

            # Apply any filters
            if input_spec.filter:
                value = self._apply_filter(value, input_spec.filter)

            key = f"{input_name} ({' '.join(input_spec.description.splitlines())})"
            task_inputs[key] = value

        return task_inputs

    def _get_source_value(
        self,
        case_dict: Dict[str, Any],
        key: str,
        task: case_schemas.Task,
        fields: Optional[List[str]] = None,
        add_triple_backticks: bool = True,
        filter_doc_ids_source: Optional[str] = None,
        filter_doc_types: Optional[List[str]] = None,
    ) -> Any:
        """
        Get value from source path, handling iterations and errors
        - filter_doc_ids_source: Se fornecido, vai procurar por todos os document_ids na string nesse location e ira filtrar os valores de acordo
        """
        try:
            source = copy.deepcopy(key)

            if "{{iteration}}" in source:
                source = source.replace("{{iteration}}", str(task.iteration))

            if source == "/conectivos":
                values = [str(self._get_random_values_from_dict_list_item(self.case.conectivos))]
            elif source.startswith("/conectivos_custom/"):
                type_ = source.split("/")[-1]  # Get the type from the path
                values = [str(self._get_random_values_from_dict_list_item(self.case.conectivos_custom.get(type_, [])))]
            elif source == "/conectivos_por_tipo_paragrafo":
                values = [str(self._get_random_values_from_dict_list_item(self.case.conectivos_por_tipo_paragrafo))]
            else:
                values = dpath.values(case_dict, source) if case_dict else []
        except (AttributeError, TypeError, ValueError) as e:
            self.log_task(task, f"Error processing source {source}: {e}", how="error")
            values = []

        if len(values) == 0:
            return None

        if filter_doc_ids_source:
            filter_doc_ids_source_ = copy.deepcopy(filter_doc_ids_source)
            filter_doc_ids_source_ = filter_doc_ids_source_.replace("{{iteration}}", str(task.iteration))
            values_with_doc_ids = dpath.values(case_dict, filter_doc_ids_source_)
            filter_doc_ids = re.findall(r"DDD_[a-zA-Z0-9]+", str(values_with_doc_ids))
            values = [value for value in values if value["document_id"] in filter_doc_ids]

        if filter_doc_types and isinstance(values, list):
            values = [value for value in values if isinstance(value, dict) and value.get("doc_type") in filter_doc_types]

        formatted_values = [self.get_value_str(value, fields=fields, add_triple_backticks=add_triple_backticks) for value in values]
        return "\n\n".join(formatted_values)

    def _get_random_values_from_dict_list_item(
        self,
        dict_list_item: Dict[str, List[str]],
        n: int = 1,
    ) -> List[str]:
        """
        Randomly sample n values from each non-empty list in the dictionary and return shuffled combined results.

        Args:
            dict_list_item: Dictionary mapping keys to lists of strings
            n: Number of samples to take from each list

        Returns:
            List of randomly sampled and shuffled strings
        """
        # Sample n items from each non-empty list
        sampled_values = {}
        for key, values in dict_list_item.items():
            if values:  # Check if list is non-empty
                sampled_values[key] = random.sample(values, min(n, len(values)))

        # Flatten list of lists into single list
        combined_values = list(sum(sampled_values.values(), []))

        # Shuffle combined results
        random.shuffle(combined_values)

        return combined_values

    def get_value_str(
        self,
        value: Union[str, Dict[str, Any], List[Any]],
        fields: Optional[List[str]] = None,
        add_triple_backticks: bool = True,
    ) -> str:
        if isinstance(value, dict):
            if value.get("source") == enums.SourceType.TEXT:
                output = value.get("text")
            elif value.get("source") == enums.SourceType.FILE:
                file = schemas.File.model_validate(value["file"])
                _, content = get_file_status_and_content(file)
                output = clean_tags_text(content)
            else:
                if fields:
                    value_ = {field: value[field] for field in fields if field in value}
                else:
                    value_ = value
                output = ""
                for k, v in value_.items():
                    v_one_line = "; ".join(str(v).splitlines())
                    output += f"{k}: {v_one_line}\n"
        elif isinstance(value, list):
            output = ""
            for item in value:
                output += self.get_value_str(item, fields, add_triple_backticks=False) + "\n\n"
        else:
            output = str(value)
        output = output.strip()
        if add_triple_backticks:
            output = f"```\n{output}\n```"
        return output

    def _apply_filter(self, value: Any, filter_spec: Dict[str, str]) -> Any:
        """Apply filter to value if applicable"""
        if not isinstance(value, list):
            return value

        field = filter_spec["field"]
        expected = filter_spec["value"]

        return [item for item in value if isinstance(item, dict) and field in item and item[field] == expected]

    def prepare_task_params(self, task_params: Dict[str, Any]) -> llm_schemas.ChatParameters:
        """Merge default, agent and task parameters"""
        default_params = {"deployment_name": "claude-3-5-haiku", "temperature": 0.2, "timeout": 60 * 3}
        final_params = default_params | task_params
        return llm_schemas.ChatParameters.model_validate(final_params)

    def get_matrix_items_deprecated(self, task: case_schemas.Task) -> List[Dict[str, Any]]:
        """Get items to iterate over for a matrix task."""
        matrix = task.matrix.__root__

        if matrix.how == "iterate_items":
            raise NotImplementedError("Iterate items matrix not implemented")
        elif matrix.how == "split_string_by_regex":
            source_text = dpath.get(self.case.model_dump(), matrix.source)
            contents = self._matrix_split_regex(source_text, matrix.pattern)
            matrix_expected_input_key = [k for k, v in task.expected_input.items() if v.type == "matrix_output"][0]
            current_expected_input = task.expected_input[matrix_expected_input_key]
            return [{"content": content, "description": current_expected_input.description} for content in contents]
        elif matrix.how == "items_in_list":
            items = dpath.get(self.case.model_dump(), matrix.source)
            return [{"item": item} for item_num, item in enumerate(items.items())]
        else:
            raise ValueError("Unknown matrix type")

    def _create_task_execution(self, task: case_schemas.Task) -> case_schemas.TaskExecution:
        """Start tracking execution of a task."""
        task_execution_name = self._prepare_task_execution_name(task)
        task_execution = case_schemas.TaskExecution(
            exec_name=task_execution_name,
            task_name=task.name,
            case_id=self.case.id,
            user_id=self.header_args.user_id,
            iteration=task.iteration,
            status="pending",
        )
        cases_crud.insert_case_task_execution(self.table, task_execution)

        # Store task execution in case object for easy access and tracking of execution state
        self.case.task_executions[task_execution.exec_name] = task_execution
        return task_execution

    def _is_task_completed(self, exec_name: str) -> bool:
        """Check if a task has been completed."""
        execution = cases_crud.get_case_task_execution(self.table, self.case.id, exec_name)
        return execution is not None and execution.status == "completed"

    def save_and_export_case(
        self,
        export_all_files: bool = False,
    ) -> Optional[Path]:
        """Save case to database and export to files."""
        zip_path = export_case_to_markdown_files(
            self.__full_name__,
            self.case,
            self.tasks_cfg,
            convert_to_html=export_all_files,
            export_input_file=export_all_files,
            zip_results=export_all_files,
        )
        return zip_path

    def _set_matrix_attr(self, matrix: case_schemas.Matrix, values: List[Any]):
        """
        Set a matrix attribute on the case by creating self.case.{matrix_name}.
        For each value in values, creates an entry at self.case.{matrix_name}[iter_key]["output"].
        """
        if not matrix.name:
            self.log("Warning: Matrix name is not set", how="warning")
            return

        # Create self.case.{matrix_name} if it doesn't exist
        matrix_attr_name = matrix.name
        if not hasattr(self.case, matrix_attr_name):
            setattr(self.case, matrix_attr_name, {})

        # Get reference to self.case.{matrix_name}
        case_matrix_attr = getattr(self.case, matrix_attr_name)

        # Set each value at self.case.{matrix_name}[iter_key]["output"]
        for iter_key, value in enumerate(values):
            iter_key_str = str(iter_key)
            if iter_key_str not in case_matrix_attr:
                case_matrix_attr[iter_key_str] = {}
            case_matrix_attr[iter_key_str]["output"] = value

    def _update_task_execution_result(self, task: case_schemas.Task, result):
        """Update case with task results and save."""
        if not hasattr(self.case, task.name):
            setattr(self.case, task.name, {})
        task_results = getattr(self.case, task.name)
        iter_key_str = str(task.iteration or 0)
        if iter_key_str not in task_results:
            task_results[iter_key_str] = {}
        task_results[iter_key_str]["output"] = result

        metadata = {}
        if task.matrix:
            matrix_root = task.matrix.__root__
            if matrix_root.how == "iterate_items":
                metadata = {"matrix_item": matrix_root.items[task.iteration]}
            elif matrix_root.how == "split_string_by_regex":
                metadata = {"pattern": matrix_root.pattern}
            elif matrix_root.how == "items_in_list":
                metadata = {"iteration": task.iteration}
        task_results[iter_key_str]["metadata"] = metadata
        self.log_task(task, "Result updated")

    def start_sequential_tasks(self, *tasks: case_schemas.Task):
        return asyncio.create_task(self._start_sequential_tasks(*tasks))

    async def _start_sequential_tasks(self, *tasks: case_schemas.Task) -> asyncio.Task:
        """Start tasks sequentially."""
        for task in tasks:
            await self.start_task(task)

    async def _process_matrix_task(self, task: case_schemas.Task):
        matrix = task.matrix.__root__
        coroutines = []

        if matrix.how == "iterate_items":
            pass
        elif matrix.how == "items_in_list":
            coroutines.extend(self._process_items_in_list_matrix(task, matrix))
        elif matrix.how == "split_string_by_regex":
            coroutines.extend(self._process_split_string_matrix(task, matrix))
        else:
            raise ValueError("Unknown matrix type")

        await asyncio.gather(*coroutines)

    def _process_items_in_list_matrix(self, task: case_schemas.Task, matrix: case_schemas.MatrixItemsInList):
        items = dpath.get(self.case.model_dump(), matrix.source)

        coroutines = []
        for iter_num, _ in items.items():
            if isinstance(task, case_schemas.DirectPromptTask):
                new_task = case_schemas.DirectPromptTask.model_validate(task.model_dump())
            else:
                new_task = case_schemas.AgentPromptTask.model_validate(task.model_dump())
            new_task.iteration = str(iter_num)
            new_task.matrix = None
            coroutine = self.start_task(new_task)
            coroutines.append(coroutine)
        return coroutines

    def _process_split_string_matrix(self, task: case_schemas.Task, matrix: case_schemas.MatrixSplitString):
        source_text = dpath.get(self.case.model_dump(), matrix.source)
        contents = self._matrix_split_regex(source_text, matrix.pattern)
        self._set_matrix_attr(matrix, contents)

        if isinstance(task, case_schemas.DirectPromptTask):
            coroutines = []
            for iter_str, content in enumerate(contents):
                new_task = case_schemas.DirectPromptTask.model_validate(task.model_dump())
                new_task.iteration = str(iter_str)
                new_task.matrix = None
                coroutine = self.start_task(new_task)
                coroutines.append(coroutine)
            return coroutines

        matrix_expected_input_key = [k for k, v in task.expected_input.items() if v.type == "matrix_output"][0]
        current_expected_input = task.expected_input[matrix_expected_input_key]

        coroutines = []
        for iter_str, content in enumerate(contents):
            matrix_expected_input = case_schemas.TaskInputOutputSchema(
                type="str",
                description=current_expected_input.description,
                content=content,
            )
            if isinstance(task, case_schemas.DirectPromptTask):
                new_task = case_schemas.DirectPromptTask.model_validate(task.model_dump())
            else:
                new_task = case_schemas.AgentPromptTask.model_validate(task.model_dump())
            new_task.expected_input[matrix_expected_input_key] = matrix_expected_input
            new_task.iteration = str(iter_str)
            new_task.matrix = None
            coroutine = self.start_task(new_task)
            coroutines.append(coroutine)

        return coroutines

    def _matrix_split_regex(self, source_text: str, pattern: str) -> List[str]:
        matches = list(re.finditer(pattern, source_text, re.MULTILINE))

        contents = []

        for i, match in enumerate(matches):
            # Get content between this match and next match
            start = match.start()  # Changed from end() to start() to include title
            if i + 1 < len(matches):
                end = matches[i + 1].start()
            else:
                end = len(source_text)
            content = source_text[start:end].strip()
            contents.append(content)

        return contents

    async def _run_qa_tasks(self) -> None:
        """
        Run quality assurance tasks in three sequential steps:
        1. Execute all QA validation tasks
        2. Generate a QA summary report
        3. Export the final results
        """
        # Execute QA validation tasks
        other_qa_tasks = [task for task in self.tasks_cfg.values() if "qa" in task.tags and task.name not in ("qa_task", "qa_summary")]
        qa_coroutines = []
        for task in other_qa_tasks:
            qa_coroutines.append(self.start_task(task))
        await asyncio.gather(*qa_coroutines)

        # Generate QA summary report
        summary_task = self.tasks_cfg["qa_summary"]
        task_inputs = {}
        for task in other_qa_tasks:
            if hasattr(self.case, task.name):
                task_inputs[task.name] = getattr(self.case, task.name)
        summary_task.task_inputs = task_inputs
        await self.start_task(summary_task)

        # Export final results
        self.save_and_export_case(export_all_files=True)

    async def predict_only_selected_tasks(
        self,
        input_: schemas.PostChatMessageBody,
        action: schemas.CreateOnePieceAction,
        task_names: List[str],
    ) -> schemas.OutputBody:
        """Predict only the selected tasks."""
        self.load_configs(input_.header_args, action.case)
        self.log(f"Processing case for selected tasks: {task_names}")

        self.case.documents = await self.process_documents(self.case.documents)
        self.save_and_export_case()

        tasks_cfg = self.tasks_cfg.copy()

        # Update pos of qa tasks
        for task_name in task_names:
            if task_name.startswith("qa_"):
                if task_name[3:] in tasks_cfg:
                    tasks_cfg[task_name].pos = tasks_cfg[task_name[3:]].pos

        # Execute only the specified tasks
        for task_name in task_names:
            if task_name not in self.tasks_cfg:
                self.log(f"Warning: Task '{task_name}' not found in configuration")
                continue

            task = self.tasks_cfg[task_name]
            task.overwrite = True

            await self.start_task(task)

            self.save_and_export_case(export_all_files=True)

        self._prepare_output()

        self.save_and_export_case(export_all_files=True)

        return self.case

    def _prepare_html_css(self, markdown_str: str) -> tuple[str, str]:
        """Convert markdown to HTML and prepare CSS."""
        html = markdown_to_html(markdown_str)
        css = """
            .page-break {
                page-break-after: always;
            }
            body {
                font-family: Arial, sans-serif;
                line-height: 1.6;
                margin: 40px;
            }
        """
        return html, css

    async def run_kb_task(
        self,
        task: case_schemas.Task,
        retrieve_only: bool = False,
    ) -> Union[str, Dict[str, Any]]:
        """Run a single task with the given case data using Amazon Knowledge Base."""
        self.log_task(
            task,
            f"Executing task '{task.name}' with agent '{task.agent}' Using Knowledge Base",
        )
        knowledge_base_id = get_knowledge_base_id(self.case.area)

        max_retries = 3
        for attempt in range(max_retries):
            try:
                messages = self._get_agent_prompt_messages(task)

                questions = "\n".join([msg.content for msg in messages])

                if retrieve_only:
                    kb_response = self.retrieve_data(questions, kb_id=knowledge_base_id, number_of_results=10)
                    content = kb_response  # TODO verify output
                else:
                    kb_response = self.retrieve_and_generate(questions, kb_id=knowledge_base_id, number_of_results=10)
                    content = kb_response["output"]["text"].strip()  # TODO maybe content should be the dictionary make the return type Dict[str, Any]

                if isinstance(content, str) and content.startswith("```json") and content.endswith("```"):
                    content = content.removeprefix("```json").removesuffix("```")
                    content = content.strip()

                return content

            except Exception as e:
                self.log_task(task, f"Attempt {attempt + 1} failed: {e}", how="error")
                if attempt < max_retries - 1:
                    continue
                else:
                    self.log_task(
                        task,
                        f"Failed after {max_retries} attempts. Last error: {e}",
                        how="error",
                    )
                    raise

    def retrieve_data(self, query: str, kb_id: str, number_of_results: int = 5) -> Dict[str, Any]:
        """Search the Amazon Knowledge Base for answers to the given questions."""
        bedrockClient = boto3.client("bedrock-agent-runtime", "us-east-1")

        knowledgeBaseResponse = bedrockClient.retrieve(
            retrievalQuery={"text": query},
            knowledgeBaseId=kb_id,
            retrievalConfiguration={
                "vectorSearchConfiguration": {
                    "numberOfResults": number_of_results,
                }
            },
        )

        return knowledgeBaseResponse

    def retrieve_and_generate(self, query: str, kb_id: str, number_of_results: int = 10) -> Dict[str, Any]:
        bedrock_agent_runtime = boto3.client("bedrock-agent-runtime", "us-east-1")

        return bedrock_agent_runtime.retrieve_and_generate(
            input={"text": query},
            retrieveAndGenerateConfiguration={
                "type": "KNOWLEDGE_BASE",
                "knowledgeBaseConfiguration": {
                    "knowledgeBaseId": kb_id,
                    "modelArn": "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-instant-v1",
                    "retrievalConfiguration": {
                        "vectorSearchConfiguration": {
                            "numberOfResults": number_of_results,
                        }
                    },
                },
            },
        )

    async def process_documents(
        self,
        documents: List[case_schemas.CaseDocument],
    ) -> List[case_schemas.CaseDocument]:
        documents = [self._init_doc_images(doc) for doc in documents]

        processed_docs = await summarize_documents.summarize_case_documents(
            documents=documents, case=self.case, agent=self, header_args=self.header_args
        )

        return processed_docs

    def _init_doc_images(self, doc: case_schemas.CaseDocument) -> case_schemas.CaseDocument:
        if not doc.images:
            doc.images = convert_pdf_to_images(doc.fpath)
            doc.count_pages = len(doc.images)
        return doc

    def _prepare_field_str(self, field_context: str, field_value: Optional[str]) -> str:
        if not field_value or not field_value.strip():
            return ""
        return f'''- {field_context}:\n    """\n    {field_value.strip()}\n    """\n    '''


def find_file_user_inputs_in_payload(payload: dict) -> List[FileUserInput]:
    """Find all the file user inputs in the payload."""
    file_user_inputs = []
    for value in payload.values():
        if isinstance(value, dict):
            file_user_input = check_is_file_input(value)
            if file_user_input:
                file_user_inputs.append(file_user_input)
            else:
                file_user_inputs += find_file_user_inputs_in_payload(value)
        elif isinstance(value, list):
            for item in value:
                file_user_input = check_is_file_input(item)
                if file_user_input:
                    file_user_inputs.append(file_user_input)
                elif isinstance(item, dict):
                    file_user_inputs += find_file_user_inputs_in_payload(item)
    return file_user_inputs


def check_is_file_input(my_object: dict) -> Optional[FileUserInput]:
    """Check if the object is a file input."""
    try:
        return FileUserInput.model_validate(my_object)
    except Exception:
        return None


if __name__ == "__main__":
    from lexter_copilot.agents_v2.pieces.agnostic_complaint.v12 import Agent

    # Select input mode
    input_how = "request_id"  # Options: request_id, case_id, cases_dir, sample, chat_worker
    case_name = "d3d05fb4-4fc1-4ae5-b9d0-a19055f27e13"
    task_name = "definir_termos_padrao"
    overwrite = True

    agent = Agent(overwrite=overwrite)
    self = agent
    input_, action = helper.prepare_input_and_action(agent.__full_name__, case_name, input_how, overwrite)
    # user_input = action.evidence_documents[0]
    # user_input.file.cortexId = "62394"
    # action.evidence_documents = [user_input]
    # documents = await convert_user_inputs_to_case_documents_async(action.evidence_documents)
