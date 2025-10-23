import asyncio
import json
from pathlib import Path
from typing import Callable, List, Optional, Tuple

import boto3
import httpx
from langchain_openai import ChatOpenAI

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.external_services.llm_config import get_llm_api_config, get_llm_api_config_with_ghost
from lexter_copilot.external_services.llm_load_balancer import enums
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas.base import HeaderArgs
from lexter_copilot.skills.piece_sections import prepare_metadata

RATE_LIMIT_ERROR_MSG = "ERROR: RateLimitError"
API_TIMEOUT_ERROR_MSG = "ERROR: APITimeoutError"


bedrock_runtime = boto3.client(service_name="bedrock-runtime")

# Create a global AsyncClient instance
http_client = httpx.AsyncClient(
    timeout=httpx.Timeout(
        connect=30.0,  # connection timeout - increased to handle slow connections
        read=300.0,  # read timeout - increased for longer responses
        write=60.0,  # write timeout - increased for larger payloads
        pool=300.0,  # pool timeout - increased to match read timeout
    ),
    limits=httpx.Limits(
        max_keepalive_connections=5,
        max_connections=10,
        keepalive_expiry=60.0,
    ),
    http2=True,  # Enable HTTP/2 for better performance
)


lite_llm_api_key, lite_llm_api_url = get_llm_api_config()


async def _make_ghost_request(url: str, payload: dict, api_key: str, action: str = "ghost_request", timeout: int = 120) -> None:
    """
    Faz uma chamada ghost (background) para testar a API alternativa.
    Esta função não retorna resultado e não deve afetar o fluxo principal.
    """
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

        response = await http_client.post(url, json=payload, headers=headers, timeout=timeout)

        if response.status_code == 200:
            logger.info(f"Ghost request successful for {action}")
        else:
            logger.warning(f"Ghost request failed with status {response.status_code} for {action}")

    except Exception as e:
        logger.warning(f"Ghost request error for {action}: {str(e)}")


def _make_ghost_request_sync(url: str, payload: dict, api_key: str, action: str = "ghost_request_sync", timeout: int = 120) -> None:
    """
    Faz uma chamada ghost (background) síncrona para testar a API alternativa.
    Esta função não retorna resultado e não deve afetar o fluxo principal.
    """
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }

        response = httpx.post(url, json=payload, headers=headers, timeout=timeout)

        if response.status_code == 200:
            logger.info(f"Ghost request successful for {action}")
        else:
            logger.warning(f"Ghost request failed with status {response.status_code} for {action}")

    except Exception as e:
        logger.warning(f"Ghost request error for {action}: {str(e)}")


def _prepare_base_config(params: llm_schemas.ChatParameters):
    base_api_config = llm_schemas.ApiConfigWithKey(
        endpoint_name=enums.EndpointName.LITE_LLM,
        api_type=enums.ApiType.LITE_LLM,
        api_base=lite_llm_api_url,
    )
    base_error_dict = {"success": False, "api_config": base_api_config, "model": params.deployment_name}
    return base_api_config, base_error_dict


def _handle_chat_error(e: Exception, base_error_dict: dict, action: str) -> llm_schemas.ChatResponse:
    if "rate_limit" in str(e).lower():
        chat_response = llm_schemas.ChatResponse(**base_error_dict, error_msg=RATE_LIMIT_ERROR_MSG)
        logger.warning(f"{action} - RateLimitError. Error: {str(e)}")
    elif "timeout" in str(e).lower():
        chat_response = llm_schemas.ChatResponse(**base_error_dict, error_msg=API_TIMEOUT_ERROR_MSG)
        logger.warning(f"{action} - APITimeoutError. Error: {str(e)}")
    else:
        try:
            chat_response = llm_schemas.ChatResponse(**base_error_dict, error_msg=str(e))
        except Exception as e2:
            logger.error(f"{action} - Failed to get error code. Error: {str(e2)}")
            chat_response = llm_schemas.ChatResponse(**base_error_dict, error_msg=f"ERROR: {e}")
        logger.error(f"{action} - Chat completion failed. Error: {str(e)}")
    return chat_response


def _prepare_chat_request(
    filtered_messages: List[llm_schemas.Message],
    params: llm_schemas.ChatParameters,
    base_agent: Optional[BaseAgent],
    header_args: Optional[HeaderArgs],
    action: str,
    external_id: str,
    base_metadata_dict: dict = {},
):
    """Prepares common parameters for chat requests"""
    base_api_config, base_error_dict = _prepare_base_config(params)
    metadata = prepare_metadata(action, base_agent, header_args, external_id, base_metadata_dict)

    common_params = {
        "model": params.deployment_name,
        "temperature": params.temperature,
        "response_format": params.response_format,
        "messages": [msg.model_dump() for msg in filtered_messages],
        "metadata": metadata.model_dump(exclude_none=True),
    }

    return base_api_config, base_error_dict, common_params


def try_call_load_balancer_proxy(
    filtered_messages: List[llm_schemas.Message],
    params: llm_schemas.ChatParameters,
    base_agent: Optional[BaseAgent],
    header_args: Optional[HeaderArgs] = None,
    action: str = "litellm:load_balancer_proxy",
    external_id: str = "",
    base_metadata_dict: dict = {},
) -> llm_schemas.ChatResponse:
    """Tries to call the load balancer proxy (lite llm) with ghost request support

    Args:
        filtered_messages (List[llm_schemas.Message]): A list of messages that will be passed to the model
        params (llm_schemas.ChatParameters): The parameters for the chat completion

    Returns:
        llm_schemas.ChatResponse: A chat response object
    """
    # Obter configurações principal e ghost
    main_config, ghost_config = get_llm_api_config_with_ghost()
    main_api_key, main_base_url = main_config

    base_api_config, base_error_dict, common_params = _prepare_chat_request(
        filtered_messages, params, base_agent, header_args, action, external_id, base_metadata_dict
    )

    try:
        # Fazer a chamada principal
        main_url = f"{main_base_url}chat/completions"

        # Executar ghost request em background se disponível
        if ghost_config:
            ghost_api_key, ghost_base_url = ghost_config
            ghost_url = f"{ghost_base_url}chat/completions"

            # Fazer ghost request em thread separada para não bloquear (contexto síncrono)
            import threading

            threading.Thread(target=_make_ghost_request_sync, args=(ghost_url, common_params, ghost_api_key, f"{action}_ghost"), daemon=True).start()

        # Continuar com a chamada principal
        response = _make_chat_request_custom(main_url, common_params, main_api_key)

        chat_response = llm_schemas.ChatResponse(
            success=True,
            api_config=base_api_config,
            model=params.deployment_name,
            chat_completion=response,
        )
        logger.debug("Chat completion successful")
    except Exception as e:
        chat_response = _handle_chat_error(e, base_error_dict, action)
    finally:
        return chat_response


def format_output(chat_completion: llm_schemas.ChatCompletion) -> str:
    content = chat_completion.choices[0].message.content.strip()
    for prefix in [
        "```json",
        "```html",
        "```python",
        "```yaml",
        "```xml",
        "```markdown",
        "```sql",
        "```javascript",
        "```typescript",
        "```css",
        "```",
    ]:
        if content.startswith(prefix) and content.endswith("```"):
            content = content.removeprefix(prefix).removesuffix("```")
            break
    return content.strip()


async def try_call_load_balancer_proxy_async(
    messages: List[llm_schemas.Message],
    params: llm_schemas.ChatParameters,
    base_agent: Optional[BaseAgent],
    header_args: Optional[HeaderArgs] = None,
    action: str = "litellm:load_balancer_proxy",
    external_id: str = "",
    base_metadata_dict: dict = {},
    content_validators: List[Callable[[str], Tuple[bool, Optional[str]]]] = [],
    validate_content_retries: int = 2,
) -> llm_schemas.ChatResponse:
    """Async version of try_call_load_balancer_proxy with ghost request support"""
    # Obter configurações principal e ghost
    main_config, ghost_config = get_llm_api_config_with_ghost()
    main_api_key, main_base_url = main_config

    # Preparar parâmetros para a chamada principal
    base_api_config, base_error_dict, common_params = _prepare_chat_request(
        messages, params, base_agent, header_args, action, external_id, base_metadata_dict
    )

    try:
        # Fazer a chamada principal
        main_url = f"{main_base_url}chat/completions"

        # Executar ghost request em background se disponível
        if ghost_config:
            ghost_api_key, ghost_base_url = ghost_config
            ghost_url = f"{ghost_base_url}chat/completions"

            # Fazer ghost request de forma assíncrona e não bloqueante
            asyncio.create_task(_make_ghost_request(url=ghost_url, payload=common_params, api_key=ghost_api_key, action=f"{action}_ghost"))

        # Continuar com a chamada principal
        chat_response = await _try_get_valid_response_with_http_custom_url(
            common_params=common_params,
            messages=messages,
            base_api_config=base_api_config,
            params=params,
            content_validators=content_validators,
            validate_content_retries=validate_content_retries,
            action=action,
            api_url=main_url,
            api_key=main_api_key,
        )
        return chat_response

    except Exception as e:
        return _handle_chat_error(e, base_error_dict, action)


def _make_chat_request_custom(url: str, payload: dict, api_key: str, timeout: int = 120) -> dict:
    """Helper function to make HTTP request to LLM API with custom API key"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        logger.error(f"HTTP error occurred: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Error making chat request: {str(e)}")
        raise


async def _make_chat_request_async_custom(url: str, payload: dict, api_key: str, timeout: int = 120) -> dict:
    """Helper function to make async HTTP request to LLM API with custom API key"""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    try:
        response = await http_client.post(url, json=payload, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as e:
        logger.error(f"HTTP error occurred: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Error making chat request: {str(e)}")
        raise


async def _try_get_valid_response_with_http(
    common_params: dict,
    messages: List[llm_schemas.Message],
    base_api_config: dict,
    params: llm_schemas.ChatParameters,
    content_validators: List[Callable],
    validate_content_retries: Optional[int] = None,
    action: str = "litellm:load_balancer_proxy",
) -> llm_schemas.ChatResponse:
    """Helper function to handle validation retries using HTTP requests"""
    url = f"{lite_llm_api_url}chat/completions"
    return await _try_get_valid_response_with_http_custom_url(
        common_params=common_params,
        messages=messages,
        base_api_config=base_api_config,
        params=params,
        content_validators=content_validators,
        validate_content_retries=validate_content_retries,
        action=action,
        api_url=url,
        api_key=lite_llm_api_key,
    )


async def _try_get_valid_response_with_http_custom_url(
    common_params: dict,
    messages: List[llm_schemas.Message],
    base_api_config: dict,
    params: llm_schemas.ChatParameters,
    content_validators: List[Callable],
    validate_content_retries: Optional[int] = None,
    action: str = "litellm:load_balancer_proxy",
    api_url: str = "",
    api_key: str = "",
) -> llm_schemas.ChatResponse:
    """Helper function to handle validation retries using HTTP requests with custom URL and key"""

    # If no validation needed or no retries specified, just make the call once
    if not content_validators or validate_content_retries is None:
        logger.debug(f"Making call without validation. Action: {action}")
        response_data = await _make_chat_request_async_custom(api_url, common_params, api_key)
        chat_response = llm_schemas.ChatResponse(
            success=True,
            api_config=base_api_config,
            model=params.deployment_name,
            chat_completion=response_data,
        )
        logger.debug("Chat completion successful")
        return chat_response

    if validate_content_retries < 1:
        raise ValueError("validate_content_retries must be greater than 0")

    for attempt in range(validate_content_retries):
        logger.debug(f"Making call with validation. Attempt: {attempt + 1}. Action: {action}")
        response_data = await _make_chat_request_async_custom(api_url, common_params, api_key)
        content = response_data["choices"][0]["message"]["content"]
        is_valid, error_message = _validate_content(content, content_validators)
        chat_response = llm_schemas.ChatResponse(
            success=True,
            api_config=base_api_config,
            model=params.deployment_name,
            chat_completion=response_data,
        )

        if is_valid:
            logger.debug("Chat completion successful and passed validation")
            return chat_response

        if attempt == validate_content_retries - 1:
            logger.error(f"Failed validation after {validate_content_retries} attempts. Last error: {error_message}")
            # Still return response on final attempt, but with warning in logs
            return chat_response

        logger.warning(f"{action} - Validation failed on attempt {attempt + 1}: {error_message}")
        messages.extend(
            [
                llm_schemas.Message(role="assistant", content=content),
                llm_schemas.Message(
                    role="user",
                    content=f"A resposta anterior foi inválida. Por favor, corrija este erro: `{error_message}`. Forneça uma nova resposta que resolva este erro. Não inclua textos explicativos ou comentários.",
                ),
            ]
        )
        common_params["messages"] = [msg.model_dump() for msg in messages]


def _validate_content(content: Optional[str], validators: List[Callable]) -> Tuple[bool, Optional[str]]:
    """Helper function to run content validators"""
    if not content:
        return False, "Empty content"
    for validator in validators:
        valid, error = validator(content)
        if not valid:
            return False, error
    return True, None


def list_llm_models():
    response = httpx.get(f"{lite_llm_api_url}models", headers={"Authorization": f"Bearer {lite_llm_api_key}"})
    response.raise_for_status()
    models = response.json()
    return sorted([model["id"] for model in models["data"]])


def test_bedrock_claude():
    model_id = "anthropic.claude-3-5-sonnet-20240620-v1:0"
    max_tokens = 4096
    messages = [{"role": "user", "content": [{"type": "text", "text": "Hello, how are you?"}]}]
    body = json.dumps({"anthropic_version": "bedrock-2023-05-31", "max_tokens": max_tokens, "messages": messages})

    response = bedrock_runtime.invoke_model(body=body, modelId=model_id)
    response_body = json.loads(response.get("body").read())
    return response_body["content"][0]["text"]


async def dummy_test_bedrock_try_call_load_balancer_proxy_async():
    messages = [
        llm_schemas.Message(
            role="user",
            content="Please write a detailed 5 paragraph essay about the history and impact of the industrial revolution, including specific examples and dates.",
        )
    ]
    params = llm_schemas.ChatParameters(deployment_name="claude-3-5-sonnet")
    base_agent = BaseAgent(agent_location=Path(AGENTS_BASE_DIR / "pieces" / "agnostic_complaint" / "v3"))
    header_args = None
    action = "litellm:load_balancer_proxy"
    external_id = ""
    base_api_config, base_error_dict, common_params = _prepare_chat_request(messages, params, base_agent, header_args, action, external_id, {})

    url = f"{lite_llm_api_url}chat/completions"
    response = await _make_chat_request_async_custom(url=url, payload=common_params, api_key=lite_llm_api_key)

    chat_response = llm_schemas.ChatResponse(success=True, api_config=base_api_config, model=params.deployment_name, chat_completion=response)
    return chat_response.chat_completion.choices[0].message.content


def create_chat_openai(
    model: str = "gpt-4o",
    max_tokens: int = 4096,
    temperature: float = 0.1,
    extra_body: Optional[dict] = None,
    feature_flags: Optional[List[str]] = None,
    **kwargs,
) -> ChatOpenAI:
    """Create a ChatOpenAI instance with configured API key and base URL.

    Args:
        model: The model to use (default: "gpt-4o")
        max_tokens: Maximum number of tokens to generate (default: 4096)
        temperature: Sampling temperature (default: 0.1)
        **kwargs: Additional arguments to pass to ChatOpenAI

    Returns:
        ChatOpenAI: Configured ChatOpenAI instance
    """
    return ChatOpenAI(
        openai_api_base=lite_llm_api_url,
        openai_api_key=lite_llm_api_key,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        extra_body=extra_body,
        **kwargs,
    )


if __name__ == "__main__":
    messages = [
        llm_schemas.Message(
            role="system",
            content="Você é um assistente especializado em identificar e extrair artigos e leis mencionados em textos jurídicos.\nSua tarefa é:\n- identificar os artigos mencionados na ESTRATEGIA_DO_CAPÍTULO\n- transcrever ipsis litteris de forma completa os artigos e leis identificados\nRetorne apenas o texto dos artigos, sem comentários adicionais.",
        ),
        llm_schemas.Message(
            role="user",
            content="ESTRATEGIA_DO_CAPÍTULO:\n## DO CONTEXTO REGULATÓRIO E COMPETÊNCIA\n  - Importância: 4/5\n  - Complexidade: 3/5\n  - Parágrafos: 10\n  - Principais artigos jurídicos aplicáveis: Art. 198 da Constituição Federal; Art. 7º da Lei nº 8.080/1990\n  - Documentos de suporte: N/A\n\n  **Pontos chave:**\n  - Organização do sistema de saúde conforme Art. 198 da CF\n  - Diretrizes do SUS estabelecidas no Art. 7º da Lei 8.080/1990\n  - Competências dos entes federativos na prestação de serviços de saúde\n  - Regulamentação do acesso aos serviços especializados",
        ),
    ]
    params = llm_schemas.ChatParameters(deployment_name="claude-3-5-sonnet", max_tokens=4096, timeout=120)
    response = asyncio.run(
        try_call_load_balancer_proxy_async(
            messages,
            params,
            base_agent=None,
            header_args=None,
            action="litellm:load_balancer_proxy",
            external_id="",
        )
    )
    print(response.chat_completion.choices[0].message.content)
