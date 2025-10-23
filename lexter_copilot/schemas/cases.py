import copy
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Union
from uuid import uuid4

from pydantic import BaseModel, Field, RootModel, model_validator

from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.schemas import DynamoItem, UserInput, keys


class Message(BaseModel):
    role: str
    content: str


class Agent(BaseModel):
    goal: str
    backstory: str
    role: str


class TaskInputOutputSchema(BaseModel):
    type: str
    description: str
    source: Optional[str] = None
    content: Optional[str] = None
    optional: bool = False
    filter: Optional[Dict[str, str]] = None
    fields: Optional[List[str]] = None


class MatrixItemsInList(BaseModel):
    how: Literal["items_in_list"]
    name: Optional[str] = None
    source: str
    description: Optional[str] = None


class MatrixIterateItems(BaseModel):
    how: Literal["iterate_items"]
    name: Optional[str] = None
    items: List[Dict[str, Any]]
    description: Optional[str] = None


class MatrixSplitString(BaseModel):
    how: Literal["split_string_by_regex"]
    source: str
    pattern: str
    name: Optional[str] = None
    description: Optional[str] = None


class Matrix(RootModel[Union[MatrixItemsInList, MatrixIterateItems, MatrixSplitString]]):
    pass


class BaseTask(BaseModel):
    name: str
    pos: int
    iteration: str = "0"
    tags: List[str] = []
    task_inputs: Dict[str, Any] = {}  # If passed, will override expected_input
    matrix: Optional[Matrix] = None
    params: Dict[str, Any] = {}
    fallback_params: Optional[Dict[str, Any]] = None
    validators: Optional[List[Dict[str, Any]]] = None  # List of validators to be applied to the output
    content_fixers: Optional[List[Dict[str, Any]]] = None  # List of content fixers to be applied to the output, after validation
    qa_task: Optional[str] = None  # Name of the QA task to be used to validate the output
    overwrite: bool = False  # If True, task will be run even if it has already been processed
    use_kb: bool = False  # If True, task will use the knowledge base

    model_config = {"extra": "allow"}


class AgentPromptTask(BaseTask):
    type: Literal["agent_prompt"] = "agent_prompt"
    agent: str
    description: str
    expected_output: str
    output_example: Optional[str] = None
    expected_input: Dict[str, TaskInputOutputSchema] = {}


class CustomInput(BaseModel):
    source: str
    fields: List[str]
    add_triple_backticks: bool = False
    # filter_doc_ids_source: Se fornecido, vai procurar por todos os document_ids na string nesse location e ira filtrar os valores de acordo
    filter_doc_ids_source: Optional[str] = None
    # filter_doc_types: Se fornecido, vai filtrar apenas os documentos com os tipos fornecidos
    filter_doc_types: Optional[List[str]] = None


class DirectPromptTask(BaseTask):
    type: Literal["direct_prompt"]
    complete_prompt: List[Message]
    custom_inputs: Dict[str, CustomInput] = {}


Task = Union[AgentPromptTask, DirectPromptTask]


class CaseDocumentDB(DynamoItem):
    """CaseDocument model for database storage, excluding file paths and runtime data"""

    document_id: str = Field(default_factory=lambda: f"DDD_{uuid4().hex[:12]}")
    name: str = Field(..., max_length=500)
    location: Optional[str] = Field(None, max_length=2000)  # S3 paths can be long
    text_location: Optional[str] = Field(None, max_length=2000)
    images_location: Optional[str] = Field(None, max_length=2000)
    cortex_document_id: Optional[str] = Field(None, max_length=100)
    count_pages: Optional[int] = None

    context: Optional[str] = Field(None, max_length=10000)  # Allow larger context
    document_type: Optional[str] = Field(None, max_length=1000)
    summary: Optional[str] = Field(None, max_length=10000)  # Allow detailed summaries
    detailed_description: Optional[str] = Field(None, max_length=100000)  # Allow very detailed descriptions
    case_related_description: Optional[str] = Field(None, max_length=10000)
    tags: List[str] = []  # Individual tags should be reasonably short
    metadata: Dict[str, Any] = {}  # DynamoDB has a 400KB item size limit
    case_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    user_id: str
    doc_type: str

    @model_validator(mode="after")
    def validate_document_fields(self) -> "CaseDocumentDB":
        # Store original document ID in metadata
        if self.document_id:
            if not hasattr(self, "metadata"):
                self.metadata = {}
            self.metadata["original_document_id"] = copy.deepcopy(self.document_id)

            # Validate and transform document_id format
            if not self.document_id.startswith("DDD_"):
                self.document_id = f"DDD_{self.document_id[:12]}"

        # Set DynamoDB keys
        if isinstance(self.timestamp, str):
            self.timestamp = datetime.fromisoformat(self.timestamp)

        case_doc_keys = keys.case_document(self.case_id, self.document_id, self.timestamp, self.user_id, self.doc_type)
        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, case_doc_keys[k])

        return self

    model_config = {"extra": "allow"}

    class DocumentFieldLengths:
        """Maximum lengths for CaseDocument fields"""

        NAME = 500
        LOCATION = 2000
        TEXT_LOCATION = 2000
        IMAGES_LOCATION = 2000
        CORTEX_DOCUMENT_ID = 100
        CONTEXT = 10000
        DOCUMENT_TYPE = 1000
        SUMMARY = 10000
        DETAILED_DESCRIPTION = 100000
        CASE_RELATED_DESCRIPTION = 10000


class CaseDocument(CaseDocumentDB):
    """Extended CaseDocument model including runtime data like file paths and images"""

    text_location_get_url: Optional[str] = None
    location_get_url: Optional[str] = None
    images_get_url: Optional[str] = None

    ocr_path: Optional[Path] = None
    ocr_text: Optional[str] = None
    fpath: Optional[Path] = None
    images: Optional[list] = Field(None, exclude=True)


class TaskExecution(DynamoItem):
    execution_id: str = Field(default_factory=lambda: str(uuid4()))
    exec_name: str
    task_name: str
    started_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    status: str = "running"  # running, completed, failed
    iteration: Optional[str] = None
    task_result: Optional[str] = None
    error: Optional[str] = None
    case_id: str
    timestamp: datetime = Field(default_factory=datetime.now)
    user_id: str
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "TaskExecution":
        """Sets the pk and sk fields if they are not set."""
        case_id = self.case_id
        timestamp = self.timestamp
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
            self.timestamp = timestamp
        user_id = self.user_id
        exec_name = self.exec_name

        if case_id and user_id and exec_name:
            task_exec_keys = keys.task_execution(case_id, exec_name, timestamp, user_id)
            for k in [PK, SK, GSI1_PK, GSI1_SK]:
                if not hasattr(self, k) or getattr(self, k) is None:
                    setattr(self, k, task_exec_keys[k])
        return self


class CaseDB(DynamoItem):
    """Case model for database storage, excluding runtime data"""

    id: str = Field(default_factory=lambda: f"{int(datetime.now().timestamp())}_{uuid4().hex[:22]}")
    user_id: str
    timestamp: datetime = Field(default_factory=datetime.now)

    location: Optional[str] = None

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "CaseDB":
        """Sets the pk and sk fields if they are not set."""
        case_keys = keys.case(self.id, self.user_id, self.timestamp)
        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            if not hasattr(self, k) or getattr(self, k) is None:
                setattr(self, k, case_keys[k])
        return self


class Case(CaseDB):
    """Extended Case model including runtime data"""

    client: str
    area: str
    legal_piece_micro_type: str
    legal_piece_macro_type: str
    case_breakdown: Optional[UserInput] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    documents: List[CaseDocument] = []
    task_executions: Dict[str, TaskExecution] = Field(default_factory=dict)

    original_case_segments: Optional[List[Dict[str, Any]]] = None
    style_guide: Optional[Dict[str, Any]] = None
    merits_order: Optional[Dict[str, Any]] = None
    merits_strategy_example: Optional[Dict[str, Any]] = None
    conectivos: Optional[Dict[str, Any]] = None
    conectivos_custom: Optional[Dict[str, Any]] = None
    conectivos_por_tipo_paragrafo: Optional[Dict[str, Any]] = None
    tipos_de_paragrafo: Optional[Dict[str, Any]] = None
    vade_mecum: Optional[Dict[str, Any]] = None
