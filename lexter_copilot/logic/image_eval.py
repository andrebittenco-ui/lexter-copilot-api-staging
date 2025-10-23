import base64
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests

from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.external_services.clients import documents_pipeline_client
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.schemas import LiteLLMMetadata
from lexter_copilot.schemas.base import HeaderArgs

# PROMPT CONSTANTS
DESCRIPTION_PROMPT = """
    Você está analisando uma imagem enviada por um cliente de um advogado.
    Essa imagem poderá ou não ser usada como uma prova em um caso judicial.
    Por favor, forneça uma descrição detalhada do conteúdo da imagem, incluindo todos os detalhes relevantes.

    IMPORTANTE: Não omita nenhum detalhe factual que possa ser relevante para o caso.
    IMPORTANTE: ESCREVA EM PORTUGUÊS.

    Formate sua resposta assim: ```
    DESCRIPTION
    [Descrição da imagem]
    ---
    ```
"""

QUALITY_AUDIT_PROMPT = """
    Você está realizando uma auditoria rigorosa da qualidade de imagens de documentos enviadas por clientes para abertura de processos. Siga estritamente os critérios abaixo e retorne exatamente o JSON no formato especificado.

    Regras gerais:
    - A imagem deve estar nítida, totalmente esticada (sem qualquer dobra, amassado ou curvatura) e sem objetos ou sombras cobrindo o elemento principal do documento.
    - Analise minuciosamente a qualidade de iluminação, legibilidade dos dados e integridade do documento.
    - Analise as arestas do documento, a mesma deve estar linear e sem dobras, amassados ou curvaturas.

    JSON de saída:
    {
    "Quality_object": <1-5>, // Avalie se há objetos ou sombras cobrindo o elemento principal (5 = livre, 1 = muito coberto)
    "Describe_object": "<Descreva o que está tapando ou informe 'Nada'>",
    "Quality_light": <1-5>, // Avalie a iluminação (5 = ótima, 1 = muito ruim)
    "Describe_light": "<Dê sugestões específicas de como melhorar a iluminação, se necessário.>",
    "Quality_readability": <1-5>, // Avalie a legibilidade considerando possíveis dobras ou áreas borradas nos pontos chave (5 = totalmente legível e esticado)
    "Describe_readability": "<Descreva as regiões dobradas, borradas ou ilegíveis nos pontos chave, ou informe 'Tudo legível e esticado'>",
    "Document_type": "<Tipo do documento analisado>",
    "is_valid": <true/false>, // Indique se o documento atende aos critérios de qualidade, lembrando que a imagem será apresentada em um processo judicial, então a mesma deve estar em perfeitas condições.
    "user_instructions": "<Instruções adicionais do usuário garantir que a imagem seja aceitável, se houver>"
    }

    Elementos principais a serem avaliados em cada tipo de documento:
    - Comprovante de residência: Nome e endereço no topo do documento.
    - RG: Nome e dados pessoais.
    - CPF: Código do CPF e informações pessoais.
    - Laudos médicos: Informações médicas, CID e dados pessoais.
    - Recibos: Valores e dados pessoais.
    - Carteira de trabalho: Informações pessoais.
    - Outros documentos: Dados pessoais.

    Importante:
    Se algum ponto chave estiver coberto, dobrado ou ilegível, detalhe no campo correspondente.
"""


def evaluate_document_quality(document_id: str, header_args: HeaderArgs) -> dict:
    """
    Evaluate the quality of a document image using OpenAI.
    Returns a dict or None if failed.
    """
    doc_info = documents_pipeline_client.get_document(document_id, add_location_get_url=True)
    if not doc_info:
        logger.error(f"No doc_info found for document_id={document_id}")
        raise Exception(f"No doc_info found for document_id={document_id}")
    image_url = doc_info.get("location_get_url")
    if not image_url:
        logger.error(f"No image URL found for document_id={document_id}")
        raise Exception(f"No image URL found for document_id={document_id}")
    messages = create_messages(image_url=image_url, PROMPT=QUALITY_AUDIT_PROMPT)
    logger.info("Quality of an image...")
    try:
        llm_output = try_call_load_balancer_proxy(
            filtered_messages=messages,
            base_agent=None,
            params=llm_schemas.ChatParameters.model_validate(
                {
                    "deployment_name": "gpt-4.1",
                    "temperature": 0,
                    "timeout": 120,
                }
            ),
            header_args=header_args,
        )
    except Exception as e:
        logger.error(f"LLM call failed: {e}")
        raise e
    response = process_output(llm_output)
    if not response:
        raise Exception("No response from LLM")
    if response.startswith("```json"):
        response = response.replace("```json", "").replace("```", "")
    try:
        response_dict = json.loads(response)
    except Exception as e:
        logger.error(f"Failed to parse LLM JSON output: {e}. Output: {response}")
        raise e
    return response_dict


def create_messages(image_url: str, PROMPT: str) -> List[llm_schemas.Message]:
    """
    Create LLM messages for image analysis, downloading the image and encoding as base64.
    Raises Exception if image cannot be downloaded after retries.
    """
    system_message = llm_schemas.Message(role="system", content=PROMPT)
    image_content = None
    for i in range(3):
        try:
            image_content = requests.get(image_url, stream=True, timeout=10).content
            break
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error downloading image file: {e}\nRetrying...")
    if image_content is None:
        logger.error("Failed to download image file after multiple attempts.")
        raise Exception("Failed to download image file after multiple attempts.")
    image_data = base64.b64encode(image_content).decode("utf-8")
    image_content_message = [
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{image_data}", "detail": "high"},
        }
    ]
    human_message = llm_schemas.Message(
        role="user",
        content=image_content_message,
    )
    return [system_message, human_message]


def process_output(llm_output: llm_schemas.ChatResponse) -> Optional[str]:
    """
    Process the output from the chat completion object.
    Returns the content of the chat completion message or None if not found.
    """
    assert llm_output.chat_completion is not None
    try:
        message_content = llm_output.chat_completion.choices[0].message.content
        return message_content
    except (IndexError, KeyError, AttributeError) as e:
        logger.error(f"Failed to process chat completion output: {e}. Output: {llm_output}")
        return None


# TODO: Move prepare_extra_body to a shared utility module, as it is used in other agents


def prepare_extra_body(
    base_agent: BaseAgent,
    current_agent_name: str,
    header_args: Optional[HeaderArgs] = None,
) -> Dict[str, Any]:
    """Prepare metadata for the agent to store in the observability system."""
    agent_name_version = base_agent.__name__ + "-" + base_agent.__version__
    metadata_dict = {"tags": cfg.langfuse.tags.copy()}
    metadata_dict["tags"] += [agent_name_version, f"agent:{base_agent.__name__}", f"version:{base_agent.__version__}"]
    metadata_dict["trace_name"] = agent_name_version
    metadata_dict["generation_name"] = f"{current_agent_name}"
    metadata_dict["generation_id"] = f"{datetime.now().strftime('%Y-%m-%d-%H-%M-%S.%f')} - {current_agent_name}"
    if header_args:
        metadata_dict["trace_user_id"] = header_args.user_id if header_args.user_id else "user_id_not_found"
        if header_args.request_id:
            metadata_dict["trace_id"] = f"{header_args.request_id}"
        if header_args.session_id:
            metadata_dict["session_id"] = f"{header_args.session_id}-{header_args.company_id}-{header_args.ticket_id}"
        metadata_dict["trace_metadata"] = {"subagent_name": current_agent_name}
        if header_args.company_id:
            metadata_dict["trace_metadata"]["company_id"] = header_args.company_id
        if header_args.ticket_id:
            metadata_dict["trace_metadata"]["ticket_id"] = header_args.ticket_id
    metadata = LiteLLMMetadata(**metadata_dict)
    return {"metadata": metadata.model_dump(exclude_none=True)}
