import asyncio
from typing import Optional

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.database import get_qa_table
from lexter_copilot.crud import qa as qa_crud
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy_async
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.validators import validate_no_repeated_words
from lexter_copilot.logic.qa.chat_categorization import _format_chat_messages, get_chat_messages
from lexter_copilot.schemas import qa as qa_schemas
from lexter_copilot.schemas.base import HeaderArgs


async def classify_chat_field(
    chat_id: str,
    field_id: str,
    overwrite: bool = False,
) -> Optional[qa_schemas.ChatFieldValueDB]:
    """Classify a specific chat for a given field using LLM.

    Args:
        chat_id: ID of the chat to classify
        field_id: ID of the classification field
        overwrite: If False and value exists, returns existing value

    Returns:
        ChatFieldValueDB object if classification succeeds, None if fails
    """
    logger.info(f"[{chat_id}] Starting field classification for field {field_id}")
    qa_table = get_qa_table()

    # Get field definition
    field = qa_crud.get_classification_field(qa_table, field_id)
    field.model_dump()
    if not field:
        logger.error(f"[{chat_id}] Field {field_id} not found")
        return None

    # Check if value already exists
    existing_value = qa_crud.get_chat_field_value(qa_table, chat_id, field_id)
    if existing_value and not overwrite:
        logger.info(f"[{chat_id}] Using existing value for field {field_id}")
        return existing_value

    # Get messages for the chat
    msgs_df = get_chat_messages(chat_id)
    if msgs_df is None or msgs_df.empty:
        logger.warning(f"[{chat_id}] No messages found")
        return None

    # Format chat for LLM
    chat_text = _format_chat_messages(msgs_df)

    # Prepare system prompt
    system_prompt = f"""You are a chat classifier focused on a specific aspect of the conversation.

Field: {field.name}
Description: {field.description}

Instructions:
1. Analyze the conversation carefully
2. Focus only on classifying the specified field
3. Provide a concise classification value
4. Include a brief explanation of your reasoning

Format your response exactly as:
VALUE: <your classification>
REASON: <your explanation>
"""

    messages = [llm_schemas.Message(role="system", content=system_prompt), llm_schemas.Message(role="user", content=chat_text)]

    params = llm_schemas.ChatParameters(deployment_name="gpt-4o", temperature=0.3)

    header_args = HeaderArgs(user_id="field_classification", session_id=chat_id)

    response = await try_call_load_balancer_proxy_async(
        messages=messages,
        params=params,
        base_agent=None,
        header_args=header_args,
        action="field_classification",
        external_id=f"field_{field_id}_{chat_id}",
        base_metadata_dict={
            "tags": ["field_classification"],
            "mask_input": True,
            "mask_output": True,
            "trace_id": chat_id,
            "session": chat_id,
            "generation_name": field_id,
        },
        content_validators=[validate_no_repeated_words()],
        validate_content_retries=2,
    )

    if not response.success:
        logger.error(f"[{chat_id}] Failed to classify field {field_id}: {response.error_msg}")
        return None

    content = response.chat_completion.choices[0].message.content

    # Parse response
    try:
        value_line = next(line for line in content.split("\n") if line.startswith("VALUE:"))
        value = value_line.replace("VALUE:", "").strip()

        field_value = qa_schemas.ChatFieldValueDB(
            chat_id=chat_id, field_id=field_id, value=value, company_id=msgs_df["companyid"].iloc[0], classifier_id="llm_classifier"
        )

        qa_crud.insert_chat_field_value(qa_table, field_value)
        logger.info(f"[{chat_id}] Successfully classified field {field_id}")
        return field_value

    except Exception as e:
        logger.error(f"[{chat_id}] Error parsing classification for field {field_id}: {str(e)}")
        return None


if __name__ == "__main__":
    chat_id = "5511935030988_5511913658108"
    field_id = "duvida-escritorio"
    overwrite = False
    result = asyncio.run(classify_chat_field(chat_id, field_id, overwrite=overwrite))
    if result:
        print("Classification Results:")
        print(f"Value: {result.value}")
