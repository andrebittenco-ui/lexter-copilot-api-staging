import asyncio
from typing import Optional

import pandas as pd

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_no_repeated_words
from lexter_copilot.logic.qa.chat_categorization import _format_chat_messages, get_chat_messages
from lexter_copilot.schemas import qa as qa_schemas
from lexter_copilot.schemas.base import HeaderArgs


async def predict_chat_tag(
    chat_id: str,
    tag_id: str,
    overwrite: bool = False,
) -> Optional[qa_schemas.ChatTagDB]:
    """Predict if a chat should have a specific tag using LLM.

    Args:
        chat_id: ID of the chat to analyze
        tag_id: ID of the tag to predict
        overwrite: If False and tag exists, returns existing tag

    Returns:
        ChatTagDB object with prediction results
    """
    logger.info(f"[{chat_id}] Starting tag prediction for tag {tag_id}")
    qa_table = get_qa_table()

    # Get tag definition
    tag_def = qa_crud.get_tag_definition_by_id(qa_table, tag_id)
    if not tag_def:
        logger.error(f"[{chat_id}] Tag {tag_id} not found")
        return None

    # Check if tag already exists
    existing_tags = qa_crud.get_chat_tags(qa_table, chat_id)
    if any(tag.tag_id == tag_id for tag in existing_tags) and not overwrite:
        logger.info(f"[{chat_id}] Tag {tag_id} already exists")
        return next(tag for tag in existing_tags if tag.tag_id == tag_id)

    # Get messages for the chat
    msgs_df = get_chat_messages(chat_id)
    if msgs_df is None or msgs_df.empty:
        logger.warning(f"[{chat_id}] No messages found")
        return None

    chat_tag = await predict_chat_tag_from_data(chat_id, tag_def, msgs_df)
    if chat_tag:
        qa_crud.insert_chat_tag(qa_table, chat_tag)
        logger.info(f"[{chat_id}] Successfully processed tag {tag_id} with value {chat_tag.value}")

    return chat_tag


async def predict_chat_tag_from_data(
    chat_id: str,
    tag_def: qa_schemas.TagDefinitionDB,
    msgs_df: pd.DataFrame,
) -> Optional[qa_schemas.ChatTagDB]:
    """Predict if a chat should have a specific tag using LLM, without database operations.

    Args:
        chat_id: ID of the chat to analyze
        tag_def: Tag definition object
        msgs_df: DataFrame containing chat messages

    Returns:
        ChatTagDB object with prediction results
    """
    # Format chat for LLM
    chat_text = _format_chat_messages(msgs_df)

    # Prepare system prompt
    system_prompt = f"""Você é um classificador preciso de chat especializado em analisar conversas de atendimento ao cliente.

Sua tarefa é determinar se a seguinte conversa deve ser marcada com:

Nome da Tag: {tag_def.tag_name}
Descrição: {tag_def.description or 'Nenhuma descrição fornecida'}
Categoria: {tag_def.category or 'Nenhuma categoria fornecida'}

Diretrizes:
1. Analise a conversa minuciosamente, considerando o contexto completo
2. Concentre-se em evidências objetivas que correspondam à descrição da tag
3. Seja decisivo, mas mantenha alta precisão
4. Ao explicar sua decisão, cite trechos relevantes da conversa

Formato de Resposta Obrigatório:
VALOR: <SIM ou NAO>
MOTIVO: "CITAÇÃO: <citação relevante da conversa>" - <explicação em 1-2 frases>

Lembre-se: Sua classificação impacta diretamente a análise do atendimento ao cliente, então a precisão é crucial."""

    messages = [llm_schemas.Message(role="system", content=system_prompt), llm_schemas.Message(role="user", content=chat_text)]

    params = llm_schemas.ChatParameters(deployment_name="gpt-4o", temperature=0.3)

    header_args = HeaderArgs(user_id="tag_prediction", session_id=chat_id)

    response = await try_call_load_balancer_proxy_async(
        messages=messages,
        params=params,
        base_agent=None,
        header_args=header_args,
        action="tag_prediction",
        external_id=f"tag_{tag_def.tag_id}_{chat_id}",
        base_metadata_dict={
            "tags": ["tag_prediction"],
            "mask_input": False,
            "mask_output": False,
            "trace_id": chat_id,
            "session": chat_id,
            "generation_name": tag_def.tag_id,
        },
        content_validators=[validate_no_repeated_words()],
        validate_content_retries=2,
    )

    if not response.success:
        logger.error(f"[{chat_id}] Failed to predict tag {tag_def.tag_id}: {response.error_msg}")
        return None

    content = response.chat_completion.choices[0].message.content

    # Parse response
    try:
        value_line = next(line for line in content.split("\n") if line.startswith("VALOR:"))
        reason_line = next(line for line in content.split("\n") if line.startswith("MOTIVO:"))

        value = value_line.replace("VALOR:", "").strip().upper() == "SIM"
        reason = reason_line.replace("MOTIVO:", "").strip()

        return qa_schemas.ChatTagDB(
            chat_id=chat_id, tag_id=tag_def.tag_id, company_id=tag_def.company_id, tagger_id="llm_tagger", value=value, reason=reason
        )

    except Exception as e:
        logger.error(f"[{chat_id}] Error parsing tag prediction for {tag_def.tag_id}: {str(e)}")
        return None


if __name__ == "__main__":
    chat_id = "5511935030988_5511913658108"
    tag_id = "fbcda1ea-ad27-49fa-83dd-9aa41e0e2d80"
    overwrite = True
    result = asyncio.run(predict_chat_tag(chat_id, tag_id, overwrite=overwrite))
    if result:
        print("Resultados da Predição de Tag:")
        print(f"Tag {result.tag_id} aplicada ao chat {result.chat_id} com valor {result.value}")
        if result.reason:
            print(f"Motivo: {result.reason}")
