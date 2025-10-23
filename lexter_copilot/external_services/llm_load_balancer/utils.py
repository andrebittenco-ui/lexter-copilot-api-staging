from typing import List, Optional, Tuple

from lexter_copilot.core.app_logger import logger
from lexter_copilot.external_services.lexter_nlp_light.utils import filter_messages
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas
from lexter_copilot.external_services.llm_load_balancer.errors import ContentFilterException
from lexter_copilot.schemas import Message


def filter_messages_list(
    messages_list: List[List[llm_schemas.Message]],
    past_messages_to_include: Optional[int],
):
    new_messages_list = []
    for messages in messages_list:
        new_messages = filter_messages_chat_messages(messages, past_messages_to_include)
        new_messages_list.append(new_messages)
    return new_messages_list


def filter_messages_chat_messages(
    messages: List[llm_schemas.Message],
    number_of_chat_messages: Optional[int],
) -> List[llm_schemas.Message]:
    """
    Filters messages to only include the system message and the last n chat messages
    """
    sys_messages, chat_messages = split_messages_sys_chat(messages)
    chat_messages = filter_messages(chat_messages, number_of_chat_messages)
    filtered_messages = [sys_messages, *chat_messages]
    return filtered_messages


def split_messages_sys_chat(
    messages: List[llm_schemas.Message],
) -> Tuple[llm_schemas.Message, List[llm_schemas.Message]]:
    """Splits messages assuming the first mesage is from the system"""
    sys_msg, chat_msgs = messages[0], messages[1:]
    return sys_msg, chat_msgs


def get_output_message(output: llm_schemas.CompletionOutput) -> str:
    try:
        if output.error_msg:
            logger.exception(output.error_msg)
            raise Exception(output.error_msg)

        if output.data[0].choices:
            choice = output.data[0].choices[0]
            if choice.finish_reason == "content_filter":
                logger.exception("Content filter triggered for prompt")
                raise ContentFilterException("Content filter triggered for prompt")
            else:
                return choice.message.content

    except Exception:
        logger.exception("Error getting output message")
        return None


def fill_system_prompt_args(system_prompt: str, args: dict) -> str:
    for k, v in args.items():
        system_prompt = system_prompt.replace(f"<<{k}>>", v)
    return system_prompt


def get_llm_msgs(system_prompt: str, messages: List[Message], usg_msg_context: bool = True) -> List[llm_schemas.Message]:
    llm_msgs = [llm_schemas.Message(content=system_prompt, role="system")]
    for msg in messages:
        role = "assistant" if "lexter" in msg.author.lower() else "user"
        content = msg.text
        if msg.context and usg_msg_context:
            content += "\nResponda com base no texto selecionado:\n" + "\n".join(msg.context.splitlines())
        llm_msg = llm_schemas.Message(content=content, role=role)
        llm_msgs.append(llm_msg)
    return llm_msgs
