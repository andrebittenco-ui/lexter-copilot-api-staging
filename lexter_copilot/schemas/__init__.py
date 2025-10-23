from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, model_validator

from lexter_copilot import enums
from lexter_copilot.constants import GSI1_PK, GSI1_SK, PK, SK
from lexter_copilot.external_services import feature_flags
from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.schemas import keys
from lexter_copilot.schemas.base import DynamoDBResponse, DynamoItem, HeaderArgs


class File(BaseModel):
    id: str = Field(default_factory=get_uuid_str)
    documentId: Optional[str] = None  # Documents Pipeline document ID
    cortexId: Optional[str] = None  # Cortex document ID
    url: Optional[str] = None  # URL do S3
    name: Optional[str] = None  # Nome do documento original

    @model_validator(mode="after")
    def _check_ids(self) -> "File":
        if not self.documentId and not self.cortexId:
            raise ValueError("Either documentId or cortexId must be set")
        return self


class UserInput(BaseModel):
    source: enums.SourceType
    file: Optional[File] = None
    text: Optional[str] = None


class TextUserInput(BaseModel):
    source: Literal[enums.SourceType.TEXT] = enums.SourceType.TEXT
    text: str = Field(...)


class FileUserInput(BaseModel):
    source: Literal[enums.SourceType.FILE] = enums.SourceType.FILE
    file: File = Field(...)


class LineResume(BaseModel):
    type: enums.StyleTypeSummaryPetition
    text: Optional[str] = None
    listId: Optional[str] = None


class LineContestation(BaseModel):
    type: enums.StyleTypeContestation
    text: Optional[str] = None
    listId: Optional[str] = None


class LineInitialPetition(BaseModel):
    type: enums.StyleTypeInitialPetition
    text: Optional[str] = None
    listId: Optional[str] = None


class LineMarkdown(BaseModel):
    type: enums.StyleType
    text: Optional[str] = None
    listId: Optional[str] = None
    document_id: Optional[str] = None
    location: Optional[str] = None
    tabName: Optional[str] = None


Line = Union[LineResume, LineContestation, LineInitialPetition, LineMarkdown]


class Style(BaseModel):
    type: str
    alignment: enums.Alignment
    font_size: int
    font_name: str
    bold: Optional[bool] = None
    underline: Optional[bool] = None
    uppercase: Optional[bool] = None
    lines_after: Optional[int] = None
    outlineNumbered: Optional[bool] = None
    padding_left: Optional[int] = None
    line_height: Optional[float] = None


# TODO: Use BaseAction as a base class for all actions
class BaseAction(BaseModel):
    id: enums.Action
    client_version: str = "stable"  # stable, beta, alpha, etc


class ReplaceEntireDocumentActionBase(BaseAction):
    id: Literal[enums.Action.REPLACE_ENTIRE_DOCUMENT] = enums.Action.REPLACE_ENTIRE_DOCUMENT


class ReplaceEntireDocumentActionText(ReplaceEntireDocumentActionBase):
    type: Literal["TEXT"] = "TEXT"
    text: str


class ReplaceEntireDocumentActionFormatted(ReplaceEntireDocumentActionBase):
    type: Literal["FORMATTED"] = "FORMATTED"
    lines: Union[List[LineInitialPetition], List[LineContestation], List[LineMarkdown]]
    stylesMap: Dict[str, Style]
    html_str: Optional[str] = None


class ReplaceSelectionActionBase(BaseAction):
    id: Literal[enums.Action.REPLACE_SELECTION] = enums.Action.REPLACE_SELECTION


class ReplaceSelectionActionText(ReplaceSelectionActionBase):
    type: Literal["TEXT"] = "TEXT"
    text: str


class DownloadAssistantAnswerActionBase(BaseAction):
    id: Literal[enums.Action.DOWNLOAD_ASSISTANT_ANSWER] = enums.Action.DOWNLOAD_ASSISTANT_ANSWER
    type: Literal["FORMATTED"] = "FORMATTED"
    lines: Union[List[LineResume], List[LineMarkdown]]
    stylesMap: Dict[str, Style]


class ReplaceSelectionActionFormatted(ReplaceSelectionActionBase):
    type: Literal["FORMATTED"] = "FORMATTED"
    lines: Union[List[LineInitialPetition], List[LineContestation]]
    stylesMap: Dict[str, Style]


class StartInitialPetitionAction(BaseAction):
    id: Literal[enums.Action.START_INITIAL_PETITION_FLOW] = enums.Action.START_INITIAL_PETITION_FLOW


class CreateOnePieceAction(BaseAction):
    id: Literal[enums.Action.CREATE_ONE_PIECE] = enums.Action.CREATE_ONE_PIECE
    client: str  # Nome do cliente
    legal_piece_macro_type: str  # Tipo macro da peça legal (peca_inaugural|resposta|recurso)
    area: str  # Área do direito (civel|trabalhista|previdenciario|tributario|criminal|outros)
    legal_piece_micro_type: str  # Tipo micro da peça legal (inicial|contestcao|replica|apelacao|recurso_ordinaio|outros)
    decision_type: Optional[str] = None  # Tipo de decisão (específico para recurso) (decisoes_terminativas|decisoes_interlocutoria)
    case_breakdown: Optional[UserInput] = None  # Detalhamento do caso, pode ser texto do documento aberto, arquivo ou input de texto
    reference_piece: Optional[FileUserInput] = None  # Peça de referência, como sentença para apelação ou uma petição inicial para contestação
    theses: Optional[str] = None  # Campos opcionais que vão vir na nova versão de agnosticas.
    evidence_text: Optional[str] = None
    requests: Optional[str] = None
    timeliness_text: Optional[str] = None  # Tempestividade, capítulo de apelação
    preliminary_objections: Optional[str] = None  # Preliminares de contestacão
    evidence_documents: Optional[List[FileUserInput]] = None  # Documentos de evidência

    model_config = {"extra": "allow"}


class CreateInitialPetitionAction(BaseAction):
    id: Literal[enums.Action.CREATE_INITIAL_PETITION] = enums.Action.CREATE_INITIAL_PETITION
    case: UserInput


class StartLaborComplaintAction(BaseAction):
    id: Literal[enums.Action.START_LABOR_COMPlAINT_FLOW] = enums.Action.START_LABOR_COMPlAINT_FLOW


class CreateLaborComplaintAction(BaseAction):
    id: Literal[enums.Action.CREATE_LABOR_COMPLAINT] = enums.Action.CREATE_LABOR_COMPLAINT
    case: UserInput
    client: Optional[str] = None
    theses: Optional[str] = None  # Campos opcionais que vão vir na nova versão de agnosticas.
    evidence_text: Optional[str] = None
    requests: Optional[str] = None


class StartCreateContestationAction(BaseAction):
    id: Literal[enums.Action.START_CREATE_CONTESTATION] = enums.Action.START_CREATE_CONTESTATION


class CreateContestationAction(BaseAction):
    id: Literal[enums.Action.CREATE_CONTESTATION] = enums.Action.CREATE_CONTESTATION
    defendant: Optional[UserInput] = None
    initialPetition: FileUserInput
    userFacts: Optional[UserInput] = None


class StartCreateReplicationAction(BaseAction):
    id: Literal[enums.Action.START_REPLICATION_CONTESTATION] = enums.Action.START_REPLICATION_CONTESTATION


class CreateReplicationAction(BaseAction):
    id: Literal[enums.Action.CREATE_REPLICATION] = enums.Action.CREATE_REPLICATION
    author: Optional[UserInput] = None
    contestation: FileUserInput
    userFacts: Optional[UserInput] = None


class StartAppealFlowAction(BaseAction):
    id: Literal[enums.Action.START_APPEAL_FLOW] = enums.Action.START_APPEAL_FLOW


class CreateAppealAction(BaseAction):
    id: Literal[enums.Action.CREATE_APPEAL] = enums.Action.CREATE_APPEAL
    appellant: Optional[UserInput] = None
    sentence: FileUserInput


class StartSearchJurisprudenceAction(BaseAction):
    id: Literal[enums.Action.START_SEARCH_JURISPRUDENCE] = enums.Action.START_SEARCH_JURISPRUDENCE


class CreateLaborContestationAction(BaseAction):
    id: Literal[enums.Action.CREATE_LABOR_CONTESTATION] = enums.Action.CREATE_LABOR_CONTESTATION
    defendant: Optional[UserInput] = None
    laborComplaint: FileUserInput
    userFacts: Optional[UserInput] = None


class StartCreateLaborContestationAction(BaseAction):
    id: Literal[enums.Action.START_LABOR_CONTESTATION_FLOW] = enums.Action.START_LABOR_CONTESTATION_FLOW


class StartOrdinaryAppealFlowAction(BaseAction):
    id: Literal[enums.Action.START_ORDINARY_APPEAL_FLOW] = enums.Action.START_ORDINARY_APPEAL_FLOW


class CreateOrdinaryAppealAction(BaseAction):
    id: Literal[enums.Action.CREATE_ORDINARY_APPEAL] = enums.Action.CREATE_ORDINARY_APPEAL
    appellant: Optional[UserInput] = None
    sentence: FileUserInput


class SendFAQAction(BaseAction):
    id: Literal[enums.Action.SEND_FAQ] = enums.Action.SEND_FAQ


class StartNewDocumentFlow(BaseAction):
    id: Literal[enums.Action.START_NEW_DOCUMENT_FLOW] = enums.Action.START_NEW_DOCUMENT_FLOW


class StartLaborPlaintiffReplyFlowAction(BaseAction):
    id: Literal[enums.Action.START_LABOR_PLAINTIFF_REPLY_FLOW] = enums.Action.START_LABOR_PLAINTIFF_REPLY_FLOW


class CreateLaborPlaintiffReplyAction(BaseAction):
    id: Literal[enums.Action.CREATE_LABOR_PLAINTIFF_REPLY] = enums.Action.CREATE_LABOR_PLAINTIFF_REPLY
    plaintiff: Optional[UserInput] = None
    contestation: FileUserInput
    userFacts: Optional[UserInput] = None


class CreateNoticeAction(BaseAction):
    id: Literal[enums.Action.CREATE_NOTICE_ACTION] = enums.Action.CREATE_NOTICE_ACTION
    client: str  # Nome do cliente
    case_breakdown: str  # Detalhamento do caso
    reference_piece: Optional[FileUserInput] = None  # Peça de referência, como sentença para apelação ou uma petição inicial para contestação


class CreateContractsAction(BaseAction):
    id: Literal[enums.Action.CREATE_CONTRACTS_ACTION] = enums.Action.CREATE_CONTRACTS_ACTION
    party_1: str  # Nome da parte 1
    party_2: str  # Nome da parte 2
    case_breakdown: str  # Detalhamento do caso, pode ser texto do documento aberto, arquivo ou input de texto
    contract_micro_type: str  # Tipo do contrato, como contrato de aluguel


class CreateEvidenceAndRequiredDocumentAction(BaseAction):
    id: Literal[enums.Action.CREATE_EVIDENCE_AND_REQUIRED_DOCUMENT] = enums.Action.CREATE_EVIDENCE_AND_REQUIRED_DOCUMENT
    client: str  # Nome do cliente
    legal_piece_macro_type: Optional[str] = None  # Tipo macro da peça legal (peca_inaugural|resposta|recurso)
    area: str  # Área do direito (civel|trabalhista|previdenciario|tributario|criminal|outros)
    legal_piece_micro_type: str  # Tipo micro da peça legal (inicial|contestcao|replica|apelacao|recurso_ordinaio|outros)
    decision_type: Optional[str] = None  # Tipo de decisão (específico para recurso) (decisoes_terminativas|decisoes_interlocutoria)
    case_breakdown: Optional[UserInput] = None  # Detalhamento do caso, pode ser texto do documento aberto, arquivo ou input de texto
    reference_piece: Optional[FileUserInput] = None  # Peça de referência, como sentença para apelação ou uma petição inicial para contestação


class CreateInterviewScriptAction(BaseAction):
    id: Literal[enums.Action.CREATE_INTERVIEW_SCRIPT_ACTION] = enums.Action.CREATE_INTERVIEW_SCRIPT_ACTION
    client: str  # Nome do cliente
    case_breakdown: Optional[UserInput] = None  # Resumo da Conversa realizada com o cliente


SERVER_ACTIONS = Union[
    CreateOnePieceAction,
    CreateInitialPetitionAction,
    CreateReplicationAction,
    CreateContestationAction,
    CreateAppealAction,
    CreateLaborComplaintAction,
    CreateLaborContestationAction,
    CreateOrdinaryAppealAction,
    CreateLaborPlaintiffReplyAction,
    CreateNoticeAction,
    CreateContractsAction,
    CreateEvidenceAndRequiredDocumentAction,
    CreateInterviewScriptAction,
]
RESPONSE_ACTIONS = Union[
    ReplaceEntireDocumentActionText,
    ReplaceEntireDocumentActionFormatted,
    ReplaceSelectionActionText,
    ReplaceSelectionActionFormatted,
    StartAppealFlowAction,
    StartInitialPetitionAction,
    StartSearchJurisprudenceAction,
    StartCreateContestationAction,
    DownloadAssistantAnswerActionBase,
    StartCreateReplicationAction,
    StartLaborComplaintAction,
    StartCreateLaborContestationAction,
    StartOrdinaryAppealFlowAction,
    StartLaborPlaintiffReplyFlowAction,
    SendFAQAction,
    StartNewDocumentFlow,
]
ACTIONS = Union[SERVER_ACTIONS, RESPONSE_ACTIONS]


class Session(DynamoItem):
    id: str = Field(default_factory=get_uuid_str)
    date: datetime = Field(default_factory=datetime.now)  # ISO XXXX
    company_id: str
    user_id: str

    message_ids: List[str]

    @model_validator(mode="after")
    def _set_pk_sk_fields(self) -> "Session":
        """This is a validator that sets the pk and sk fields if they are not set."""
        session_keys = keys.session(self.id, self.user_id, self.date)
        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            setattr(self, k, getattr(self, k, None) or session_keys[k])
        return self


class GetSessionsRaw(DynamoDBResponse):
    """Response model for get_sessions_raw() function that returns raw dictionary items."""

    Items: List[Dict[str, Any]]


class GetSessions(DynamoDBResponse):
    """Response model for get_sessions() function that returns Session model objects."""

    Items: List[Session]


class Message(DynamoItem):
    id: str = Field(default_factory=get_uuid_str)
    session_id: str = "undefined"
    author: str = "Lexter.ai"  # 'Lexter.ai' or string
    date: datetime = Field(default_factory=datetime.now)  # ISO XXXX
    text: Union[str, dict]
    context: Optional[str] = None  # Texto grifado atualmente
    files: Optional[List[File]] = None
    actions: List[ACTIONS] = []

    @model_validator(mode="after")
    def set_pk_sk_fields(self) -> "Message":
        """This is a validator that sets the pk and sk fields if they are not set."""
        msg_keys = keys.msg(self.id, self.session_id, self.date)
        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            setattr(self, k, getattr(self, k, None) or msg_keys[k])
        return self

    def set_session_id(self, session_id: str):
        self.session_id = session_id
        msg_keys = keys.msg(self.id, session_id, self.date)
        for k in [PK, SK, GSI1_PK, GSI1_SK]:
            setattr(self, k, msg_keys[k])


class GetMessagesRaw(DynamoDBResponse):
    """Response model for get_messages_raw() function that returns raw dictionary items."""

    Items: List[Dict[str, Any]]


class GetMessages(DynamoDBResponse):
    """Response model for get_messages() function that returns Message model objects."""

    Items: List[Message]


class Intent(BaseModel):
    id: str
    name: str
    description: str
    default_response: Optional[str] = None
    actions: List[RESPONSE_ACTIONS] = []


class IntentClfOutput(BaseModel):
    intents_str: List[str]
    intents: List[Intent]
    message: Optional[Message] = None


class InitialPetitionOutput(BaseModel):
    message: str


class CheckFilesOutputBody(BaseModel):
    status: enums.FilesStatus
    files_content_location: str = ""


class PostChatMessageBody(BaseModel):  # User Input
    id_: str = Field(default_factory=get_uuid_str)
    messages: List[Message]
    content: str  # Conteúdo do documento na integra
    callbackUrl: Optional[str] = None  # URL para callback
    output_check_files: Optional[CheckFilesOutputBody] = None
    header_args: HeaderArgs = HeaderArgs.model_validate({})
    feature_flags: List[str] = Field(default_factory=list)
    initial_wait_seconds: Optional[int] = None  # Custom wait time before step function starts processing

    def __init__(self, **data):
        super().__init__(**data)
        if self.header_args:
            user_phone_number = self.header_args.session_id
            self.feature_flags = feature_flags.load_feature_flags(
                self.feature_flags,
                self.header_args.user_id,
                self.header_args.company_id,
                user_phone_number,
            )


class PostChatMessageResp(BaseModel):
    execution_id: str
    status: str = "ACCEPTED"
    executionArn: Optional[str] = None
    error: Optional[str] = None


class DelStopExecutionResp(BaseModel):
    status: str = "ACCEPTED"
    error: Optional[str] = None


class OutputBody(BaseModel):
    success: bool = True
    billable: bool = True
    messages: Optional[List[Message]] = None
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None  # restrict to string values to not break events


class StrategyOut(BaseModel):
    success: bool
    strategy_str: Optional[str] = None
    strategy: Optional[dict] = None
    error: Optional[str] = None


class GroundingOutput(BaseModel):
    output_text: str


class LocationToPresignedUrlInput(BaseModel):
    location: str


class LocationToPresignedUrlOutput(BaseModel):
    status: str  # "SUCCESS" or "FAILURE"
    presigned_url: Optional[str] = None
    error_message: Optional[str] = None  # Present only if status is "FAILURE" (e.g., "Invalid bucket name")


class LiteLLMMetadata(BaseModel):
    tags: Optional[List[str]] = None
    trace_id: str = Field(default_factory=get_uuid_str)
    trace_name: Optional[str] = None
    trace_user_id: Optional[str] = None
    session_id: Optional[str] = None
    generation_name: Optional[str] = None
    generation_id: Optional[str] = None
    parent_observation_id: Optional[str] = None
    version: Optional[str] = None
    trace_metadata: Optional[Dict[str, Any]] = None

    @model_validator(mode="before")
    @classmethod
    def update_metadata_with_tags(cls, values):
        if "tags" in values and ("metadata" not in values or not values["metadata"]):
            values["metadata"] = {"tags": values["tags"]}
        return values

    model_config = {"extra": "allow"}
