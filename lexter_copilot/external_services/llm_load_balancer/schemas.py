from typing import Any, Dict, List, Literal, Optional, Union

from openai.types.chat import ChatCompletionMessage
from openai.types.completion_usage import CompletionUsage
from pydantic import AnyUrl, BaseModel, Field, SecretStr, model_validator

from lexter_copilot.external_services.lexter_nlp_light.utils import get_uuid_str
from lexter_copilot.external_services.llm_load_balancer import enums


class ApiConfig(BaseModel):
    endpoint_name: Union[enums.EndpointName, str]
    api_type: enums.ApiType
    api_base: str
    api_version: Optional[str] = None


class ApiConfigWithKey(ApiConfig):
    api_key_secret_arn: Optional[str] = None
    api_key: Optional[SecretStr] = None


# Function
class Property(BaseModel):
    type: str
    description: str

    model_config = {"extra": "allow"}


class FunctionParameters(BaseModel):
    type: str
    properties: Dict[str, Property]
    required: List[str]


class Function(BaseModel):
    name: str
    description: str
    parameters: FunctionParameters


class ContentPartTxt(BaseModel):
    type: str = "text"
    text: str


class ImageURL(BaseModel):
    detail: Literal["auto", "low", "high"]
    url: str  # Either a URL of the image or the base64 encoded image data


class ContentPartImg(BaseModel):
    type: str = "image_url"
    image_url: ImageURL


ContentPart = Union[ContentPartTxt, ContentPartImg]


class Message(BaseModel):
    role: str = Field(..., pattern="system|user|assistant|developer")
    content: Union[str, List[ContentPart], None]


class SysMsg(Message):
    role: str = "system"


class UsrMsg(Message):
    role: str = "user"


class AstMsg(Message):
    role: str = "assistant"


class DevMsg(Message):
    role: str = "developer"


Msg = Union[Message, SysMsg, UsrMsg, AstMsg, DevMsg]


class ChatParameters(BaseModel):
    temperature: Optional[float] = None
    max_tokens: Optional[int] = Field(default=None, alias="maxResponseLength")
    top_p: Optional[float] = Field(default=None, alias="topProbablities")
    stop: Optional[str] = Field(default=None, alias="stopSequences")
    frequency_penalty: Optional[float] = Field(default=None, alias="frequencyPenalty")
    presence_penalty: Optional[float] = Field(default=None, alias="presencePenalty")
    functions: Optional[List[Function]] = None
    function_call: Optional[str] = None
    timeout: Optional[float] = None
    response_format: Optional[dict] = None

    deployment_name: str = Field(..., alias="deploymentName")
    past_messages_to_include: Optional[int] = Field(default=None, alias="pastMessagesToInclude")
    dynamic_max_tokens: Optional[bool] = True

    model_config = {"populate_by_name": True}


# TODO: Remove duplicate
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


class Input(BaseModel):
    external_id: str = Field(default_factory=get_uuid_str)
    session_id: Optional[str] = None
    company_id: Optional[str] = None
    user_id: Optional[str] = None
    action: Optional[str] = None
    request_id: Optional[str] = None

    callback_url: Optional[AnyUrl] = None
    error_callback_url: Optional[AnyUrl] = None

    use_proxy: Optional[bool] = True  # TODO remove this, all requests should use proxy
    metadata: Optional[LiteLLMMetadata] = None

    process_type: Optional[enums.ProcessType] = enums.ProcessType.COMPLETION
    messages_list: Optional[List[List[Msg]]] = None
    messages_list_location: Optional[str] = None
    messages_list_signed_url_location: Optional[str] = None
    chat_parameters: ChatParameters
    audio_url_list: Optional[List[str]] = None


class Choice(BaseModel):
    finish_reason: Optional[Literal["stop", "length", "tool_calls", "content_filter", "function_call"]] = None
    index: int
    message: ChatCompletionMessage


class ChatCompletion(BaseModel):
    id: str
    choices: List[Choice]
    created: int
    model: str
    object: Literal["chat.completion"]
    system_fingerprint: Optional[str] = None
    usage: Optional[CompletionUsage] = None


class ChatResponse(BaseModel):
    success: bool
    api_config: ApiConfig
    model: str
    chat_completion: Optional[ChatCompletion] = None  # Response from OpenAI
    error_msg: Optional[str] = None
    calculated_input_tokens: Optional[int] = None


class CompletionOutput(BaseModel):
    success: bool
    error_msg: Optional[str] = None
    data: Optional[List[ChatCompletion]] = None
    responses: Optional[List[ChatResponse]] = None
